import io
import re
import uuid
import json
import decimal
from datetime import date, datetime
from types import SimpleNamespace
import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from src.routes.llm import update_user_data, get_user_data, get_conversation_service
from src.services.user_service import ProfileValuesRejected, get_user_service, write_profile_payload
from src.services.conversation_service import ConversationService
from src.models import AssociatedPersons, AssociationType, Users as DbUser, GenderType, UserApplications
from src.db import get_db
from src.main import app
from src.tools import AVAILABLE_TOOLS

client = TestClient(app)


@pytest.fixture
def mock_db():
    mock = MagicMock(spec=Session)
    # no profile row unless a test provides one
    mock.get.return_value = None
    return mock


@pytest.fixture
def mock_conv_service():
    mock = MagicMock(spec=ConversationService)
    return mock


@pytest.fixture(autouse=True)
def override_dependencies(mock_db, mock_conv_service):
    def override_get_current_user():
        return AuthUser(
            user_id="test-auth-id",
            user_name="1234567890",
            session_id="test-session-id",
            is_authenticated=True,
        )

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[require_authenticated_user] = override_get_current_user
    app.dependency_overrides[get_conversation_service] = lambda: mock_conv_service
    yield
    app.dependency_overrides.clear()


# ── App-level routes ──────────────────────────────────────────────────


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_verify_auth_authenticated():
    response = client.get("/verify_auth")
    assert response.status_code == 200
    data = response.json()
    assert data["is_authenticated"] is True
    assert data["user_id"] == "test-auth-id"
    assert data["session_id"] == "test-session-id"


def test_verify_auth_unauthenticated():
    app.dependency_overrides[get_current_user] = lambda: None

    response = client.get("/verify_auth")
    assert response.status_code == 200
    data = response.json()
    assert data["is_authenticated"] is False


# ── User routes ────────────────────────────────────────────────────────


def test_get_profile_unauthenticated():
    async def raise_401():
        from fastapi import HTTPException

        raise HTTPException(status_code=401, detail="Missing authentication token")

    app.dependency_overrides[require_authenticated_user] = raise_401

    response = client.get("/profile")
    assert response.status_code == 401


def test_login_not_implemented():
    response = client.post("/login")
    assert response.status_code == 200


def test_register_not_implemented():
    response = client.post("/register")
    assert response.status_code == 200


# ── Files routes ───────────────────────────────────────────────────────


def test_list_files_unauthenticated():
    async def raise_401():
        from fastapi import HTTPException

        raise HTTPException(status_code=401, detail="Missing authentication token")

    app.dependency_overrides[require_authenticated_user] = raise_401

    response = client.get("/files")
    assert response.status_code == 401


def test_upload_invalid_file_type(mock_db, mock_conv_service):
    file = io.BytesIO(b"some content")
    response = client.post(
        "/upload",
        files={"file": ("test.txt", file, "text/plain")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 400
    assert "Invalid file type" in response.json()["detail"]


@patch("google.cloud.storage.Client")
def test_upload_file_too_large(mock_storage_client, mock_db, mock_conv_service):
    large_size = 50 * 1024 * 1024 + 1
    file = io.BytesIO(b"x" * large_size)

    response = client.post(
        "/upload",
        files={"file": ("test.png", file, "image/png")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 400
    assert "File too large" in response.json()["detail"]


@patch("google.cloud.storage.Client")
def test_upload_gcs_failure(mock_storage_client, mock_db, mock_conv_service):
    import src.gcs

    src.gcs._gcs_client = None

    mock_storage_client.return_value.bucket.side_effect = Exception("GCS unavailable")

    file = io.BytesIO(b"test content")
    response = client.post(
        "/upload",
        files={"file": ("test.png", file, "image/png")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 500
    assert "GCS" in response.json()["detail"]


@patch("src.routes.files.publish_document_event")
@patch("google.cloud.storage.Client")
def test_upload_db_error_rollback(mock_storage_client, _mock_publish_event, mock_db):
    import src.gcs

    src.gcs._gcs_client = None

    mock_bucket = MagicMock()
    mock_blob = MagicMock()
    mock_storage_client.return_value.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob

    mock_db.commit.side_effect = Exception("DB commit failed")

    file = io.BytesIO(b"test content")
    response = client.post(
        "/upload",
        files={"file": ("test.png", file, "image/png")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 500
    mock_db.rollback.assert_called()


def test_download_not_implemented():
    response = client.get("/download", params={"file_uri": "gs://bucket/file.pdf"})
    assert response.status_code == 200


def test_llm_health_check():
    response = client.get("/llm/health")
    assert response.status_code == 200
    assert response.json() == {"status": "LLM healthy"}


def _run_input(user_text: str) -> dict:
    return {
        "threadId": "client-thread",
        "runId": "run-1",
        "state": {},
        "messages": [{"id": "msg-1", "role": "user", "content": user_text}],
        "tools": [],
        "context": [],
        "forwardedProps": {},
    }


def _stream(*deltas):
    async def gen():
        for delta in deltas:
            yield SimpleNamespace(choices=[SimpleNamespace(delta=delta)])

    return gen()


def _text_stream(*parts: str):
    return _stream(*(SimpleNamespace(content=part, tool_calls=None) for part in parts))


def _tool_call_stream(name: str, args: str = "{}", call_id: str = "call_1"):
    # arguments arrive split across chunks, as Gemini streams them
    half = len(args) // 2
    return _stream(
        SimpleNamespace(
            content=None,
            tool_calls=[
                SimpleNamespace(index=0, id=call_id, function=SimpleNamespace(name=name, arguments=args[:half]))
            ],
        ),
        SimpleNamespace(
            content=None,
            tool_calls=[SimpleNamespace(index=0, id=None, function=SimpleNamespace(name=None, arguments=args[half:]))],
        ),
    )


def _events(response) -> list[dict]:
    return [json.loads(line[len("data: ") :]) for line in response.text.splitlines() if line.startswith("data: ")]


def _streamed_text(events: list[dict]) -> str:
    return "".join(e["delta"] for e in events if e["type"] == "TEXT_MESSAGE_CHUNK")


@pytest.fixture
def mock_conv(mock_conv_service):
    conv = MagicMock()
    conv.id = uuid.uuid4()
    mock_conv_service.get_or_create_in_progress_conversation.return_value = conv
    mock_conv_service.get_conversation_context.return_value = []
    return conv


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_no_tool_call(mock_completion, mock_conv_service, mock_conv):
    mock_completion.return_value = _text_stream("Hello! ", "How can I help you?")

    response = client.post("/chat/stream", json=_run_input("Hello"))

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _events(response)
    assert events[0] == {"type": "RUN_STARTED", "threadId": str(mock_conv.id), "runId": "run-1"}
    assert events[-1]["type"] == "RUN_FINISHED"
    assert events[-1]["runId"] == "run-1"
    assert _streamed_text(events) == "Hello! How can I help you?"
    assert mock_completion.call_count == 1

    saved = [c.kwargs for c in mock_conv_service.add_message.call_args_list]
    assert saved[0]["content"] == "Hello"
    assert saved[-1]["content"] == "Hello! How can I help you?"


@patch("src.routes.llm.check_progress_status", new_callable=AsyncMock)
@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_with_tool_call(mock_completion, mock_check_progress, mock_conv_service, mock_conv):
    mock_check_progress.return_value = {"progress_percentage": 50, "missing_fields": ["name", "email"]}
    mock_completion.side_effect = [
        _tool_call_stream("check_progress_status", call_id="call_123"),
        _text_stream("You are 50% done."),
    ]

    response = client.post("/chat/stream", json=_run_input("What's my progress?"))

    assert response.status_code == 200
    events = _events(response)
    assert _streamed_text(events) == "You are 50% done."
    assert events[-1]["type"] == "RUN_FINISHED"
    mock_check_progress.assert_awaited_once()
    assert mock_completion.call_count == 2

    tool_message = mock_completion.call_args_list[1].kwargs["messages"][-1]
    assert tool_message["role"] == "tool"
    assert tool_message["tool_call_id"] == "call_123"
    assert json.loads(tool_message["content"]) == mock_check_progress.return_value


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_with_update_user_data_tool_call(mock_completion, mock_conv_service, mock_conv, mock_db):
    args = json.dumps({"updates": {"rent_total": 550.0}})
    mock_completion.side_effect = [
        _tool_call_stream("update_user_data", args, call_id="call_456"),
        _text_stream("I've updated your rent information."),
    ]
    app.dependency_overrides[get_user_service] = lambda: MagicMock()

    with patch("src.routes.llm.update_user_data", new_callable=AsyncMock) as mock_update_user_data:
        mock_update_user_data.return_value = {"status": "success", "message": "User data updated successfully"}
        response = client.post("/chat/stream", json=_run_input("My rent is 550"))

    assert response.status_code == 200
    assert _streamed_text(_events(response)) == "I've updated your rent information."
    mock_update_user_data.assert_awaited_once()
    assert mock_update_user_data.call_args.kwargs["updates"] == {"rent_total": 550.0}


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_with_get_user_data_tool_call(mock_completion, mock_conv_service, mock_conv, mock_db):
    mock_completion.side_effect = [
        _tool_call_stream("get_user_data", call_id="call_get_data"),
        _text_stream("You have Anna as your first name on file."),
    ]
    app.dependency_overrides[get_user_service] = lambda: MagicMock()

    with patch("src.routes.llm.get_user_data", new_callable=AsyncMock) as mock_get_user_data:
        mock_get_user_data.return_value = {"first_name": "Anna"}
        response = client.post("/chat/stream", json=_run_input("What do you already know about me?"))

    assert response.status_code == 200
    assert _streamed_text(_events(response)) == "You have Anna as your first name on file."
    mock_get_user_data.assert_awaited_once()

    tool_message = mock_completion.call_args_list[1].kwargs["messages"][-1]
    assert json.loads(tool_message["content"]) == {"first_name": "Anna"}


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_multi_round_tool_calls(mock_completion, mock_conv_service, mock_conv, mock_db):
    mock_completion.side_effect = [
        _tool_call_stream("get_user_table_schema", call_id="call_001"),
        _tool_call_stream("update_user_data", json.dumps({"updates": {"rent_total": 550.0}}), call_id="call_002"),
        _text_stream("I've updated your rent to 550."),
    ]
    app.dependency_overrides[get_user_service] = lambda: MagicMock()

    with patch("src.routes.llm.update_user_data", new_callable=AsyncMock) as mock_update_user_data:
        mock_update_user_data.return_value = {"status": "success", "message": "User data updated successfully"}
        response = client.post("/chat/stream", json=_run_input("My rent is 550"))

    assert response.status_code == 200
    assert _streamed_text(_events(response)) == "I've updated your rent to 550."
    assert mock_completion.call_count == 3
    mock_update_user_data.assert_awaited_once()

    stored_tool_calls = [
        c.kwargs["metadata"]["tool_calls"][0]["function"]["name"]
        for c in mock_conv_service.add_message.call_args_list
        if c.kwargs.get("metadata", {}).get("tool_calls")
    ]
    assert stored_tool_calls == ["get_user_table_schema", "update_user_data"]


def test_chat_stream_unauthenticated():
    async def raise_401():
        raise HTTPException(status_code=401, detail="Missing authentication token")

    app.dependency_overrides[require_authenticated_user] = raise_401

    response = client.post("/chat/stream", json=_run_input("Hello"))
    assert response.status_code == 401


def test_chat_stream_rejects_empty_user_message(mock_conv_service, mock_conv):
    response = client.post("/chat/stream", json=_run_input("   "))
    assert response.status_code == 422


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_last_round_forces_text(mock_completion, mock_conv_service, mock_conv):
    max_rounds = 5
    mock_completion.side_effect = [
        _tool_call_stream("check_progress_status", call_id=f"call_{i}") for i in range(max_rounds - 1)
    ] + [_text_stream("Done after max rounds.")]

    with patch("src.routes.llm.check_progress_status", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = {"progress_percentage": 50, "missing_fields": []}
        response = client.post("/chat/stream", json=_run_input("Keep checking"))

    assert response.status_code == 200
    assert _streamed_text(_events(response)) == "Done after max rounds."
    assert mock_completion.call_count == max_rounds
    tool_choices = [c.kwargs["tool_choice"] for c in mock_completion.call_args_list]
    assert tool_choices == ["auto"] * (max_rounds - 1) + ["none"]


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_finishes_when_model_ignores_tool_choice_none(mock_completion, mock_conv_service, mock_conv):
    mock_completion.side_effect = [_tool_call_stream("check_progress_status", call_id=f"call_{i}") for i in range(5)]

    with patch("src.routes.llm.check_progress_status", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = {"progress_percentage": 50, "missing_fields": []}
        response = client.post("/chat/stream", json=_run_input("Keep checking"))

    assert mock_completion.call_count == 5
    assert _events(response)[-1]["type"] == "RUN_FINISHED"


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_error_hides_exception_details(mock_completion, mock_conv_service, mock_conv):
    async def broken():
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="Hal", tool_calls=None))])
        raise RuntimeError("vertex credentials expired")

    mock_completion.return_value = broken()

    response = client.post("/chat/stream", json=_run_input("Hello"))

    events = _events(response)
    assert events[-1]["type"] == "RUN_ERROR"
    assert "vertex" not in events[-1]["message"]
    assert not any(e["type"] == "RUN_FINISHED" for e in events)


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_reports_failed_llm_call(mock_completion, mock_conv_service, mock_conv):
    mock_completion.side_effect = RuntimeError("Refresh token has expired")

    response = client.post("/chat/stream", json=_run_input("Hello"))

    events = _events(response)
    assert [e["type"] for e in events] == ["RUN_STARTED", "RUN_ERROR"]
    assert "token" not in events[-1]["message"]


CARD_FIELDS = ["has_guardian", "has_custodian"]
CARD_ID = "has_guardian,has_custodian"
_LABELS = {"has_guardian": "Betreuer", "has_custodian": "Vormund", "legal_gender": "Geschlecht"}


def _section(*fields: str) -> dict:
    """An engine answer whose open fields are these, in `personal_details`; `partner.x` is the partner's."""
    paths = [
        f"personal_details -> {'partner -> ' + f[8:] if f.startswith('partner.') else 'applicant -> ' + f}"
        for f in fields
    ]
    return {"is_complete": False, "missing_field_count": len(paths), "missing_fields": paths}


@pytest.fixture(autouse=True)
def validation_engine():
    """The validation engine's missing fields; unreachable unless a test says otherwise."""
    with patch("src.routes.llm.missing_fields", return_value=None) as missing_fields:
        yield missing_fields


@pytest.fixture(autouse=True)
def profile_values():
    """The validation engine's check of the values a write sends; accepts them unless a test says otherwise."""
    with patch("src.routes.llm.check_profile_values") as check:
        yield check


_IBAN_REJECTED = ProfileValuesRejected(
    {
        "validation_errors": {
            "iban": [{"field_path": "iban", "message": "Invalid IBAN", "type": "iban_invalid_checksum"}]
        }
    }
)


@pytest.fixture
def profile_row(validation_engine):
    row = DbUser(user_applications=[UserApplications(form_type="antrag_grundsicherung_im_alter", status="in_progress")])
    validation_engine.return_value = _section("first_name", "has_guardian", "has_custodian")
    with patch("src.routes.llm._load_user_row", return_value=row):
        yield row


def _card_args(fields: list = CARD_FIELDS, **overrides) -> dict:
    args = {
        "fields": fields,
        "question": "Haben Sie einen Betreuer oder Vormund?",
        "labels": {field: _LABELS.get(field, field) for field in fields},
        "option_labels": {field: {"true": "Ja", "false": "Nein"} for field in fields},
    }
    return {**args, **overrides}


def _card_stream(args: dict, call_id: str = "call_card", lead_in: str = "Fangen wir an:"):
    return _stream(
        SimpleNamespace(content=lead_in, tool_calls=None),
        SimpleNamespace(
            content=None,
            tool_calls=[
                SimpleNamespace(
                    index=0, id=call_id, function=SimpleNamespace(name="show_card", arguments=json.dumps(args))
                )
            ],
        ),
    )


def _stored(mock_conv_service, role: str) -> list[dict]:
    return [c.kwargs for c in mock_conv_service.add_message.call_args_list if c.kwargs["role"].value == role]


def _state(mock_completion, call: int = 0) -> str:
    """The application state the model is told, or "" without one."""
    messages = mock_completion.call_args_list[call].kwargs["messages"]
    return next((m["content"] for m in messages if str(m.get("content")).startswith("[Application state")), "")


def _quick_answers(mock_completion, call: int = 0):
    """The open quick answers the application state lists, by person."""
    match = re.search(r"Open quick answers - (.+)", _state(mock_completion, call))
    return match and match.group(1)


def test_show_card_is_one_of_the_available_tools():
    assert "show_card" in {tool["function"]["name"] for tool in AVAILABLE_TOOLS}


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_show_card_sends_the_built_card_and_pauses(
    mock_completion, mock_conv_service, mock_conv, profile_row
):
    mock_completion.return_value = _card_stream(_card_args(), call_id="call_card_1")

    response = client.post("/chat/stream", json=_run_input("Ich möchte meinen Grundsicherungsantrag ausfüllen"))

    assert _quick_answers(mock_completion) == "the user: has_guardian, has_custodian"
    events = _events(response)
    assert [e["type"] for e in events] == ["RUN_STARTED", "TEXT_MESSAGE_CHUNK", "TOOL_CALL_CHUNK", "RUN_FINISHED"]
    card = events[2]
    assert card["toolCallId"] == "call_card_1"
    assert card["toolCallName"] == "show_card"
    assert card["parentMessageId"] == events[1]["messageId"]
    yes_no = [{"value": True, "label": "Ja"}, {"value": False, "label": "Nein"}]
    assert json.loads(card["delta"]) == {
        "card_id": CARD_ID,
        "question": "Haben Sie einen Betreuer oder Vormund?",
        "inputs": [
            {"field": "has_guardian", "kind": "choice", "label": "Betreuer", "options": yes_no},
            {"field": "has_custodian", "kind": "choice", "label": "Vormund", "options": yes_no},
        ],
    }
    assert mock_completion.call_count == 1

    assistant = _stored(mock_conv_service, "assistant")[-1]
    assert assistant["content"] == "Fangen wir an:"
    assert assistant["metadata"]["tool_calls"][0]["id"] == "call_card_1"
    assert _stored(mock_conv_service, "tool") == []


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_offers_no_card_without_a_profile(mock_completion, mock_conv_service, mock_conv):
    mock_completion.return_value = _text_stream("Hallo!")

    with patch("src.routes.llm._load_user_row", return_value=None):
        client.post("/chat/stream", json=_run_input("Hallo"))

    assert _quick_answers(mock_completion) is None


@pytest.mark.parametrize(
    "evaluation",
    [None, {"is_complete": True, "missing_fields": []}, _section("partner.first_name")],
    ids=["down", "done", "no columns"],
)
@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_offers_no_card_when_the_rules_have_none(
    mock_completion, evaluation, mock_conv_service, mock_conv, profile_row, validation_engine
):
    validation_engine.return_value = evaluation
    mock_completion.return_value = _text_stream("Hallo!")

    client.post("/chat/stream", json=_run_input("Hallo"))

    assert _quick_answers(mock_completion) is None


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_takes_the_state_from_the_last_worked_on_form_the_engine_knows(
    mock_completion, mock_conv_service, mock_conv, profile_row, validation_engine
):
    profile_row.user_applications.append(
        UserApplications(form_type="antrag_wohngeld", status="in_progress", updated_at=datetime(2026, 12, 1))
    )
    validation_engine.side_effect = [None, _section("has_guardian")]
    mock_completion.return_value = _text_stream("Weiter.")

    client.post("/chat/stream", json=_run_input("Weiter"))

    assert [c.args[0] for c in validation_engine.call_args_list] == [
        "antrag_wohngeld",
        "antrag_grundsicherung_im_alter",
    ]
    assert _state(mock_completion).startswith("[Application state of `antrag_grundsicherung_im_alter`")


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_tells_no_state_without_an_open_application(
    mock_completion, mock_conv_service, mock_conv, profile_row, validation_engine
):
    profile_row.user_applications[0].status = "submitted"
    validation_engine.return_value = _section("has_guardian")
    mock_completion.return_value = _text_stream("Hallo!")

    client.post("/chat/stream", json=_run_input("Hallo"))

    validation_engine.assert_not_called()
    assert _state(mock_completion) == ""


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_never_lets_the_model_call_an_open_application_complete(
    mock_completion, mock_conv_service, mock_conv, profile_row, validation_engine
):
    validation_engine.return_value = _section("partner.first_name", "partner.last_name")
    mock_completion.return_value = _text_stream("Weiter geht's.")

    client.post("/chat/stream", json=_run_input("Sind wir fertig?"))

    system_prompt = _state(mock_completion)
    assert "not complete" in system_prompt


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_asks_free_answers_in_conversation(
    mock_completion, mock_conv_service, mock_conv, profile_row, validation_engine
):
    validation_engine.return_value = _section("first_name", "last_name")
    mock_completion.return_value = _text_stream("Wie heißen Sie?")

    client.post("/chat/stream", json=_run_input("Weiter"))

    system_prompt = _state(mock_completion)
    assert "first_name, last_name" in system_prompt


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_tells_the_model_when_the_application_is_complete(
    mock_completion, mock_conv_service, mock_conv, profile_row, validation_engine
):
    validation_engine.return_value = {"is_complete": True, "missing_fields": []}
    mock_completion.return_value = _text_stream("Alles ist ausgefüllt.")

    client.post("/chat/stream", json=_run_input("Weiter"))

    system_prompt = _state(mock_completion)
    assert "Everything this application needs is answered" in system_prompt
    assert _quick_answers(mock_completion) is None


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_runs_server_tools_next_to_a_card(
    mock_completion, mock_conv_service, mock_conv, mock_db, profile_row
):
    mock_completion.return_value = _stream(
        SimpleNamespace(
            content=None,
            tool_calls=[
                SimpleNamespace(
                    index=0, id="call_data", function=SimpleNamespace(name="get_user_data", arguments="{}")
                ),
                SimpleNamespace(
                    index=1,
                    id="call_card",
                    function=SimpleNamespace(name="show_card", arguments=json.dumps(_card_args())),
                ),
            ],
        )
    )

    with patch("src.routes.llm.get_user_data", new_callable=AsyncMock) as mock_get_user_data:
        mock_get_user_data.return_value = {"first_name": None}
        response = client.post("/chat/stream", json=_run_input("Weiter"))

    assert [e["type"] for e in _events(response)][-2:] == ["TOOL_CALL_CHUNK", "RUN_FINISHED"]
    assert [t["metadata"]["tool_call_id"] for t in _stored(mock_conv_service, "tool")] == ["call_data"]
    assert mock_completion.call_count == 1


@pytest.mark.parametrize(
    "fields", [["not_a_column"], ["is_care_dependent"], ["first_name"]], ids=["unknown", "not open", "free answer"]
)
@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_rejects_cards_that_are_not_offered(
    mock_completion, fields, mock_conv_service, mock_conv, profile_row
):
    mock_completion.side_effect = [_card_stream(_card_args(fields)), _text_stream("Erzählen Sie mir davon.")]

    response = client.post("/chat/stream", json=_run_input("Hallo"))

    events = _events(response)
    assert not any(e["type"] == "TOOL_CALL_CHUNK" for e in events)
    assert events[-1]["type"] == "RUN_FINISHED"
    assert mock_completion.call_count == 2
    tool_result = json.loads(_stored(mock_conv_service, "tool")[0]["content"])
    assert tool_result["error"].startswith("These can't be asked as a quick answer now")


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_rejects_a_card_about_a_person_nobody_stored(
    mock_completion, mock_conv_service, mock_conv, profile_row
):
    mock_completion.side_effect = [_card_stream(_card_args(person="someone")), _text_stream("Gut.")]

    client.post("/chat/stream", json=_run_input("Hallo"))

    assert json.loads(_stored(mock_conv_service, "tool")[0]["content"])["error"].startswith("Unknown person: someone")


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_checks_a_card_against_what_an_earlier_write_left_open(
    mock_completion, mock_conv_service, mock_conv, profile_row, validation_engine
):
    validation_engine.side_effect = [_section("marital_status"), _section("partner.legal_gender")]
    write = SimpleNamespace(
        index=0, id="call_write", function=SimpleNamespace(name="update_user_data", arguments='{"updates": {}}')
    )
    card = SimpleNamespace(
        index=1,
        id="call_card",
        function=SimpleNamespace(
            name="show_card",
            arguments=json.dumps(
                _card_args(
                    ["legal_gender"],
                    person="partner",
                    option_labels={"legal_gender": {"Male": "Mann", "Female": "Frau", "Diverse": "Divers"}},
                )
            ),
        ),
    )
    mock_completion.return_value = _stream(SimpleNamespace(content=None, tool_calls=[write, card]))

    with patch("src.routes.llm.update_user_data", new_callable=AsyncMock, return_value={"status": "success"}):
        response = client.post("/chat/stream", json=_run_input("Ich bin verheiratet"))

    assert [e["toolCallId"] for e in _events(response) if e["type"] == "TOOL_CALL_CHUNK"] == ["call_card"]
    assert validation_engine.call_count == 2


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_lets_the_model_fix_missing_card_texts(mock_completion, mock_conv_service, mock_conv, profile_row):
    incomplete = _card_args(labels={"has_guardian": "Betreuer"})
    mock_completion.side_effect = [
        _card_stream(incomplete, call_id="call_1"),
        _card_stream(_card_args(), call_id="call_2"),
    ]

    response = client.post("/chat/stream", json=_run_input("Los geht's"))

    error = json.loads(_stored(mock_conv_service, "tool")[0]["content"])["error"]
    assert error.startswith("Fix the card texts and call show_card again")
    assert "labels.has_custodian" in error
    card_events = [e for e in _events(response) if e["type"] == "TOOL_CALL_CHUNK"]
    assert [e["toolCallId"] for e in card_events] == ["call_2"]


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_closes_a_card_the_user_did_not_click(mock_completion, mock_conv_service, mock_conv):
    mock_conv_service.get_conversation_context.return_value = [
        {"role": "user", "content": "Wohnkosten"},
        {
            "role": "assistant",
            "content": "Kurz zu Ihrer Wohnung:",
            "tool_calls": [{"id": "call_open", "function": {"name": "show_card", "arguments": "{}"}}],
        },
    ]
    mock_completion.return_value = _text_stream("Alles klar.")

    client.post("/chat/stream", json=_run_input("Die Miete ist 500 Euro"))

    stored = [c.kwargs for c in mock_conv_service.add_message.call_args_list]
    assert stored[0]["role"].value == "tool"
    assert stored[0]["metadata"] == {"tool_call_id": "call_open", "name": "show_card"}
    assert json.loads(stored[0]["content"]) == {"answered_in_text": True}
    assert stored[1]["role"].value == "user"


def _card_answer_input(tool_call_id: str, values: object) -> dict:
    body = _run_input("unused")
    body["messages"] = [
        {"id": "msg-2", "role": "tool", "toolCallId": tool_call_id, "content": json.dumps({"values": values})}
    ]
    return body


_OPEN_CARD_CONTEXT = [
    {"role": "user", "content": "Antrag"},
    {
        "role": "assistant",
        "content": "Fangen wir an:",
        "tool_calls": [{"id": "call_open", "function": {"name": "show_card", "arguments": json.dumps(_card_args())}}],
    },
]


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_saves_a_card_about_the_partner_onto_the_partner(
    mock_completion, mock_conv_service, mock_conv, profile_row
):
    profile_row.marital_status = "Married"
    card = _card_args(["legal_gender"], person="partner")
    mock_conv_service.get_conversation_context.return_value = [
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "c", "function": {"name": "show_card", "arguments": json.dumps(card)}}],
        }
    ]
    mock_completion.return_value = _text_stream("Danke.")

    response = client.post("/chat/stream", json=_card_answer_input("c", {"legal_gender": "Female"}))

    assert response.status_code == 200
    [partner] = profile_row.associated_persons
    assert (partner.association_type, partner.legal_gender) == ("Spouse", "Female")
    assert profile_row.legal_gender is None


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_offers_a_card_for_the_partners_open_choices(
    mock_completion, mock_conv_service, mock_conv, profile_row, validation_engine
):
    validation_engine.return_value = _section("partner.legal_gender")
    mock_completion.return_value = _text_stream("Und Ihre Frau?")

    client.post("/chat/stream", json=_run_input("Weiter"))

    assert _quick_answers(mock_completion) == "their partner: legal_gender"


@patch("src.routes.llm.write_profile_payload", wraps=write_profile_payload)
@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_saves_a_card_answer_and_continues(
    mock_completion, mock_write, mock_conv_service, mock_conv, profile_row, validation_engine
):
    mock_conv_service.get_conversation_context.return_value = _OPEN_CARD_CONTEXT
    validation_engine.return_value = _section("marital_status")
    mock_completion.return_value = _text_stream("Danke.")

    response = client.post(
        "/chat/stream",
        json=_card_answer_input("call_open", {"has_guardian": False, "has_custodian": True}),
    )

    assert response.status_code == 200
    assert (profile_row.has_guardian, profile_row.has_custodian) == (False, True)
    mock_write.assert_called_once()
    assert _streamed_text(_events(response)) == "Danke."
    stored = [c.kwargs for c in mock_conv_service.add_message.call_args_list]
    assert stored[0]["role"].value == "tool"
    assert json.loads(stored[0]["content"]) == {
        "card_id": CARD_ID,
        "saved": {"has_guardian": False, "has_custodian": True},
    }
    assert stored[0]["metadata"] == {"tool_call_id": "call_open", "name": "show_card"}
    assert not any(s["role"].value == "user" for s in stored)
    assert _quick_answers(mock_completion) == "the user: marital_status"


@patch("src.routes.llm.acompletion", new_callable=AsyncMock)
def test_chat_stream_rejects_a_card_answer_the_validation_engine_rejects(
    mock_completion, mock_conv_service, mock_conv, profile_row, profile_values
):
    mock_conv_service.get_conversation_context.return_value = _OPEN_CARD_CONTEXT
    profile_values.side_effect = _IBAN_REJECTED

    response = client.post(
        "/chat/stream",
        json=_card_answer_input("call_open", {"has_guardian": False, "has_custodian": True}),
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "iban: Invalid IBAN"
    assert profile_row.has_guardian is None
    mock_completion.assert_not_called()


@pytest.mark.parametrize(
    "values",
    [{"has_guardian": True}, {"iban": "DE00"}, {"has_guardian": "ja", "has_custodian": True}, "Anna"],
    ids=["missing field", "foreign field", "wrong type", "no object"],
)
def test_chat_stream_rejects_an_invalid_card_answer(values, mock_conv_service, mock_conv, profile_row):
    mock_conv_service.get_conversation_context.return_value = _OPEN_CARD_CONTEXT

    response = client.post("/chat/stream", json=_card_answer_input("call_open", values))

    assert response.status_code == 422
    mock_conv_service.add_message.assert_not_called()
    assert profile_row.has_guardian is None


@pytest.mark.parametrize(
    "context",
    [
        _OPEN_CARD_CONTEXT,
        _OPEN_CARD_CONTEXT + [{"role": "tool", "tool_call_id": "call_open", "content": "{}"}],
    ],
    ids=["other card", "already answered"],
)
def test_chat_stream_rejects_an_answer_without_its_open_card(context, mock_conv_service, mock_conv):
    mock_conv_service.get_conversation_context.return_value = context
    tool_call_id = "call_other" if len(context) == 2 else "call_open"

    response = client.post("/chat/stream", json=_card_answer_input(tool_call_id, {"has_guardian": True}))

    assert response.status_code == 409
    mock_conv_service.add_message.assert_not_called()


@pytest.mark.asyncio
async def test_update_user_data_updates_users_table(mock_db):
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.return_value = uuid.uuid4()

    mock_user = MagicMock(spec=DbUser)
    mock_user.update = MagicMock()
    mock_db.get.return_value = mock_user

    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await update_user_data({"email": "anna@example.org"}, current_user, mock_db, mock_user_service)

    assert result["status"] == "success"
    mock_db.commit.assert_called_once()


def _user_with_ingrid(mock_db) -> tuple[DbUser, AssociatedPersons]:
    ingrid = AssociatedPersons(
        id=uuid.uuid4(),
        association_type=AssociationType.SPOUSE,
        first_name="Ingrid",
        date_of_birth=date(1949, 11, 3),
        sort_order=0,
    )
    user = DbUser(id=uuid.uuid4())
    user.associated_persons = [ingrid]
    mock_db.get.return_value = user
    return user, ingrid


_HELMUT_LOGIN = AuthUser(user_id="auth-id", user_name="1234567890", session_id="session-id", is_authenticated=True)


@pytest.mark.asyncio
async def test_update_user_data_changes_a_person_in_place(mock_db):
    user, ingrid = _user_with_ingrid(mock_db)
    update = {"associated_persons": [{"id": str(ingrid.id), "previous_benefits_ref_no": "GS-TS-2021-4471"}]}

    result = await update_user_data(update, _HELMUT_LOGIN, mock_db, MagicMock())

    assert result["status"] == "success"
    assert user.associated_persons == [ingrid]
    assert (ingrid.previous_benefits_ref_no, ingrid.date_of_birth) == ("GS-TS-2021-4471", date(1949, 11, 3))


@pytest.mark.asyncio
async def test_update_user_data_needs_an_id_when_a_first_name_fits_several_people(mock_db):
    user, _ = _user_with_ingrid(mock_db)
    child = AssociatedPersons(
        id=uuid.uuid4(), association_type=AssociationType.CHILD, first_name="Ingrid", sort_order=1
    )
    user.associated_persons.append(child)

    ambiguous = await update_user_data(
        {"associated_persons": [{"first_name": "Ingrid", "birth_name": "Klar"}]}, _HELMUT_LOGIN, mock_db, MagicMock()
    )
    by_type = await update_user_data(
        {"associated_persons": [{"first_name": "Ingrid", "association_type": "Child", "birth_name": "Klar"}]},
        _HELMUT_LOGIN,
        mock_db,
        MagicMock(),
    )

    assert "several people are named" in ambiguous["error"]
    assert by_type["status"] == "success"
    assert child.birth_name == "Klar" and user.associated_persons[0].birth_name is None


@pytest.mark.asyncio
async def test_update_user_data_adds_a_person_without_id_and_keeps_the_others(mock_db):
    user, ingrid = _user_with_ingrid(mock_db)

    await update_user_data(
        {"associated_persons": [{"association_type": "Child", "first_name": "Jan"}]},
        _HELMUT_LOGIN,
        mock_db,
        MagicMock(),
    )

    assert [(p.first_name, p.sort_order) for p in user.associated_persons] == [("Ingrid", 0), ("Jan", 1)]


@pytest.mark.asyncio
async def test_update_user_data_matches_a_partner_sent_without_id(mock_db):
    user, ingrid = _user_with_ingrid(mock_db)
    update = {"associated_persons": [{"association_type": "Spouse", "has_guardian": False}]}

    result = await update_user_data(update, _HELMUT_LOGIN, mock_db, MagicMock())

    assert user.associated_persons == [ingrid]
    assert ingrid.has_guardian is False
    assert result["associated_persons"] == [
        {"id": str(ingrid.id), "first_name": "Ingrid", "association_type": AssociationType.SPOUSE}
    ]


@pytest.mark.asyncio
async def test_update_user_data_rejects_an_unknown_person_id(mock_db):
    _user_with_ingrid(mock_db)

    result = await update_user_data(
        {"associated_persons": [{"id": str(uuid.uuid4()), "first_name": "X"}]}, _HELMUT_LOGIN, mock_db, MagicMock()
    )

    assert result["error"].startswith("associated_persons: no stored person with id")
    mock_db.commit.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["nonexistent_field", "phone_number", "district", "monthly_expenses_total"])
async def test_update_user_data_rejects_unknown_and_unwritable_fields(field, mock_db):
    """phone_number is the login; district and monthly_expenses_total are derived."""
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.return_value = uuid.uuid4()

    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await update_user_data({field: "value"}, current_user, mock_db, mock_user_service)

    assert result == {"error": f"Unknown fields: {field}"}
    mock_db.commit.assert_not_called()


@pytest.mark.asyncio
async def test_update_user_data_stores_nothing_the_validation_engine_rejects(mock_db, profile_values):
    profile_values.side_effect = _IBAN_REJECTED
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.return_value = uuid.uuid4()
    mock_db.get.return_value = MagicMock(spec=DbUser)
    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await update_user_data({"iban": "DE89370400440532013001"}, current_user, mock_db, mock_user_service)

    assert result == {"error": "iban: Invalid IBAN"}
    profile_values.assert_called_once_with({"iban": "DE89370400440532013001"}, [])
    mock_db.commit.assert_not_called()


@pytest.mark.asyncio
async def test_update_user_data_db_error_rollback(mock_db):
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.return_value = uuid.uuid4()

    mock_user = MagicMock(spec=DbUser)
    mock_user.update = MagicMock()
    mock_db.get.return_value = mock_user
    mock_db.commit.side_effect = Exception("DB error")

    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await update_user_data({"email": "anna@example.org"}, current_user, mock_db, mock_user_service)

    assert result == {"error": "Database error during user data update."}
    mock_db.rollback.assert_called()


@pytest.mark.asyncio
async def test_update_user_data_raises_404_if_not_found(mock_db):
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.return_value = uuid.uuid4()

    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await update_user_data({"first_name": "Test Name"}, current_user, mock_db, mock_user_service)

    assert result == {"error": "Row not found in table 'users' for user."}


@pytest.mark.asyncio
async def test_get_user_data_returns_serialized_fields(mock_db):
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.return_value = uuid.uuid4()

    mock_user = SimpleNamespace(
        id=uuid.uuid4(),
        first_name="Anna",
        legal_gender=GenderType.FEMALE,
        date_of_birth=date(1990, 5, 15),
        rent_total=decimal.Decimal("550.00"),
        zip_code="10178",
        city="Berlin",
        street="Rathausstraße",
    )
    mock_db.get.return_value = mock_user

    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await get_user_data(current_user, mock_db, mock_user_service)

    assert result["first_name"] == "Anna"
    assert result["legal_gender"] == "Female"
    assert result["date_of_birth"] == "1990-05-15"
    assert result["rent_total"] == "550.00"
    assert result["zip_code"] == "10178"
    assert result["city"] == "Berlin"
    assert result["street"] == "Rathausstraße"
    mock_user_service.get_internal_user_id.assert_called_once_with("1234567890")


@pytest.mark.asyncio
async def test_get_user_data_returns_error_when_user_missing(mock_db):
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.return_value = uuid.uuid4()

    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await get_user_data(current_user, mock_db, mock_user_service)

    assert result == {"error": "User not found in the database."}


@pytest.mark.asyncio
async def test_get_user_data_returns_error_when_internal_lookup_fails(mock_db):
    mock_user_service = MagicMock()
    mock_user_service.get_internal_user_id.side_effect = HTTPException(
        status_code=404, detail="User not found in internal database"
    )

    current_user = AuthUser(
        user_id="test-auth-id", user_name="1234567890", session_id="test-session-id", is_authenticated=True
    )

    result = await get_user_data(current_user, mock_db, mock_user_service)

    assert result == {"error": "User not found in the database."}


def test_list_conversations(mock_conv_service):
    """Test listing all conversations for the current user."""
    user_id = uuid.uuid4()

    conv1 = MagicMock()
    conv1.id = uuid.uuid4()
    conv1.user_id = user_id
    conv1.status.value = "in_progress"
    conv1.created_at = MagicMock()
    conv1.created_at.isoformat.return_value = "2024-01-01T00:00:00"
    conv1.updated_at = MagicMock()
    conv1.updated_at.isoformat.return_value = "2024-01-02T00:00:00"

    mock_conv_service.get_user_conversations.return_value = [conv1]

    response = client.get("/conversations")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "in_progress"


def test_get_conversation_messages(mock_conv_service):
    """Test getting messages for a specific conversation."""
    conversation_id = uuid.uuid4()

    msg1 = MagicMock()
    msg1.id = uuid.uuid4()
    msg1.message_role.value = "user"
    msg1.content = "Hello"
    msg1.message_metadata = {}
    msg1.created_at = MagicMock()
    msg1.created_at.isoformat.return_value = "2024-01-01T00:00:00"

    mock_conv_service.get_conversation_messages.return_value = [msg1]

    response = client.get(f"/conversations/{conversation_id}/messages")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["message_role"] == "user"
    assert data[0]["content"] == "Hello"


def test_close_conversation(mock_conv_service):
    """Test closing a conversation."""
    user_id = uuid.uuid4()
    conversation_id = uuid.uuid4()

    closed_conv = MagicMock()
    closed_conv.id = conversation_id
    closed_conv.user_id = user_id
    closed_conv.status.value = "closed"
    closed_conv.created_at = MagicMock()
    closed_conv.created_at.isoformat.return_value = "2024-01-01T00:00:00"
    closed_conv.updated_at = MagicMock()
    closed_conv.updated_at.isoformat.return_value = "2024-01-02T00:00:00"

    mock_conv_service.close_conversation.return_value = closed_conv

    response = client.post(f"/conversations/{conversation_id}/close")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "closed"


def test_delete_conversation(mock_conv_service):
    """Test deleting a conversation."""
    conversation_id = uuid.uuid4()

    response = client.delete(f"/conversations/{conversation_id}")

    assert response.status_code == 200
    data = response.json()
    assert data == {"message": "Conversation deleted"}
    mock_conv_service.delete_conversation.assert_called_once_with(conversation_id)
