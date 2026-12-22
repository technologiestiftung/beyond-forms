import json
import re
import uuid
from datetime import datetime
from typing import Optional
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    RetryPromptPart,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import DeltaToolCall, FunctionModel
from sqlalchemy.orm import Session

from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from src.db import get_db
from src.agent.tools import ANSWERED_IN_CHAT
from src.main import app
from src.prompts import GREETING
from src.models import Users as DbUser, UserApplications
from src.services.conversation_service import ConversationService, get_conversation_service
from src.services.user_service import ProfileValuesRejected, write_profile_payload

client = TestClient(app)


class Script:
    """The model's responses in order, each a list of text and tool calls; an exception in it is raised there.
    Records the messages every request sent."""

    def __init__(self):
        self.responses: list[list] = []
        self.requests: list[list[ModelMessage]] = []

    def respond(self, *responses: list) -> None:
        self.responses.extend(responses)

    async def stream(self, messages, info):
        self.requests.append(messages)
        for index, part in enumerate(self.responses.pop(0)):
            if isinstance(part, Exception):
                raise part
            if isinstance(part, str):
                yield part
            else:
                yield {
                    index: DeltaToolCall(
                        name=part.tool_name, json_args=part.args_as_json_str(), tool_call_id=part.tool_call_id
                    )
                }


def call(name: str, call_id: str = "call_1", **args) -> ToolCallPart:
    return ToolCallPart(name, args, tool_call_id=call_id)


@pytest.fixture
def model():
    script = Script()
    with patch("src.routes.llm.build_model", return_value=FunctionModel(stream_function=script.stream)):
        yield script


@pytest.fixture
def mock_db():
    return MagicMock(spec=Session)


@pytest.fixture
def conv_service():
    service = MagicMock(spec=ConversationService)
    service.get_or_create_in_progress_conversation.return_value.id = uuid.uuid4()
    service.load_model_messages.return_value = []
    service.save_model_messages.return_value = None
    return service


@pytest.fixture(autouse=True)
def override_dependencies(mock_db, conv_service):
    def user():
        return AuthUser(user_id="test-auth-id", user_name="1234567890", session_id="s", is_authenticated=True)

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = user
    app.dependency_overrides[require_authenticated_user] = user
    app.dependency_overrides[get_conversation_service] = lambda: conv_service
    yield
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def validation_engine():
    """The validation engine's missing fields; unreachable unless a test says otherwise."""
    with patch("src.agent.application_state.missing_fields", return_value=None) as missing_fields:
        yield missing_fields


@pytest.fixture(autouse=True)
def profile_values():
    """The validation engine's check of the values a write sends; accepts them unless a test says otherwise."""
    with (
        patch("src.agent.tools.check_profile_values") as check,
        patch("src.chat_cards.check_profile_values", new=check),
    ):
        yield check


@pytest.fixture(autouse=True)
def no_profile():
    with patch("src.routes.llm._load_user_row", return_value=None) as load:
        yield load


def _section(*fields: str) -> dict:
    """An engine answer whose open fields are these, in `personal_details`; `partner.x` is the partner's."""
    paths = [
        f"personal_details -> {'partner -> ' + f[8:] if f.startswith('partner.') else 'applicant -> ' + f}"
        for f in fields
    ]
    return {"is_complete": False, "missing_field_count": len(paths), "missing_fields": paths}


@pytest.fixture
def profile_row(no_profile, validation_engine):
    row = DbUser(user_applications=[UserApplications(form_type="antrag_grundsicherung_im_alter", status="in_progress")])
    validation_engine.return_value = _section("first_name", "marital_status", "displaced_status")
    no_profile.return_value = row
    return row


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


def _card_answer(call_id: str, card: dict, values: object) -> dict:
    """A click on a card: resumes its interrupt with the card's arguments and the values."""
    body = _run_input("unused")
    body["messages"] = []
    body["resume"] = [
        {
            "interruptId": f"int-{call_id}",
            "status": "resolved",
            "payload": {"approved": True, "editedArgs": {"card": card, "values": values}},
        }
    ]
    return body


def _events(response) -> list[dict]:
    return [json.loads(line[len("data: ") :]) for line in response.text.splitlines() if line.startswith("data: ")]


def _streamed_text(events: list[dict]) -> str:
    return "".join(e["delta"] for e in events if e["type"] == "TEXT_MESSAGE_CONTENT")


def _interrupts(events: list[dict]) -> list[dict]:
    outcome = events[-1].get("outcome") or {}
    return outcome.get("interrupts", []) if outcome.get("type") == "interrupt" else []


def _saved(conv_service) -> list[ModelMessage]:
    """Every message stored, by the run's save at its end or added during the run, in order."""
    return [
        m
        for name, args, _ in conv_service.mock_calls
        if name in ("save_model_messages", "add_model_messages")
        for m in args[1]
    ]


def _parts(messages: list[ModelMessage], kind: type) -> list:
    return [p for m in messages for p in m.parts if isinstance(p, kind)]


def _tool_result(model: Script, request: int, name: Optional[str] = None):
    """What the model was told a tool returned, in the given request."""
    parts = [
        p
        for p in model.requests[request][-1].parts
        if isinstance(p, (ToolReturnPart, RetryPromptPart)) and (name is None or p.tool_name == name)
    ]
    return parts[0].content


def _state(model: Script, request: int = 0) -> str:
    """The application state the model is told, or "" without one."""
    prompts = _parts(model.requests[request][-1:], UserPromptPart)
    return next((p.content for p in prompts if p.content.startswith("[Application state")), "")


def _quick_answers(model: Script, request: int = 0):
    """The open quick answers the application state lists, by person."""
    match = re.search(r"Open quick answers - (.+)", _state(model, request))
    return match and match.group(1)


CARD_FIELDS = ["marital_status", "displaced_status"]
CARD_ID = "marital_status,displaced_status"
_LABELS = {"marital_status": "Familienstand", "displaced_status": "Vertriebenenstatus", "legal_gender": "Geschlecht"}


def _options(field: str) -> list:
    column = DbUser.__table__.columns.get(field)
    return list(getattr(column.type, "enums", ["true", "false"])) if column is not None else ["true", "false"]


def _card(fields: list = CARD_FIELDS, **overrides) -> dict:
    card = {
        "fields": fields,
        "question": "Wie ist Ihre Lage?",
        "labels": {field: _LABELS.get(field, field) for field in fields},
        "option_labels": {field: {option: option for option in _options(field)} for field in fields},
    }
    return {**card, **overrides}


def _open_card(card: dict, call_id: str = "call_open") -> list[ModelMessage]:
    return [
        ModelRequest(parts=[UserPromptPart(content="Antrag")]),
        ModelResponse(
            parts=[TextPart(content="Fangen wir an:"), ToolCallPart("show_card", {"card": card}, tool_call_id=call_id)]
        ),
    ]


_IBAN_REJECTED = ProfileValuesRejected(
    {
        "validation_errors": {
            "iban": [{"field_path": "iban", "message": "Invalid IBAN", "type": "iban_invalid_checksum"}]
        }
    }
)


# ── Plain turns ───────────────────────────────────────────────────────


def test_chat_stream_streams_the_reply_and_saves_the_turn(model, conv_service):
    model.respond(["Hello! ", "How can I help you?"])

    response = client.post("/chat/stream", json=_run_input("Hello"))

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _events(response)
    assert events[0]["type"] == "RUN_STARTED"
    assert events[-1]["type"] == "RUN_FINISHED"
    assert events[-1]["runId"] == "run-1"
    assert _streamed_text(events) == "Hello! How can I help you?"
    saved = _saved(conv_service)
    assert [p.content for p in _parts(saved, UserPromptPart)] == ["Hello"]
    assert [p.content for p in _parts(saved, TextPart)] == [GREETING, "Hello! How can I help you?"]


def test_chat_stream_opens_a_new_chat_with_the_greeting(model, conv_service):
    model.respond(["Gern."])

    client.post("/chat/stream", json=_run_input("Ja"))

    greeting = model.requests[0][0]
    assert isinstance(greeting, ModelResponse) and greeting.parts == [TextPart(content=GREETING)]
    assert [p.content for p in _parts(_saved(conv_service), TextPart)] == [GREETING, "Gern."]


def test_chat_stream_greets_only_in_the_first_chat(model, conv_service):
    conv_service.is_first_chat.return_value = False
    model.respond(["Hallo!"])

    client.post("/chat/stream", json=_run_input("Hallo"))

    assert GREETING not in [p.content for p in _parts(model.requests[0], TextPart)]


def test_chat_stream_continues_the_stored_conversation(model, conv_service):
    conv_service.load_model_messages.return_value = [
        ModelRequest(parts=[UserPromptPart(content="Ich heiße Anna")]),
        ModelResponse(parts=[TextPart(content="Hallo Anna!")]),
    ]
    model.respond(["Gern."])

    client.post("/chat/stream", json=_run_input("Weiter"))

    assert [p.content for p in _parts(model.requests[0], UserPromptPart)] == ["Ich heiße Anna", "Weiter"]
    assert [p.content for p in _parts(_saved(conv_service), UserPromptPart)] == ["Weiter"]


def test_chat_stream_runs_tools_and_saves_their_calls(model, conv_service, profile_row, mock_db):
    profile_row.first_name = "Anna"
    model.respond(
        [call("get_user_data", "call_get")],
        [call("update_user_data", "call_update", rent_total=550)],
        ["Ihre Miete ist gespeichert."],
    )

    with patch("src.agent.tools.write_profile_payload") as write:
        response = client.post("/chat/stream", json=_run_input("Meine Miete ist 550"))

    assert _streamed_text(_events(response)) == "Ihre Miete ist gespeichert."
    assert _tool_result(model, 1, "get_user_data")["first_name"] == "Anna"
    assert _tool_result(model, 2, "update_user_data") == {"status": "success"}
    assert write.call_args.args[2].rent_total == 550
    mock_db.commit.assert_called()
    assert [p.tool_name for p in _parts(_saved(conv_service), ToolCallPart)] == ["get_user_data", "update_user_data"]


def test_chat_stream_unauthenticated():
    async def raise_401():
        raise HTTPException(status_code=401, detail="Missing authentication token")

    app.dependency_overrides[require_authenticated_user] = raise_401

    assert client.post("/chat/stream", json=_run_input("Hello")).status_code == 401


def test_chat_stream_rejects_empty_user_message(model):
    assert client.post("/chat/stream", json=_run_input("   ")).status_code == 422


@pytest.mark.parametrize("partial", [[], ["Hal"]], ids=["before any text", "mid-answer"])
def test_chat_stream_hides_a_failed_run_and_keeps_the_users_message(partial, model, conv_service):
    model.respond([*partial, RuntimeError("vertex credentials expired")])

    response = client.post("/chat/stream", json=_run_input("Hallo"))

    events = _events(response)
    assert events[-1] == {**events[-1], "type": "RUN_ERROR", "message": "Streaming Error"}
    assert not any(e["type"] == "RUN_FINISHED" for e in events)
    assert [p.content for p in _parts(_saved(conv_service), UserPromptPart)] == ["Hallo"]


def test_chat_stream_closes_the_open_card_of_a_failed_run(model, conv_service):
    conv_service.load_model_messages.return_value = _open_card(_card())
    model.respond([RuntimeError("down")])

    client.post("/chat/stream", json=_run_input("Die Miete ist 500 Euro"))

    [turn] = _saved(conv_service)
    assert [(type(p).__name__, getattr(p, "outcome", None)) for p in turn.parts] == [
        ("ToolReturnPart", "denied"),
        ("UserPromptPart", None),
    ]


# ── Application state ─────────────────────────────────────────────────


def test_chat_stream_tells_no_state_without_a_profile(model):
    model.respond(["Hallo!"])

    client.post("/chat/stream", json=_run_input("Hallo"))

    assert _state(model) == ""


@pytest.mark.parametrize(
    "evaluation",
    [None, {"is_complete": True, "missing_fields": []}, _section("partner.first_name")],
    ids=["down", "done", "no columns"],
)
def test_chat_stream_offers_no_card_when_the_rules_have_none(evaluation, model, profile_row, validation_engine):
    validation_engine.return_value = evaluation
    model.respond(["Hallo!"])

    client.post("/chat/stream", json=_run_input("Hallo"))

    assert _quick_answers(model) is None


def test_chat_stream_takes_the_state_from_the_last_worked_on_form_the_engine_knows(
    model, profile_row, validation_engine
):
    profile_row.user_applications.append(
        UserApplications(form_type="antrag_wohngeld", status="in_progress", updated_at=datetime(2026, 12, 1))
    )
    validation_engine.side_effect = [None, _section("has_guardian")]
    model.respond(["Weiter."])

    client.post("/chat/stream", json=_run_input("Weiter"))

    assert [c.args[0] for c in validation_engine.call_args_list] == [
        "antrag_wohngeld",
        "antrag_grundsicherung_im_alter",
    ]
    assert _state(model).startswith("[Application state of `antrag_grundsicherung_im_alter`")


def test_chat_stream_guides_through_the_default_form_without_an_open_application(model, profile_row, validation_engine):
    profile_row.user_applications[0].status = "submitted"
    validation_engine.return_value = _section("has_guardian")
    model.respond(["Hallo!"])

    client.post("/chat/stream", json=_run_input("Hallo"))

    assert validation_engine.call_args.args[0] == "antrag_grundsicherung_im_alter"
    assert "antrag_grundsicherung_im_alter" in _state(model)


def test_chat_stream_never_lets_the_model_call_an_open_application_complete(model, profile_row, validation_engine):
    validation_engine.return_value = _section("partner.first_name", "partner.last_name")
    model.respond(["Weiter geht's."])

    client.post("/chat/stream", json=_run_input("Sind wir fertig?"))

    assert "not complete" in _state(model)


def test_chat_stream_asks_free_answers_in_conversation(model, profile_row, validation_engine):
    validation_engine.return_value = _section("first_name", "last_name")
    model.respond(["Wie heißen Sie?"])

    client.post("/chat/stream", json=_run_input("Weiter"))

    assert "first_name, last_name" in _state(model)


def test_chat_stream_tells_the_model_when_the_application_is_complete(model, profile_row, validation_engine):
    validation_engine.return_value = {"is_complete": True, "missing_fields": []}
    model.respond(["Alles ist ausgefüllt."])

    client.post("/chat/stream", json=_run_input("Weiter"))

    assert "Everything this application needs is answered" in _state(model)
    assert _quick_answers(model) is None


def test_chat_stream_offers_a_card_for_the_partners_open_choices(model, profile_row, validation_engine):
    validation_engine.return_value = _section("partner.legal_gender")
    model.respond(["Und Ihre Frau?"])

    client.post("/chat/stream", json=_run_input("Weiter"))

    assert _quick_answers(model) == "their partner: legal_gender"


def test_chat_stream_recomputes_the_state_after_a_write_and_never_saves_it(
    model, conv_service, profile_row, validation_engine
):
    validation_engine.side_effect = [_section("marital_status"), _section("partner.legal_gender")]
    model.respond([call("update_user_data", marital_status="Married")], ["Und Ihre Frau?"])

    with patch("src.agent.tools.write_profile_payload"):
        client.post("/chat/stream", json=_run_input("Ich bin verheiratet"))

    assert _quick_answers(model, 0) == "the user: marital_status"
    assert _quick_answers(model, 1) == "their partner: legal_gender"
    assert not any(p.content.startswith("[Application state") for p in _parts(_saved(conv_service), UserPromptPart))


# ── Showing a card ────────────────────────────────────────────────────


def test_chat_stream_show_card_sends_the_built_card_and_pauses(model, conv_service, profile_row):
    model.respond(["Fangen wir an:", call("show_card", "call_card_1", card=_card())])

    response = client.post("/chat/stream", json=_run_input("Ich möchte meinen Grundsicherungsantrag ausfüllen"))

    assert _quick_answers(model) == "the user: marital_status, displaced_status"
    events = _events(response)
    assert events[-1]["type"] == "RUN_FINISHED"
    [interrupt] = _interrupts(events)
    assert interrupt["id"] == "int-call_card_1"
    assert interrupt["metadata"]["card"] == {
        "card_id": CARD_ID,
        "question": "Wie ist Ihre Lage?",
        "inputs": [
            {
                "field": field,
                "kind": "choice",
                "label": _LABELS[field],
                "options": [{"value": o, "label": o} for o in _options(field)],
            }
            for field in CARD_FIELDS
        ],
    }
    assert interrupt["metadata"]["args"] == {"card": _card()}
    assert len(model.requests) == 1
    saved = _saved(conv_service)
    assert [p.tool_call_id for p in _parts(saved, ToolCallPart)] == ["call_card_1"]
    assert _parts(saved, ToolReturnPart) == []


def test_chat_stream_runs_server_tools_next_to_a_card(model, profile_row):
    model.respond([call("get_user_data", "call_data"), call("show_card", "call_card", card=_card())])

    response = client.post("/chat/stream", json=_run_input("Weiter"))

    assert [i["id"] for i in _interrupts(_events(response))] == ["int-call_card"]
    assert len(model.requests) == 1


@pytest.mark.parametrize(
    "fields", [["not_a_column"], ["is_care_dependent"], ["first_name"]], ids=["unknown", "not open", "free answer"]
)
def test_chat_stream_rejects_cards_that_are_not_offered(fields, model, profile_row):
    model.respond([call("show_card", card=_card(fields))], ["Erzählen Sie mir davon."])

    response = client.post("/chat/stream", json=_run_input("Hallo"))

    assert _interrupts(_events(response)) == []
    assert _tool_result(model, 1)["error"].startswith("These can't be asked as a quick answer now")


def test_chat_stream_asks_yes_or_no_in_the_chat(model, profile_row, validation_engine):
    validation_engine.return_value = _section("has_guardian")
    model.respond([call("show_card", card=_card(["has_guardian"]))], ["Haben Sie eine Betreuung?"])

    response = client.post("/chat/stream", json=_run_input("Weiter"))

    assert _quick_answers(model) is None
    assert _interrupts(_events(response)) == []
    assert _tool_result(model, 1)["error"].startswith("These can't be asked as a quick answer now")


def test_chat_stream_rejects_an_empty_person_before_showing_the_card(model, profile_row):
    model.respond([call("show_card", card=_card(person=""))], ["Gut."])

    response = client.post("/chat/stream", json=_run_input("Hallo"))

    assert _interrupts(_events(response)) == []
    [error] = _tool_result(model, 1)
    assert error["loc"] == ["card", "person"]


def test_chat_stream_rejects_a_card_about_a_person_nobody_stored(model, profile_row):
    model.respond([call("show_card", card=_card(person="someone"))], ["Gut."])

    client.post("/chat/stream", json=_run_input("Hallo"))

    assert _tool_result(model, 1)["error"].startswith("Unknown person: someone")


def test_chat_stream_checks_a_card_against_what_an_earlier_write_left_open(model, profile_row, validation_engine):
    validation_engine.side_effect = [_section("marital_status"), _section("partner.legal_gender")]
    partner_card = _card(
        ["legal_gender"],
        person="partner",
        option_labels={"legal_gender": {"Male": "Mann", "Female": "Frau", "Diverse": "Divers"}},
    )
    model.respond(
        [
            call("update_user_data", "call_write", marital_status="Married"),
            call("show_card", "call_card", card=partner_card),
        ]
    )

    with patch("src.agent.tools.write_profile_payload"):
        response = client.post("/chat/stream", json=_run_input("Ich bin verheiratet"))

    assert [i["id"] for i in _interrupts(_events(response))] == ["int-call_card"]
    assert validation_engine.call_count == 2


def test_chat_stream_lets_the_model_fix_missing_card_texts(model, profile_row):
    incomplete = _card(labels={"marital_status": "Familienstand"})
    model.respond([call("show_card", "call_1", card=incomplete)], [call("show_card", "call_2", card=_card())])

    response = client.post("/chat/stream", json=_run_input("Los geht's"))

    error = _tool_result(model, 1)["error"]
    assert error.startswith("Fix the card texts and call show_card again")
    assert "labels.displaced_status" in error
    assert [i["id"] for i in _interrupts(_events(response))] == ["int-call_2"]


def test_chat_stream_shows_one_card_per_answer(model, profile_row):
    model.respond(
        [call("show_card", "call_1", card=_card()), call("show_card", "call_2", card=_card())],
        ["Nur eine Frage auf einmal."],
    )

    response = client.post("/chat/stream", json=_run_input("Los"))

    assert [i["id"] for i in _interrupts(_events(response))] == ["int-call_1"]


# ── Answering a card ──────────────────────────────────────────────────


def test_chat_stream_closes_a_card_the_user_did_not_click(model, conv_service):
    conv_service.load_model_messages.return_value = _open_card(_card())
    model.respond(["Alles klar."])

    client.post("/chat/stream", json=_run_input("Die Miete ist 500 Euro"))

    sent = model.requests[0][-1]
    assert [type(p).__name__ for p in sent.parts] == ["ToolReturnPart", "UserPromptPart"]
    assert sent.parts[0].tool_call_id == "call_open"
    assert sent.parts[0].content == ANSWERED_IN_CHAT


_ANSWERED_CARD = [
    *_open_card(_card()),
    ModelRequest(parts=[ToolReturnPart("show_card", {"saved": {}}, tool_call_id="call_open")]),
    ModelResponse(parts=[TextPart(content="Danke.")]),
]
# the paused run stored the write's result, the resumed one the card's: two requests in a row
_WRITE_AND_CARD = [
    ModelRequest(parts=[UserPromptPart(content="Ich bin Erika")]),
    ModelResponse(
        parts=[
            ToolCallPart("update_user_data", {"first_name": "Erika"}, tool_call_id="call_write"),
            ToolCallPart("show_card", {"card": _card()}, tool_call_id="call_open"),
        ]
    ),
    ModelRequest(parts=[ToolReturnPart("update_user_data", {"status": "success"}, tool_call_id="call_write")]),
]


@pytest.mark.parametrize(
    "history",
    [
        [*_WRITE_AND_CARD, *_ANSWERED_CARD[2:]],
        _WRITE_AND_CARD,
    ],
    ids=["after a card round", "card still open"],
)
def test_chat_stream_saves_the_users_message_after_adjacent_requests(history, model, conv_service):
    conv_service.load_model_messages.return_value = history
    model.respond(["Alles klar."])

    client.post("/chat/stream", json=_run_input("Nein, beides nicht"))

    saved = _saved(conv_service)
    assert [p.content for p in _parts(saved, UserPromptPart)] == ["Nein, beides nicht"]
    assert [p.content for p in _parts(saved, TextPart)] == ["Alles klar."]
    assert not _parts(saved, ToolCallPart)


@patch("src.chat_cards.write_profile_payload", wraps=write_profile_payload)
def test_chat_stream_saves_a_card_answer_and_continues(mock_write, model, conv_service, profile_row, validation_engine):
    conv_service.load_model_messages.return_value = _open_card(_card())
    validation_engine.return_value = _section("marital_status")
    model.respond(["Danke."])
    values = {"marital_status": "Widowed", "displaced_status": "none"}

    response = client.post("/chat/stream", json=_card_answer("call_open", _card(), values))

    assert response.status_code == 200
    assert (profile_row.marital_status, profile_row.displaced_status) == ("Widowed", "none")
    mock_write.assert_called_once()
    assert _streamed_text(_events(response)) == "Danke."
    assert _tool_result(model, 0, "show_card") == {"card_id": CARD_ID, "saved": values}
    assert _quick_answers(model) == "the user: marital_status"
    saved = _saved(conv_service)
    assert [p.tool_call_id for p in _parts(saved, ToolReturnPart)] == ["call_open"]
    assert _parts(saved, UserPromptPart) == []


def test_chat_stream_saves_a_card_about_the_partner_onto_the_partner(model, conv_service, profile_row):
    profile_row.marital_status = "Married"
    card = _card(["legal_gender"], person="partner")
    conv_service.load_model_messages.return_value = _open_card(card, "c")
    model.respond(["Danke."])

    response = client.post("/chat/stream", json=_card_answer("c", card, {"legal_gender": "Female"}))

    assert response.status_code == 200
    [partner] = profile_row.associated_persons
    assert (partner.association_type, partner.legal_gender) == ("Spouse", "Female")
    assert profile_row.legal_gender is None


def test_chat_stream_closes_the_card_with_its_answer_when_the_reply_fails(model, conv_service, profile_row):
    conv_service.load_model_messages.return_value = _open_card(_card())
    model.respond([RuntimeError("down")])
    values = {"marital_status": "Widowed", "displaced_status": "none"}

    response = client.post("/chat/stream", json=_card_answer("call_open", _card(), values))

    assert _events(response)[-1]["type"] == "RUN_ERROR"
    assert (profile_row.marital_status, profile_row.displaced_status) == ("Widowed", "none")
    [added] = conv_service.add_model_messages.call_args.args[1]
    assert [(p.tool_call_id, p.content) for p in added.parts] == [("call_open", {"card_id": CARD_ID, "saved": values})]
    conv_service.save_model_messages.assert_not_called()


def test_chat_stream_tells_the_model_when_the_validation_engine_rejects_a_card_answer(
    model, conv_service, profile_row, profile_values
):
    conv_service.load_model_messages.return_value = _open_card(_card())
    profile_values.side_effect = _IBAN_REJECTED
    model.respond(["Das hat nicht geklappt."])

    client.post(
        "/chat/stream",
        json=_card_answer("call_open", _card(), {"marital_status": "Widowed", "displaced_status": "none"}),
    )

    assert _tool_result(model, 0, "show_card") == {"error": "The answer was not saved: iban: Invalid IBAN"}
    assert profile_row.marital_status is None


@pytest.mark.parametrize(
    "values",
    [{"marital_status": "Widowed"}, {"iban": "DE00"}, {"marital_status": True, "displaced_status": "none"}],
    ids=["missing field", "foreign field", "wrong type"],
)
def test_chat_stream_saves_no_invalid_card_answer(values, model, conv_service, profile_row, mock_db):
    conv_service.load_model_messages.return_value = _open_card(_card())
    model.respond(["Bitte noch einmal."])

    client.post("/chat/stream", json=_card_answer("call_open", _card(), values))

    assert _tool_result(model, 0, "show_card")["error"].startswith("The answer was not saved")
    assert profile_row.marital_status is None
    mock_db.commit.assert_not_called()


def test_chat_stream_rejects_an_answer_that_changes_the_card(model, conv_service, profile_row):
    conv_service.load_model_messages.return_value = _open_card(_card())
    model.respond(["Bitte noch einmal."])
    changed = _card(["iban"], labels={"iban": "IBAN"})

    client.post("/chat/stream", json=_card_answer("call_open", changed, {"iban": "DE89370400440532013000"}))

    assert _tool_result(model, 0, "show_card") == {"error": "The answer does not match the card that was shown."}


@pytest.mark.parametrize(
    "history",
    [
        _open_card(_card(), "call_other"),
        [
            *_open_card(_card()),
            ModelRequest(parts=[ToolReturnPart("show_card", {"card_id": CARD_ID}, tool_call_id="call_open")]),
        ],
    ],
    ids=["other card", "already answered"],
)
def test_chat_stream_rejects_an_answer_without_its_open_card(history, model, conv_service):
    conv_service.load_model_messages.return_value = history

    response = client.post("/chat/stream", json=_card_answer("call_open", _card(), {"marital_status": "Widowed"}))

    assert response.status_code == 409
    conv_service.save_model_messages.assert_not_called()


def test_chat_stream_rejects_a_card_answer_that_is_too_long(model, conv_service):
    conv_service.load_model_messages.return_value = _open_card(_card())

    response = client.post("/chat/stream", json=_card_answer("call_open", _card(), {"marital_status": "x" * 5000}))

    assert response.status_code == 422


@pytest.mark.parametrize(
    "entry",
    [
        {"interruptId": "call_open", "status": "resolved", "payload": {"approved": True}},
        {"interruptId": "int-call_open", "status": "resolved", "payload": {"approved": "yes"}},
    ],
    ids=["no interrupt prefix", "invalid payload"],
)
def test_chat_stream_rejects_an_invalid_card_answer_as_422(entry, model, conv_service):
    conv_service.load_model_messages.return_value = _open_card(_card())
    body = _card_answer("call_open", _card(), {})
    body["resume"] = [entry]

    response = client.post("/chat/stream", json=body)

    assert response.status_code == 422
    assert model.requests == []
