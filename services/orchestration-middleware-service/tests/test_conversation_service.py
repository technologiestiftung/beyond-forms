import uuid
import pytest
from unittest.mock import MagicMock
from fastapi import HTTPException

from pydantic_ai.messages import (
    ModelMessagesTypeAdapter,
    ModelRequest,
    ModelResponse,
    SpeechPart,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)

from src.prompts import GREETING
from src.services.conversation_service import ConversationService
from src.models import Conversations, ConversationMessages, ConversationStatusType, ChatMessageRoleType


@pytest.fixture
def mock_db():
    """Create a mock database session."""
    mock = MagicMock()
    return mock


@pytest.fixture
def conv_service(mock_db):
    """Create a ConversationService instance."""
    user_id = uuid.uuid4()
    return ConversationService(mock_db, user_id)


class TestGetOrCreateInProgressConversation:
    """Tests for get_or_create_in_progress_conversation function."""

    def test_returns_existing_in_progress_conversation(self, mock_db, conv_service):
        """Should return existing in-progress conversation for user."""
        existing_conv = MagicMock(spec=Conversations)
        existing_conv.fk_user_id = conv_service.user_id
        existing_conv.status = ConversationStatusType.IN_PROGRESS

        mock_db.query.return_value.filter.return_value.first.return_value = existing_conv

        result = conv_service.get_or_create_in_progress_conversation()

        assert result == existing_conv
        mock_db.add.assert_not_called()

    def test_creates_new_conversation_if_none_exists(self, mock_db, conv_service):
        """Should create a new conversation if no in-progress one exists."""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        result = conv_service.get_or_create_in_progress_conversation()

        assert result.fk_user_id == conv_service.user_id
        assert result.status == ConversationStatusType.IN_PROGRESS
        mock_db.add.assert_called_once_with(result)
        mock_db.flush.assert_called_once()


class TestAddMessage:
    """Tests for add_message function."""

    def test_adds_message_successfully(self, mock_db, conv_service):
        """Should add a message to an in-progress conversation."""
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = conv_service.user_id
        conv.status = ConversationStatusType.IN_PROGRESS
        mock_db.query.return_value.filter.return_value.first.return_value = conv

        result = conv_service.add_message(
            conversation_id=conversation_id,
            role=ChatMessageRoleType.USER,
            content="Hello, bot!",
        )

        assert result.fk_conversation_id == conversation_id
        assert result.message_role == ChatMessageRoleType.USER
        assert result.content == "Hello, bot!"
        mock_db.add.assert_called_once_with(result)
        mock_db.flush.assert_called_once()

    def test_adds_message_with_metadata(self, mock_db, conv_service):
        """Should add a message with metadata."""
        conversation_id = uuid.uuid4()
        metadata = {"token_usage": {"total_tokens": 100}}

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = conv_service.user_id
        conv.status = ConversationStatusType.IN_PROGRESS
        mock_db.query.return_value.filter.return_value.first.return_value = conv

        result = conv_service.add_message(
            conversation_id=conversation_id,
            role=ChatMessageRoleType.ASSISTANT,
            content="Hello!",
            metadata=metadata,
        )

        assert result.message_metadata == metadata

    def test_raises_on_closed_conversation(self, mock_db, conv_service):
        """Should raise HTTPException when adding to closed conversation."""
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = conv_service.user_id
        conv.status = ConversationStatusType.IN_PROGRESS
        mock_db.query.return_value.filter.return_value.first.return_value = conv

        # Simulate DB trigger raising an error on flush
        error_msg = "Cannot add messages to a closed conversation"
        mock_db.flush.side_effect = Exception(error_msg)
        mock_db.rollback = MagicMock()

        with pytest.raises(HTTPException) as exc_info:
            conv_service.add_message(
                conversation_id=conversation_id,
                role=ChatMessageRoleType.USER,
                content="Hello!",
            )

        assert exc_info.value.status_code == 409
        assert "closed conversation" in exc_info.value.detail.lower()
        mock_db.rollback.assert_called_once()


def _in_progress(conv_service) -> MagicMock:
    conv = MagicMock(spec=Conversations)
    conv.fk_user_id = conv_service.user_id
    conv.status = ConversationStatusType.IN_PROGRESS
    return conv


_TURNS = [
    ModelRequest(parts=[UserPromptPart(content="q1")]),
    ModelResponse(parts=[ToolCallPart("get_user_data", {}, tool_call_id="a")]),
    ModelRequest(parts=[ToolReturnPart("get_user_data", {}, tool_call_id="a")]),
    ModelResponse(parts=[TextPart(content="a1")]),
    ModelRequest(parts=[UserPromptPart(content="q2")]),
    ModelResponse(parts=[TextPart(content="a2")]),
]

_CALL = [
    ModelRequest(parts=[SpeechPart(speaker="user", transcript="q3")]),
    ModelResponse(parts=[SpeechPart(speaker="assistant", transcript="a3")]),
]


def _rows(messages: list) -> list:
    """The rows save_model_messages stores for these messages, oldest first."""
    dumped = ModelMessagesTypeAdapter.dump_python(messages, mode="json")
    return [
        MagicMock(
            message_role=ChatMessageRoleType.ASSISTANT
            if isinstance(m, ModelResponse)
            else ChatMessageRoleType.USER
            if any(isinstance(p, (UserPromptPart, SpeechPart)) for p in m.parts)
            else ChatMessageRoleType.TOOL,
            message_metadata=d,
        )
        for m, d in zip(messages, dumped)
    ]


class TestLoadModelMessages:
    """Tests for load_model_messages."""

    def _load(self, mock_db, conv_service, rows: list, limit: int) -> list:
        query = mock_db.query.return_value.filter.return_value
        query.first.return_value = _in_progress(conv_service)
        # newest first, as the query returns them
        query.order_by.return_value.yield_per.return_value = list(reversed(rows))
        return conv_service.load_model_messages(uuid.uuid4(), limit=limit)

    def test_returns_the_conversation_in_order(self, mock_db, conv_service):
        assert self._load(mock_db, conv_service, _rows(_TURNS), limit=20) == _TURNS

    def test_drops_older_turns_whole(self, mock_db, conv_service):
        assert self._load(mock_db, conv_service, _rows(_TURNS), limit=2) == _TURNS[4:]
        assert self._load(mock_db, conv_service, _rows(_TURNS), limit=5) == _TURNS

    def test_keeps_the_card_still_waiting_however_long_its_turn(self, mock_db, conv_service):
        """Card answers add no user message, so a turn of them can outgrow the limit."""
        turn = [ModelRequest(parts=[UserPromptPart(content="q")])]
        for i in range(3):
            turn.append(ModelResponse(parts=[ToolCallPart("show_card", {}, tool_call_id=f"c{i}")]))
            turn.append(ModelRequest(parts=[ToolReturnPart("show_card", {}, tool_call_id=f"c{i}")]))
        turn.append(ModelResponse(parts=[ToolCallPart("show_card", {}, tool_call_id="open")]))

        assert self._load(mock_db, conv_service, _rows(_TURNS + turn), limit=3) == turn

    def test_keeps_the_text_of_rows_from_before_pydantic_ai(self, mock_db, conv_service):
        legacy = [
            MagicMock(message_role=ChatMessageRoleType.USER, content="Hallo", message_metadata={}),
            MagicMock(message_role=ChatMessageRoleType.ASSISTANT, content="Hi!", message_metadata={"tool_calls": [{}]}),
        ]

        loaded = self._load(mock_db, conv_service, legacy + _rows(_TURNS[4:]), limit=20)

        assert [(type(m), [p.content for p in m.parts]) for m in loaded] == [
            (ModelRequest, ["Hallo"]),
            (ModelResponse, ["Hi!"]),
            (ModelRequest, ["q2"]),
            (ModelResponse, ["a2"]),
        ]

    def test_a_spoken_question_starts_a_turn(self, mock_db, conv_service):
        assert self._load(mock_db, conv_service, _rows(_TURNS + _CALL), limit=2) == _CALL

    def test_rejects_a_closed_conversation(self, mock_db, conv_service):
        conv = _in_progress(conv_service)
        conv.status = ConversationStatusType.CLOSED
        mock_db.query.return_value.filter.return_value.first.return_value = conv

        with pytest.raises(HTTPException) as exc:
            conv_service.load_model_messages(uuid.uuid4())

        assert exc.value.status_code == 409

    def test_rejects_someone_elses_conversation(self, mock_db, conv_service):
        conv = _in_progress(conv_service)
        conv.fk_user_id = uuid.uuid4()
        mock_db.query.return_value.filter.return_value.first.return_value = conv

        with pytest.raises(HTTPException) as exc:
            conv_service.load_model_messages(uuid.uuid4())

        assert exc.value.status_code == 403


class TestSaveModelMessages:
    """Tests for save_model_messages."""

    def test_stores_one_row_per_message_and_commits(self, mock_db, conv_service):
        mock_db.query.return_value.filter.return_value.first.return_value = _in_progress(conv_service)

        conv_service.save_model_messages(uuid.uuid4(), _TURNS[:4])

        rows = [c.args[0] for c in mock_db.add.call_args_list]
        assert [(r.message_role, r.content) for r in rows] == [
            (ChatMessageRoleType.USER, "q1"),
            (ChatMessageRoleType.ASSISTANT, None),
            (ChatMessageRoleType.TOOL, None),
            (ChatMessageRoleType.ASSISTANT, "a1"),
        ]
        assert ModelMessagesTypeAdapter.validate_python([r.message_metadata for r in rows]) == _TURNS[:4]
        mock_db.commit.assert_called_once()

    def test_stores_the_transcripts_of_a_call(self, mock_db, conv_service):
        mock_db.query.return_value.filter.return_value.first.return_value = _in_progress(conv_service)

        conv_service.save_model_messages(uuid.uuid4(), _CALL)

        rows = [c.args[0] for c in mock_db.add.call_args_list]
        assert [(r.message_role, r.content) for r in rows] == [
            (ChatMessageRoleType.USER, "q3"),
            (ChatMessageRoleType.ASSISTANT, "a3"),
        ]

    def test_saves_nothing_into_a_closed_conversation(self, mock_db, conv_service):
        conv = _in_progress(conv_service)
        conv.status = ConversationStatusType.CLOSED
        mock_db.query.return_value.filter.return_value.first.return_value = conv

        with pytest.raises(HTTPException):
            conv_service.save_model_messages(uuid.uuid4(), _TURNS[:2])

        mock_db.commit.assert_not_called()


class TestCloseConversation:
    """Tests for close_conversation function."""

    def test_closes_conversation_successfully(self, mock_db, conv_service):
        """Should close an in-progress conversation."""
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = conv_service.user_id
        conv.status = ConversationStatusType.IN_PROGRESS

        mock_db.query.return_value.filter.return_value.first.return_value = conv

        result = conv_service.close_conversation(conversation_id)

        assert result.status == ConversationStatusType.CLOSED
        mock_db.flush.assert_called_once()

    def test_raises_404_if_conversation_not_found(self, mock_db, conv_service):
        """Should raise 404 if conversation doesn't exist."""
        conversation_id = uuid.uuid4()

        mock_db.query.return_value.filter.return_value.first.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            conv_service.close_conversation(conversation_id)

        assert exc_info.value.status_code == 404

    def test_raises_403_if_user_doesnt_own_conversation(self, mock_db, conv_service):
        """Should raise 403 if user doesn't own the conversation."""
        other_user_id = uuid.uuid4()
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = other_user_id  # Different user

        mock_db.query.return_value.filter.return_value.first.return_value = conv

        with pytest.raises(HTTPException) as exc_info:
            conv_service.close_conversation(conversation_id)

        assert exc_info.value.status_code == 403


class TestDeleteConversation:
    """Tests for delete_conversation function."""

    def test_deletes_conversation_successfully(self, mock_db, conv_service):
        """Should delete a conversation owned by the user."""
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = conv_service.user_id

        mock_db.query.return_value.filter.return_value.first.return_value = conv

        conv_service.delete_conversation(conversation_id)

        mock_db.delete.assert_called_once_with(conv)

    def test_raises_404_if_conversation_not_found(self, mock_db, conv_service):
        """Should raise 404 if conversation doesn't exist."""
        conversation_id = uuid.uuid4()

        mock_db.query.return_value.filter.return_value.first.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            conv_service.delete_conversation(conversation_id)

        assert exc_info.value.status_code == 404

    def test_raises_403_if_user_doesnt_own_conversation(self, mock_db, conv_service):
        """Should raise 403 if user doesn't own the conversation."""
        other_user_id = uuid.uuid4()
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = other_user_id

        mock_db.query.return_value.filter.return_value.first.return_value = conv

        with pytest.raises(HTTPException) as exc_info:
            conv_service.delete_conversation(conversation_id)

        assert exc_info.value.status_code == 403


class TestGetUserConversations:
    """Tests for get_user_conversations function."""

    def test_returns_all_user_conversations(self, mock_db, conv_service):
        """Should return all conversations for a user."""
        conv1 = MagicMock(spec=Conversations)
        conv1.fk_user_id = conv_service.user_id
        conv2 = MagicMock(spec=Conversations)
        conv2.fk_user_id = conv_service.user_id

        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [conv1, conv2]

        result = conv_service.get_user_conversations()

        assert len(result) == 2

    def test_orders_by_updated_at_desc(self, mock_db, conv_service):
        """Should order conversations by updated_at desc."""
        order_by_mock = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by = order_by_mock
        order_by_mock.return_value.all.return_value = []

        conv_service.get_user_conversations()

        order_by_mock.assert_called_once()


class TestGetConversationMessages:
    """Tests for get_conversation_messages function."""

    def test_returns_messages_in_chronological_order(self, mock_db, conv_service):
        """Should return messages in chronological order."""
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = conv_service.user_id

        msg1 = MagicMock(spec=ConversationMessages)
        msg2 = MagicMock(spec=ConversationMessages)

        query_mock = MagicMock()
        query_mock.filter.return_value.first.return_value = conv
        query_mock.filter.return_value.order_by.return_value.all.return_value = [msg1, msg2]
        mock_db.query.return_value = query_mock

        result = conv_service.get_conversation_messages(conversation_id)

        assert len(result) == 2
        assert result[0] == msg1
        assert result[1] == msg2

    def test_raises_404_if_conversation_not_found(self, mock_db, conv_service):
        """Should raise 404 if conversation doesn't exist."""
        conversation_id = uuid.uuid4()

        mock_db.query.return_value.filter.return_value.first.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            conv_service.get_conversation_messages(conversation_id)

        assert exc_info.value.status_code == 404

    def test_raises_403_if_user_doesnt_own_conversation(self, mock_db, conv_service):
        """Should raise 403 if user doesn't own the conversation."""
        other_user_id = uuid.uuid4()
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = other_user_id

        mock_db.query.return_value.filter.return_value.first.return_value = conv

        with pytest.raises(HTTPException) as exc_info:
            conv_service.get_conversation_messages(conversation_id)

        assert exc_info.value.status_code == 403


class TestGetConversationById:
    """Tests for get_conversation_by_id function."""

    def test_returns_conversation_if_owned(self, mock_db, conv_service):
        """Should return conversation if user owns it."""
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = conv_service.user_id

        mock_db.query.return_value.filter.return_value.first.return_value = conv

        result = conv_service.get_conversation_by_id(conversation_id)

        assert result == conv

    def test_returns_none_if_not_found(self, mock_db, conv_service):
        """Should return None if conversation doesn't exist."""
        conversation_id = uuid.uuid4()

        mock_db.query.return_value.filter.return_value.first.return_value = None

        result = conv_service.get_conversation_by_id(conversation_id)

        assert result is None

    def test_raises_403_if_user_doesnt_own_conversation(self, mock_db, conv_service):
        """Should raise 403 if user doesn't own the conversation."""
        other_user_id = uuid.uuid4()
        conversation_id = uuid.uuid4()

        conv = MagicMock(spec=Conversations)
        conv.id = conversation_id
        conv.fk_user_id = other_user_id

        mock_db.query.return_value.filter.return_value.first.return_value = conv

        with pytest.raises(HTTPException) as exc_info:
            conv_service.get_conversation_by_id(conversation_id)

        assert exc_info.value.status_code == 403


class TestIsFirstChat:
    """Tests for is_first_chat."""

    def _first_message(self, mock_db, conv_service, first) -> bool:
        query = mock_db.query.return_value.join.return_value.filter.return_value
        query.order_by.return_value.first.return_value = first
        return conv_service.is_first_chat()

    def test_before_anything_was_said(self, mock_db, conv_service):
        assert self._first_message(mock_db, conv_service, None)

    def test_in_the_chat_the_greeting_opened(self, mock_db, conv_service):
        first = MagicMock(content=GREETING, status=ConversationStatusType.IN_PROGRESS)
        assert self._first_message(mock_db, conv_service, first)

    def test_not_after_that_chat_was_closed(self, mock_db, conv_service):
        first = MagicMock(content=GREETING, status=ConversationStatusType.CLOSED)
        assert not self._first_message(mock_db, conv_service, first)

    def test_not_for_users_who_chatted_before_the_greeting(self, mock_db, conv_service):
        first = MagicMock(content="Hallo", status=ConversationStatusType.IN_PROGRESS)
        assert not self._first_message(mock_db, conv_service, first)
