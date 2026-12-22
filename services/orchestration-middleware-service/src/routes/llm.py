import asyncio
import dataclasses
import logging
import os
import uuid
from typing import Optional

from ag_ui.core import RunAgentInput
from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from fastapi import APIRouter, Body, Depends, HTTPException, WebSocket
from google import genai
from google.genai import types as genai_types
from pydantic_ai.exceptions import UserError
from pydantic_ai.messages import ModelResponse, TextPart, FunctionToolResultEvent, ModelRequest, SystemPromptPart
from pydantic_ai.realtime import RealtimeResponseInterruptedEvent
from pydantic_ai.ui.ag_ui import AGUIAdapter
from pydantic_core import to_json
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketState

from src.agent.deps import KlaroDeps
from src.agent.application_state import refresh_state
from src.agent.klaro_agent import klaro_agent, klaro_voice_agent
from src.agent.model import build_model, build_realtime_model
from src.agent.tools import added_messages, closed_cards, deny_open_cards, failed_turn, open_cards
from src.db import get_db
from src.models import Users as DbUser, Conversations
from src.prompts import GREETING
from src.services.conversation_service import ConversationService, get_conversation_service
from src.services.user_service import UserService, get_user_service

CHAT_CONTEXT_WINDOW_SIZE = int(os.getenv("CHAT_CONTEXT_WINDOW_SIZE", "20"))
MAX_CARD_ANSWER_LENGTH = 4000
# a hung model call ends the run instead of the request; what it finished is saved through on_cancel
RUN_TIMEOUT_SECONDS = 120
TRANSCRIBE_MODEL = "gemini-3.5-transcribe-live"
TRANSCRIBE_NO_SPEECH_TIMEOUT_SECONDS = 10

router = APIRouter(tags=["llm"])
logger = logging.getLogger(__name__)


@router.get("/llm/health")
async def llm_health_check():
    """
    Health check endpoint for LLM-related operations
    """
    # TODO: Implement actual health check logic for LLM services
    return {"status": "LLM healthy"}


def _load_user_row(db: Session, user_service: UserService, current_user: AuthUser) -> Optional[DbUser]:
    try:
        return db.get(DbUser, user_service.get_internal_user_id(current_user.user_name))
    except HTTPException:
        return None


@router.post("/chat/stream")
async def handle_chat_stream(
    input_data: RunAgentInput = Body(...),
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(require_authenticated_user),
    conv_service: ConversationService = Depends(get_conversation_service),
    user_service: UserService = Depends(get_user_service),
):
    conversation = conv_service.get_or_create_in_progress_conversation()
    await _lock_conversation(db, conversation.id)
    history = conv_service.load_model_messages(conversation.id, limit=CHAT_CONTEXT_WINDOW_SIZE)
    adapter = AGUIAdapter(agent=klaro_agent, run_input=input_data, manage_message_history="server")

    # a click on a card resumes its show_card call; anything else is a new message from the user
    if input_data.resume and len(to_json(input_data.resume)) > MAX_CARD_ANSWER_LENGTH:
        raise HTTPException(status_code=422, detail="card answer is too long")
    try:
        card_answers = adapter.deferred_tool_results
    except UserError as exc:
        raise HTTPException(status_code=422, detail="invalid card answer") from exc
    if card_answers is not None:
        if not set(card_answers.approvals) <= {call.tool_call_id for call in open_cards(history)}:
            raise HTTPException(status_code=409, detail="This card has already been answered")
        prompt = None
    else:
        last = input_data.messages[-1] if input_data.messages else None
        if not (last and last.role == "user" and isinstance(last.content, str) and last.content.strip()):
            raise HTTPException(status_code=422, detail="content must not be empty")
        prompt = last.content

    if not history and conv_service.is_first_chat():
        history = [ModelResponse(parts=[TextPart(content=GREETING)])]
        conv_service.add_model_messages(conversation.id, history)

    user_row = _load_user_row(db, user_service, current_user)
    deps = KlaroDeps(
        db=db,
        user_row=user_row,
        # without the user's message the next turn would lack it
        on_error=(lambda: conv_service.save_model_messages(conversation.id, [failed_turn(history, prompt)]))
        if prompt
        else None,
        add_messages=lambda messages: conv_service.add_model_messages(conversation.id, messages),
    )
    events = adapter.run_stream(
        model=build_model(),
        message_history=history,
        conversation_id=str(conversation.id),
        deps=deps,
        deferred_tool_results=None if card_answers is not None else deny_open_cards(history),
        timeout=RUN_TIMEOUT_SECONDS,
        on_cancel=lambda cancelled: conv_service.save_model_messages(
            conversation.id, added_messages(history, cancelled.all_messages(), deps.stored_call_ids)
        ),
        on_complete=lambda result: conv_service.save_model_messages(
            conversation.id, added_messages(history, result.all_messages(), deps.stored_call_ids)
        ),
    )
    return adapter.streaming_response(events)


@router.websocket("/ws/transcribe")
async def transcribe_live(websocket: WebSocket, token: str | None = None):
    """Relays 24 kHz PCM16 from the browser to Gemini Live and streams the transcript back,
    ending once the speaker goes quiet."""
    if not await get_current_user(token=token):
        await websocket.close(code=4003)
        return
    await websocket.accept()

    client = genai.Client(vertexai=True, project=os.getenv("GCLOUD_PROJECT"), location="global")
    config = genai_types.LiveConnectConfig(response_modalities=["TEXT"], input_audio_transcription={})
    async with client.aio.live.connect(model=TRANSCRIBE_MODEL, config=config) as session:

        async def upstream():
            async for chunk in websocket.iter_bytes():
                await session.send_realtime_input(audio=genai_types.Blob(data=chunk, mime_type="audio/pcm;rate=24000"))

        async def downstream():
            try:
                async with asyncio.timeout(TRANSCRIBE_NO_SPEECH_TIMEOUT_SECONDS) as no_speech:
                    while True:  # receive() ends with each model turn
                        async for message in session.receive():
                            activity = message.voice_activity and message.voice_activity.voice_activity_type
                            if activity == "ACTIVITY_START":
                                no_speech.reschedule(None)
                            content = message.server_content
                            # interim text is the utterance so far; the final one closes it
                            for transcription, final in (
                                (content and content.interim_input_transcription, False),
                                (content and content.input_transcription, True),
                            ):
                                if transcription and transcription.text:
                                    await websocket.send_json({"text": transcription.text, "final": final})
                            if activity == "ACTIVITY_END":
                                return
            except TimeoutError:
                return

        await _until_first_done(upstream(), downstream())
    await websocket.close()


@router.websocket("/ws/voice")
async def voice_chat(
    websocket: WebSocket,
    token: str | None = None,
    db: Session = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
):
    """A voice call with Klaro: 16 kHz PCM16 from the browser, 24 kHz PCM16 back as binary frames, and JSON frames
    for the transcripts and for a reply the user cut off. The call is saved to the open conversation when it ends."""
    current_user = await get_current_user(token=token)
    user_row = current_user and _load_user_row(db, user_service, current_user)
    if not user_row:
        await websocket.close(code=4003)
        return
    await websocket.accept()

    conv_service = ConversationService(db, user_row.id)
    conversation = conv_service.get_or_create_in_progress_conversation()
    await _lock_conversation(db, conversation.id)
    history = conv_service.load_model_messages(conversation.id, limit=CHAT_CONTEXT_WINDOW_SIZE)
    # the call answers the cards still open
    closed = [ModelRequest(parts=parts)] if (parts := closed_cards(history)) else []
    deps = KlaroDeps(db=db, user_row=user_row)
    await refresh_state(deps)
    realtime = klaro_voice_agent.realtime(
        build_realtime_model(),
        deps=deps,
        instructions=deps.application_state or None,
        message_history=[*history, *closed],
        conversation_id=str(conversation.id),
    )

    async def upstream():
        # a text frame hangs up: the call is saved before the socket closes, so the wallet can wait for it
        while (chunk := (await websocket.receive()).get("bytes")) is not None:
            await session.send_audio(chunk)

    async def audio():
        async for chunk in session.stream_audio():
            await websocket.send_bytes(chunk)

    async def transcripts():
        async for update in session.stream_transcripts(delta=True):
            await websocket.send_json(
                {"type": "transcript", "index": update.index, "speaker": update.speaker, "text": update.transcript}
            )

    async def events():
        async for event in session:
            if isinstance(event, RealtimeResponseInterruptedEvent):
                await websocket.send_json({"type": "interrupted"})
            elif isinstance(event, FunctionToolResultEvent):
                if deps.state_dirty:
                    # the state text was set at connect; a write changes what is still open
                    await refresh_state(deps)
                    if deps.application_state:
                        await session.send(SystemPromptPart(deps.application_state), respond=False)
                # a read opens a transaction too: release its pooled connection for the rest of the call
                db.commit()

    session = None
    close_code = 1000
    try:
        async with realtime.session() as session:
            # commits, which also releases the lock and the pooled connection for the length of the call
            conv_service.save_model_messages(conversation.id, closed)
            await websocket.send_json({"type": "ready"})
            await _until_first_done(upstream(), audio(), transcripts(), events())
    except Exception:
        close_code = 1011
        raise
    finally:
        try:
            if session is not None:
                # the state was recomputed for each request of the call, as it is for each request of a chat
                messages = [
                    dataclasses.replace(message, parts=parts)
                    for message in session.new_messages()
                    if (parts := [p for p in message.parts if not isinstance(p, SystemPromptPart)])
                ]
                # raises once a new chat has closed the conversation
                conv_service.save_model_messages(conversation.id, messages)
        except Exception:
            close_code = 1011
            raise
        finally:
            if websocket.client_state == WebSocketState.CONNECTED:
                await websocket.close(close_code)


async def _lock_conversation(db: Session, conversation_id: uuid.UUID) -> None:
    """Waits for the conversation's row lock off the event loop: the request holding it needs the loop to commit."""
    await asyncio.to_thread(
        lambda: db.query(Conversations).filter(Conversations.id == conversation_id).with_for_update().one()
    )


async def _until_first_done(*coroutines) -> None:
    """Runs the coroutines until the first one ends, cancels the rest and raises what the first raised."""
    tasks = [asyncio.create_task(c) for c in coroutines]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        # also when the caller is cancelled: nothing may still use the session once the caller cleans up
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    for task in done:
        task.result()


@router.get("/chat/greeting")
def chat_greeting(conv_service: ConversationService = Depends(get_conversation_service)):
    """Klaro's first message, which /chat/stream opens the user's first chat with; none after that."""
    return {"greeting": GREETING if conv_service.is_first_chat() else None}


@router.post("/chat/new")
async def handle_new_chat(
    db: Session = Depends(get_db),
    conv_service: ConversationService = Depends(get_conversation_service),
):
    """
    Close all current in-progress conversations for the user atomically.
    The subsequent chat message will automatically provision a fresh conversation thread.
    """
    conv_service.close_all_in_progress_conversations()
    db.commit()
    return {"message": "Started new chat session"}


@router.get("/conversations")
def list_conversations(
    conv_service: ConversationService = Depends(get_conversation_service),
):
    """
    List all conversations for the current user.
    """
    conversations = conv_service.get_user_conversations()

    return [
        {
            "id": conv.id,
            "user_id": str(conv.fk_user_id),
            "status": conv.status.value,
        }
        for conv in conversations
    ]


@router.get("/conversations/{conversation_id}/messages")
def get_messages(
    conversation_id: uuid.UUID,
    conv_service: ConversationService = Depends(get_conversation_service),
):
    """
    Get all messages for a specific conversation.
    """
    messages = conv_service.get_conversation_messages(conversation_id)

    return [
        {
            "id": msg.id,
            "message_role": msg.message_role.value,
            "content": msg.content,
            "metadata": msg.message_metadata,
        }
        for msg in messages
    ]


@router.post("/conversations/{conversation_id}/close")
def close_conversation_endpoint(
    conversation_id: uuid.UUID,
    conv_service: ConversationService = Depends(get_conversation_service),
):
    """
    Close a conversation. No new messages can be added to a closed conversation.
    """
    conversation = conv_service.close_conversation(conversation_id)

    return {
        "id": str(conversation.id),
        "user_id": str(conversation.fk_user_id),
        "status": conversation.status.value,
    }


@router.delete("/conversations/{conversation_id}")
def delete_conversation_endpoint(
    conversation_id: uuid.UUID,
    conv_service: ConversationService = Depends(get_conversation_service),
):
    """
    Delete a conversation and all its messages.
    """
    conv_service.delete_conversation(conversation_id)

    return {"message": "Conversation deleted"}
