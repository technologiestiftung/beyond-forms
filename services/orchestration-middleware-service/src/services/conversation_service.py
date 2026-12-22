import datetime
import uuid
from typing import Optional
from pydantic_ai.messages import (
    ModelMessage,
    ModelMessagesTypeAdapter,
    ModelRequest,
    ModelResponse,
    SpeechPart,
    TextPart,
    UserPromptPart,
)
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Depends
from beyondforms.auth import User as AuthUser, require_authenticated_user

from src.db import get_db
from src.models import Conversations, ConversationMessages, ConversationStatusType, ChatMessageRoleType
from src.prompts import GREETING
from src.services.user_service import UserService, get_user_service


class ConversationService:
    """Service for managing LLM chat conversations."""

    def __init__(self, db: Session, user_id: uuid.UUID):
        self.db = db
        self.user_id = user_id

    def get_in_progress_conversation(self) -> Optional[Conversations]:
        return (
            self.db.query(Conversations)
            .filter(
                Conversations.fk_user_id == self.user_id, Conversations.status == ConversationStatusType.IN_PROGRESS
            )
            .first()
        )

    def get_or_create_in_progress_conversation(self) -> Conversations:
        conversation = (
            self.db.query(Conversations)
            .filter(
                Conversations.fk_user_id == self.user_id, Conversations.status == ConversationStatusType.IN_PROGRESS
            )
            .first()
        )

        if conversation:
            return conversation

        conversation = Conversations(fk_user_id=self.user_id, status=ConversationStatusType.IN_PROGRESS)
        self.db.add(conversation)
        self.db.flush()
        return conversation

    def add_message(
        self,
        conversation_id: uuid.UUID,
        role: ChatMessageRoleType,
        content: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> ConversationMessages:
        conversation = self.db.query(Conversations).filter(Conversations.id == conversation_id).first()

        if not conversation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

        if conversation.fk_user_id != self.user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

        if conversation.status != ConversationStatusType.IN_PROGRESS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Cannot add message to a closed conversation"
            )

        # now() would be the transaction start, shared by every message a request adds, and the
        # context is ordered by created_at alone
        message = ConversationMessages(
            fk_conversation_id=conversation_id,
            message_role=role,
            content=content,
            message_metadata=metadata or {},
            created_at=datetime.datetime.now(datetime.timezone.utc),
        )
        try:
            self.db.add(message)
            self.db.flush()
        except Exception:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Cannot add message to a closed conversation"
            )
        return message

    def close_conversation(self, conversation_id: uuid.UUID) -> Conversations:
        conversation = self.db.query(Conversations).filter(Conversations.id == conversation_id).first()

        if not conversation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

        if conversation.fk_user_id != self.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You don't have permission to close this conversation"
            )

        conversation.status = ConversationStatusType.CLOSED
        self.db.flush()
        return conversation

    def close_all_in_progress_conversations(self) -> None:
        """Close all in-progress conversations for the user atomically."""
        self.db.query(Conversations).filter(
            Conversations.fk_user_id == self.user_id,
            Conversations.status == ConversationStatusType.IN_PROGRESS,
        ).update({"status": ConversationStatusType.CLOSED})
        self.db.flush()

    def delete_conversation(self, conversation_id: uuid.UUID) -> None:
        """Delete a conversation and all its messages."""
        conversation = self.db.query(Conversations).filter(Conversations.id == conversation_id).first()

        if not conversation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

        if conversation.fk_user_id != self.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You don't have permission to delete this conversation"
            )

        self.db.delete(conversation)
        self.db.flush()

    def get_user_conversations(self) -> list[Conversations]:
        """Get all conversations for the user, ordered by most recent first."""
        return (
            self.db.query(Conversations)
            .filter(Conversations.fk_user_id == self.user_id)
            .order_by(Conversations.updated_at.desc())
            .all()
        )

    def get_conversation_messages(self, conversation_id: uuid.UUID) -> list[ConversationMessages]:
        conversation = self.db.query(Conversations).filter(Conversations.id == conversation_id).first()

        if not conversation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

        if conversation.fk_user_id != self.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You don't have permission to view this conversation"
            )

        return (
            self.db.query(ConversationMessages)
            .filter(ConversationMessages.fk_conversation_id == conversation_id)
            .order_by(ConversationMessages.created_at.asc())
            .all()
        )

    def load_model_messages(self, conversation_id: uuid.UUID, limit: int = 20) -> list[ModelMessage]:
        """At least the last `limit` messages of an in-progress conversation, in whole turns: the current turn is kept
        however long its card answers ran, so the card still waiting stays answerable."""
        conversation = self.db.query(Conversations).filter(Conversations.id == conversation_id).first()

        if not conversation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

        if conversation.fk_user_id != self.user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

        if conversation.status != ConversationStatusType.IN_PROGRESS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Cannot retrieve context from a closed conversation"
            )

        rows = (
            self.db.query(
                ConversationMessages.message_role, ConversationMessages.content, ConversationMessages.message_metadata
            )
            .filter(
                ConversationMessages.fk_conversation_id == conversation_id,
                or_(
                    ConversationMessages.message_metadata.has_key("kind"),
                    # only the text of rows from before Pydantic AI: their tool calls must not reopen as cards
                    and_(
                        ConversationMessages.message_role.in_(
                            [ChatMessageRoleType.USER, ChatMessageRoleType.ASSISTANT]
                        ),
                        ConversationMessages.content != "",
                    ),
                ),
            )
            .order_by(ConversationMessages.created_at.desc())
            .yield_per(limit)
        )
        kept = []
        for row in rows:
            kept.append(row)
            if len(kept) >= limit and row.message_role == ChatMessageRoleType.USER:
                break
        messages = [_model_message(row) for row in reversed(kept)]
        # a cut that starts mid-turn would orphan tool results from their calls; the greeting opening a chat has none
        start = next(
            (
                i
                for i, message in enumerate(messages)
                if isinstance(message, ModelRequest)
                and any(isinstance(p, (UserPromptPart, SpeechPart)) for p in message.parts)
                or (isinstance(message, ModelResponse) and not message.tool_calls)
            ),
            len(messages),
        )
        return messages[start:]

    def save_model_messages(self, conversation_id: uuid.UUID, messages: list[ModelMessage]) -> None:
        """Stores a run's messages and commits: it runs while the response streams, after the endpoint returned, so
        no caller is left to commit."""
        self.add_model_messages(conversation_id, messages)
        self.db.commit()

    def add_model_messages(self, conversation_id: uuid.UUID, messages: list[ModelMessage]) -> None:
        """Adds messages, one row each, to the open transaction."""
        dumped = ModelMessagesTypeAdapter.dump_python(messages, mode="json")
        for message, metadata in zip(messages, dumped):
            if isinstance(message, ModelRequest):
                prompts = [_text(p) for p in message.parts if isinstance(p, (UserPromptPart, SpeechPart))]
                role = ChatMessageRoleType.USER if prompts else ChatMessageRoleType.TOOL
                content = "\n".join(p for p in prompts if isinstance(p, str)) or None
            else:
                role = ChatMessageRoleType.ASSISTANT
                content = (
                    "".join(_text(p) or "" for p in message.parts if isinstance(p, (TextPart, SpeechPart))) or None
                )
            self.add_message(conversation_id, role, content, metadata)

    def is_first_chat(self) -> bool:
        """Whether the user is in their first chat: nothing said yet, or still in the chat the greeting opened."""
        first = (
            self.db.query(ConversationMessages.content, Conversations.status)
            .join(Conversations, ConversationMessages.fk_conversation_id == Conversations.id)
            .filter(Conversations.fk_user_id == self.user_id)
            .order_by(ConversationMessages.created_at.asc())
            .first()
        )
        return first is None or (first.content == GREETING and first.status == ConversationStatusType.IN_PROGRESS)

    def get_conversation_by_id(self, conversation_id: uuid.UUID) -> Optional[Conversations]:
        conversation = self.db.query(Conversations).filter(Conversations.id == conversation_id).first()

        if not conversation:
            return None

        if conversation.fk_user_id != self.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You don't have permission to access this conversation"
            )

        return conversation


def _text(part: UserPromptPart | TextPart | SpeechPart):
    """The text of a written or spoken part; a spoken one is its transcript."""
    return part.transcript if isinstance(part, SpeechPart) else part.content


def _model_message(row) -> ModelMessage:
    if "kind" in (row.message_metadata or {}):
        return ModelMessagesTypeAdapter.validate_python([row.message_metadata])[0]
    if row.message_role == ChatMessageRoleType.USER:
        return ModelRequest(parts=[UserPromptPart(content=row.content)])
    return ModelResponse(parts=[TextPart(content=row.content)])


def get_conversation_service(
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(require_authenticated_user),
    user_service: UserService = Depends(get_user_service),
) -> ConversationService:
    """FastAPI dependency to get a ConversationService for the current user."""
    internal_user_id = user_service.get_internal_user_id(current_user.user_name)
    return ConversationService(db, uuid.UUID(str(internal_user_id)))
