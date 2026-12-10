import asyncio
import datetime
import enum
import json
import typing
import logging
from functools import partial
from typing import Optional
import os
import uuid

from fastapi import APIRouter, Body, Depends, HTTPException, WebSocket
from fastapi.responses import StreamingResponse

from pydantic import ValidationError
from pydantic.fields import FieldInfo
from sqlalchemy.orm import Session
from google import genai
from google.genai import types as genai_types
from litellm import acompletion
from langfuse import get_client, observe, propagate_attributes

from src.db import get_db
from src.models import (
    AssetEntriesCreate,
    AssociatedPersons,
    AssociatedPersonsCreate,
    AssociatedPersonsUpdate,
    AssociationType,
    BenefitClaimEntriesCreate,
    ChatMessageRoleType,
    ExpenseEntriesCreate,
    IncomeEntriesCreate,
    MaritalStatusType,
    StatusType,
    Users as DbUser,
    UsersPublicWithRelations,
    UsersUpdate,
)
from src.prompts import SYSTEM_PROMPT, generate_tool_usage_prompt
from src.services.user_service import (
    RELATION_KEYS,
    ProfileWriteError,
    UserService,
    apply_profile_key,
    get_user_service,
    ordered_profile_items,
    write_profile_payload,
    ProfileValuesRejected,
    ValidationEngineUnavailable,
    check_profile_values,
    missing_fields,
)
from src.services.conversation_service import ConversationService, get_conversation_service
from src.services.rag_service import search_knowledge_base
from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from src.tools import AVAILABLE_TOOLS, SHOW_CARD_TOOL_NAME
from src.chat_cards import (
    APPLICATION_DONE_PROMPT,
    build_card_view,
    card_prompt,
    card_step,
    next_section,
    validate_card_answer,
)
from src.services.form_context import PARTNER_TYPES, profile_tree
from ag_ui.core import RunStartedEvent, RunFinishedEvent, RunErrorEvent, TextMessageChunkEvent, ToolCallChunkEvent
from ag_ui.encoder import EventEncoder
from ag_ui.core.types import RunAgentInput


_USER_FIELDS = UsersUpdate.model_fields
_RELATION_DESCRIPTIONS = {
    "associated_persons": "Everyone besides the applicant who bears on the application: household members, plus "
    "a spouse or partner even if they live elsewhere. To change a stored person, send its `id` with only the fields "
    "that change; a person without `id` is added. Persons you leave out stay as they are.",
    "income_entries": "One row per income line of the form, per person",
    "expense_entries": "One row per expense line of the form, per person",
    "asset_entries": "One row per asset line of the form, per person",
    "benefit_claim_entries": "Benefits still being decided, and expected one-time payments",
}
_USER_FIELD_NAMES: frozenset[str] = frozenset(_USER_FIELDS) | RELATION_KEYS


def _unwrap_annotation(annotation):
    """`Optional[X]` -> `X`. Every field on these schemas is optional, so the enum is
    always one level in."""
    args = typing.get_args(annotation)
    if isinstance(args, tuple) and args:
        return args[0]
    return annotation


def _allowed_enum_values(annotation) -> str:
    """A comma-separated list of an enum field's allowed values, or "" if not an enum."""
    annotation = _unwrap_annotation(annotation)
    if isinstance(annotation, type) and issubclass(annotation, enum.Enum):
        return ", ".join(repr(m.value) for m in annotation)
    return ""


_ENUM_ALLOWED_VALUES: dict[str, str] = {
    name: allowed
    for name, field_info in _USER_FIELDS.items()
    if (allowed := _allowed_enum_values(field_info.annotation))
}


MAX_TOOL_CALL_ROUNDS = 5
CHAT_CONTEXT_WINDOW_SIZE = int(os.getenv("CHAT_CONTEXT_WINDOW_SIZE", "20"))
MAX_CARD_ANSWER_LENGTH = 4000
TRANSCRIBE_MODEL = "gemini-3.5-transcribe-live"
TRANSCRIBE_NO_SPEECH_TIMEOUT_SECONDS = 10
# the validation engine answers from a local decision tree in milliseconds; past this the reply
# goes out without a card instead of keeping the user waiting
CARD_EVALUATION_TIMEOUT_SECONDS = 3

router = APIRouter(tags=["llm"])
logger = logging.getLogger(__name__)


def _mock_llm_kwargs() -> dict:
    """
    Hermetic e2e mode (docker-compose CI): skip the real Vertex AI call and
    stream back a canned reply, so the chat UI can be exercised without real
    Gemini credentials.
    """
    if os.getenv("MOCK_LLM_RESPONSES") == "true":
        return {"mock_response": "Hallo! Wie kann ich dir heute helfen?"}
    return {}


@router.get("/llm/health")
async def llm_health_check():
    """
    Health check endpoint for LLM-related operations
    """
    # TODO: Implement actual health check logic for LLM services
    return {"status": "LLM healthy"}


def _convert_str_to_enum(enum_cls: type[enum.Enum], value: str) -> enum.Enum:
    for member in enum_cls:
        if member.value == value:
            return member
    allowed = [m.value for m in enum_cls]
    raise ValueError(f"Invalid value '{value}'. Allowed values: {allowed}")


def _upsert_people(user_row: DbUser, items: object) -> None:
    """Updates the persons the model names by `id` in place and adds the ones without, so a
    partial write never drops what is stored about a person or their money rows."""
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ProfileWriteError("associated_persons: expected a list of objects")
    stored = {str(person.id): person for person in user_row.associated_persons}
    for item in items:
        fields = {key: value for key, value in item.items() if key not in ("id", "sort_order")}
        if item.get("id"):
            person = stored.get(str(item["id"]))
            if person is None:
                raise ProfileWriteError(f"associated_persons: no stored person with id {item['id']}")
        else:
            person = _same_person(user_row.associated_persons, fields)
        try:
            if person is None:
                new = AssociatedPersonsCreate.model_validate(fields).model_dump(exclude_unset=True)
                user_row.associated_persons.append(
                    AssociatedPersons(**new, sort_order=len(user_row.associated_persons))
                )
            else:
                for key, value in AssociatedPersonsUpdate.model_validate(fields).model_dump(exclude_unset=True).items():
                    setattr(person, key, value)
        except ValidationError as exc:
            raise ProfileWriteError(f"associated_persons: {exc}") from exc


def _same_person(people: list[AssociatedPersons], fields: dict) -> Optional[AssociatedPersons]:
    """The stored person a write without `id` is about: the one with that first name and, if the write
    names one, that association type, or the partner when it names a partner type, as there is only one.
    A name that still fits several people needs the `id`."""
    first_name = str(fields.get("first_name") or "").strip().lower()
    if first_name:
        association_type = fields.get("association_type")
        matches = [
            p
            for p in people
            if (p.first_name or "").strip().lower() == first_name
            and (association_type is None or p.association_type == association_type)
        ]
        if len(matches) > 1:
            raise ProfileWriteError(
                f"associated_persons: several people are named {first_name!r}. Send the `id` of the one you mean, "
                "from get_user_data; if the conversation does not tell which, ask the user how they are related. "
                "Ids are internal: never show them to the user."
            )
        return matches[0] if matches else None
    if fields.get("association_type") in PARTNER_TYPES:
        return next((p for p in people if p.association_type in PARTNER_TYPES), None)
    return None


def _update_user_data_sync(updates: dict, current_user: AuthUser, db: Session, user_service: UserService) -> dict:
    try:
        internal_user_id = user_service.get_internal_user_id(current_user.user_name)
    except HTTPException:
        return {"error": "User not found in the database."}

    updates_by_table: dict[str, object] = {}
    unknown_fields: list[str] = []
    for col_name, value in updates.items():
        if col_name in _USER_FIELD_NAMES:
            if isinstance(value, str) and col_name in _ENUM_ALLOWED_VALUES:
                try:
                    annotation = _unwrap_annotation(_USER_FIELDS[col_name].annotation)
                    converted = _convert_str_to_enum(annotation, value)
                    value = converted
                except ValueError as e:
                    return {"error": f"Invalid value for '{col_name}': {e}"}
            updates_by_table[col_name] = value
        else:
            unknown_fields.append(col_name)

    if unknown_fields:
        return {"error": f"Unknown fields: {', '.join(unknown_fields)}"}

    user_row = db.get(DbUser, internal_user_id)
    if user_row is None:
        return {"error": "Row not found in table 'users' for user."}

    try:
        people = updates_by_table.get("associated_persons")
        check_profile_values(
            {key: value for key, value in updates_by_table.items() if key not in RELATION_KEYS},
            [
                {key: value for key, value in person.items() if key not in ("id", "sort_order")}
                for person in (people if isinstance(people, list) else [])
                if isinstance(person, dict)
            ],
        )
    except (ProfileValuesRejected, ValidationEngineUnavailable) as exc:
        return {"error": str(exc)}

    try:
        for key, value in ordered_profile_items(updates_by_table):
            try:
                if key == "associated_persons":
                    _upsert_people(user_row, value)
                elif not apply_profile_key(user_row, key, value):
                    setattr(user_row, key, value)
            except ProfileWriteError as e:
                db.rollback()
                return {"error": str(e)}
        db.commit()
    except Exception:
        db.rollback()
        return {"error": "Database error during user data update."}

    return {
        "status": "success",
        "message": "User data updated successfully",
        # the ids a later write needs to change a person
        "associated_persons": [
            {"id": str(p.id), "first_name": p.first_name, "association_type": p.association_type}
            for p in user_row.associated_persons
        ],
    }


async def update_user_data(updates: dict, current_user: AuthUser, db: Session, user_service: UserService) -> dict:
    """
    Update the user's data in the database.
    Groups updates by table based on column names from SQLAlchemy models.
    """
    return await asyncio.to_thread(_update_user_data_sync, updates, current_user, db, user_service)


def _get_user_data_sync(current_user: AuthUser, db: Session, user_service: UserService) -> dict:
    try:
        internal_user_id = user_service.get_internal_user_id(current_user.user_name)
    except HTTPException:
        return {"error": "User not found in the database."}
    user_row = db.get(DbUser, internal_user_id)
    if user_row is None:
        return {"error": "User not found in the database."}
    return UsersPublicWithRelations.model_validate(user_row).model_dump(mode="json")


async def get_user_data(current_user: AuthUser, db: Session, user_service: UserService) -> dict:
    return await asyncio.to_thread(_get_user_data_sync, current_user, db, user_service)


def _field_lines(fields: dict[str, FieldInfo], indent: str = "  ") -> list[str]:
    """One `name: type` line per field, with enum values and descriptions spelled out.
    A field the model rejects unless it is present is marked required, so a caller told
    to not guess field names actually has enough to construct a valid value."""
    lines: list[str] = []
    for name, field_info in sorted(fields.items()):
        annotation = field_info.annotation
        type_label = annotation.__name__ if isinstance(annotation, type) else str(annotation)
        line = f"{indent}{name}: {type_label}"
        allowed = _allowed_enum_values(annotation)
        if allowed:
            line += f" — allowed values: {allowed}"
        if field_info.is_required():
            line += " — REQUIRED"
        if field_info.description:
            line += f" — {field_info.description}"
        lines.append(line)
    return lines


async def get_user_table_schema() -> str:
    """
    Returns the full schema for user-related tables.
    Enum fields include their allowed values.

    The nested lists spell out their own fields too: without them a caller cannot know
    that `association_type` or `income_type` is mandatory, and every write it attempts is
    rejected.
    """
    relations = [f"  {name}: list — {description}" for name, description in _RELATION_DESCRIPTIONS.items()]
    schema = "Table 'users':\n" + "\n".join(sorted(_field_lines(_USER_FIELDS) + relations))
    items = {
        "associated_persons": AssociatedPersonsCreate,
        "income_entries": IncomeEntriesCreate,
        "expense_entries": ExpenseEntriesCreate,
        "asset_entries": AssetEntriesCreate,
        "benefit_claim_entries": BenefitClaimEntriesCreate,
    }
    lists = [
        f"Each entry of '{name}' is an object with these fields:\n" + "\n".join(_field_lines(item.model_fields))
        for name, item in items.items()
    ]
    return "\n\n".join([schema, *lists])



async def berlin_social_services_knowledge_base(question: str) -> str:
    try:
        response = await search_knowledge_base(question)
        return response
    except Exception as e:
        logger.exception("Knowledge base search failed")
        return f"Error: The knowledge base is temporarily unavailable. Details: {str(e)}"


def _prepare_chat_messages(context_messages: list[dict], application_state: str = "") -> list[dict]:
    """The messages for one inference: the static system prompt, the conversation, and last the current state of
    the application. The state changes with every answer, so it comes after the history, which keeps the cached
    prefix intact; Gemini takes any system message into its system instruction, so it is a user turn."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT + generate_tool_usage_prompt()}]
    messages.extend(context_messages)
    if application_state:
        messages.append({"role": "user", "content": application_state})
    return messages


def _unanswered_tool_calls(context_messages: list[dict]) -> list[dict]:
    """Tool calls of the latest assistant message that have no result yet, e.g. a card the user didn't click."""
    for i in range(len(context_messages) - 1, -1, -1):
        message = context_messages[i]
        if message["role"] == "user":
            return []
        if message["role"] == "assistant" and message.get("tool_calls"):
            answered = {m.get("tool_call_id") for m in context_messages[i + 1 :] if m["role"] == "tool"}
            return [tc for tc in message["tool_calls"] if tc["id"] not in answered]
    return []


def _tool_args(tool_call: dict) -> dict:
    try:
        args = json.loads(tool_call["function"]["arguments"] or "{}")
    except json.JSONDecodeError:
        return {}
    return args if isinstance(args, dict) else {}


def _load_user_row(db: Session, user_service: UserService, current_user: AuthUser) -> Optional[DbUser]:
    try:
        return db.get(DbUser, user_service.get_internal_user_id(current_user.user_name))
    except HTTPException:
        return None


STATE_HEADER = "[Application state of `{form_type}` from the system, not written by the user; never quote it]\n"


DEFAULT_FORM_TYPE = "antrag_grundsicherung_im_alter"


def _form_types(user_row: DbUser) -> list[str]:
    """The forms of the user's open applications, the one worked on last first; without one, the default form,
    so a new user is guided too."""
    open_applications = [a for a in user_row.user_applications if a.status == StatusType.IN_PROGRESS]
    open_applications.sort(key=lambda a: a.updated_at or datetime.datetime.min, reverse=True)
    return list(dict.fromkeys(a.form_type for a in open_applications)) or [DEFAULT_FORM_TYPE]


async def _next_card(form_content: Optional[dict], form_types: list[str]) -> tuple[Optional[dict], str]:
    """The next open section of the first form the validation engine has a model of, and the application state
    the model is told. The form decides what comes next; the model words the questions and picks which quick
    answers to ask together."""
    if form_content is None:
        return None, ""
    for form_type in form_types:
        missing = await asyncio.to_thread(missing_fields, form_type, form_content, CARD_EVALUATION_TIMEOUT_SECONDS)
        if missing is not None:
            break
    else:
        return None, ""
    header = STATE_HEADER.format(form_type=form_type)
    if missing["is_complete"]:
        return None, header + APPLICATION_DONE_PROMPT
    section = next_section(missing["missing_fields"])
    prompt = (
        header + "This application is not complete yet. Never tell the user it is complete or that everything is "
        "recorded.\n"
        "Still open in this part, the user's own unless marked `partner.` for their spouse or partner: "
        + ", ".join(section["open"])
        + ". Ask in everyday words, a few questions that belong together at a time. Never mention forms, fields, "
        "sections, attachments or cards; the user should feel they are talking, not filling in a form.\n"
    )
    return section, prompt + card_prompt(section)


@observe(name="show_card", as_type="tool", capture_input=False)
def _card_view(
    tool_call: dict, section: Optional[dict], already_shown: bool, person_ids: frozenset[str] = frozenset()
) -> tuple[Optional[dict], Optional[str]]:
    """The card the model asks for, if its fields are open quick answers. The form lists them for the user and
    the partner; another stored person, whom the form does not ask about, may get any quick answer."""
    get_client().update_current_span(input=_tool_args(tool_call))
    if already_shown:
        return None, "Only one card can be shown per answer."
    args = _tool_args(tool_call)
    fields, person = args.get("fields"), args.get("person") or "applicant"
    if person not in ("applicant", "partner") and person not in person_ids:
        return None, f"Unknown person: {person}. Leave `person` out for the user, or use `partner` or a stored id."
    step = card_step(fields)
    open_for = (section or {}).get("card", {}).get(person)
    if section is None or step is None or (open_for is not None and not set(fields) <= set(open_for)):
        return (
            None,
            f"These can't be asked as a quick answer now: {fields}. Use the open quick answers the system prompt lists.",
        )
    view, errors = build_card_view(",".join(fields), step, args)
    if errors:
        return None, "Fix the card texts and call show_card again: " + "; ".join(errors)
    return view, None


@observe(as_type="tool", capture_input=False)
async def _run_server_tool(tool_name_to_function_dict: dict, tool_call: dict):
    function_name = tool_call["function"]["name"]
    get_client().update_current_span(name=function_name, input=tool_call["function"]["arguments"])
    fn =tool_name_to_function_dict.get(function_name)
    if fn is None:
        return {"error": f"Unknown function: {function_name}"}
    try:
        function_args = json.loads(tool_call["function"]["arguments"]) if tool_call["function"]["arguments"] else {}
        return await fn(**function_args)
    except Exception as fn_err:
        logger.exception(f"Error executing tool {function_name}")
        return {"error": f"Error executing tool {function_name}: {fn_err}"}


PARTNER_BY_MARITAL_STATUS = {
    MaritalStatusType.MARRIED: AssociationType.SPOUSE,
    MaritalStatusType.REGISTERED_CIVIL_PARTNERSHIP: AssociationType.REGISTERED_PARTNER,
    MaritalStatusType.COHABITING: AssociationType.COHABITING_PARTNER,
}


def _card_person(user_row: DbUser, person: str) -> AssociatedPersons:
    """The person a card is about: a stored person by id, or the partner, added from the marital status
    while nobody has entered them yet."""
    people = sorted(user_row.associated_persons, key=lambda p: p.sort_order or 0)
    if person != "partner":
        stored = next((p for p in people if str(p.id) == person), None)
        if stored is None:
            raise ProfileWriteError(f"no stored person with id {person}")
        return stored
    partner = next((p for p in people if p.association_type in PARTNER_TYPES), None)
    if partner is None:
        association_type = PARTNER_BY_MARITAL_STATUS.get(user_row.marital_status)
        if association_type is None:
            raise ProfileWriteError("the user has no spouse or partner; their marital status comes first")
        partner = AssociatedPersons(association_type=association_type, sort_order=len(people))
        user_row.associated_persons.append(partner)
    return partner


def _save_card_answer(db: Session, user_row: Optional[DbUser], card_call: dict, content: str) -> str:
    """Validates and saves the values a card submitted, onto the user or the person it is about;
    returns the tool result for the model."""
    fields = _tool_args(card_call).get("fields")
    person = _tool_args(card_call).get("person")
    step = card_step(fields)
    try:
        values = json.loads(content).get("values")
    except (json.JSONDecodeError, AttributeError):
        values = None
    if not step or user_row is None:
        raise HTTPException(status_code=422, detail="This card can't be saved")
    about_someone_else = person not in (None, "applicant")
    payload, errors = (
        validate_card_answer(step, values, AssociatedPersonsUpdate)
        if about_someone_else
        else validate_card_answer(step, values)
    )
    if errors:
        raise HTTPException(status_code=422, detail="; ".join(errors))
    try:
        if about_someone_else:
            fields = payload.model_dump(exclude_unset=True)
            check_profile_values({}, [fields])
            row = _card_person(user_row, person)
            for key, value in fields.items():
                setattr(row, key, value)
        else:
            check_profile_values(
                payload.model_dump(exclude_unset=True, exclude=RELATION_KEYS),
                [p.model_dump(exclude_unset=True) for p in payload.associated_persons or []],
            )
            write_profile_payload(db, user_row, payload)
    except ProfileWriteError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValidationEngineUnavailable as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return json.dumps({"card_id": ",".join(fields), "saved": values}, default=str)


def _card_text(view: dict) -> str:
    """A shown card as the user reads it, for the trace output."""
    lines = [view["question"]]
    for card_input in view["inputs"]:
        options = " / ".join(o["label"] or str(o["value"]) for o in card_input.get("options", []))
        lines.append(f"- {card_input['label'] or card_input['field']}" + (f": {options}" if options else ""))
    return "\n".join(lines)


@router.post("/chat/stream")
@observe(name="generate-chat-response", as_type="agent", capture_input=False, capture_output=False)
async def handle_chat_stream(
    input_data: RunAgentInput = Body(...),
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(require_authenticated_user),
    conv_service: ConversationService = Depends(get_conversation_service),
    user_service: UserService = Depends(get_user_service),
):
    last = input_data.messages[-1] if input_data.messages else None
    # a click on a card arrives as the result of its show_card call instead of a user message
    is_card_answer = bool(last and last.role == "tool")
    if not (last and last.role in ("user", "tool") and isinstance(last.content, str) and last.content.strip()):
        raise HTTPException(status_code=422, detail="content must not be empty")
    if is_card_answer and len(last.content) > MAX_CARD_ANSWER_LENGTH:
        raise HTTPException(status_code=422, detail="card answer is too long")
    content = last.content
    get_client().update_current_span(input=content)

    conversation = conv_service.get_or_create_in_progress_conversation()
    conversation_id = conversation.id

    user_row = _load_user_row(db, user_service, current_user)
    previous_context = conv_service.get_conversation_context(conversation_id, limit=CHAT_CONTEXT_WINDOW_SIZE)
    open_calls = _unanswered_tool_calls(previous_context)
    answered_card = None
    if is_card_answer:
        answered_card = next(
            (c for c in open_calls if c["id"] == last.tool_call_id and c["function"]["name"] == SHOW_CARD_TOOL_NAME),
            None,
        )
        if answered_card is None:
            raise HTTPException(status_code=409, detail="This card has already been answered")
        content = _save_card_answer(db, user_row, answered_card, content)

    # The user typed instead of answering a card; Gemini rejects a tool call without a result
    for open_call in open_calls:
        if open_call is answered_card:
            continue
        conv_service.add_message(
            conversation_id=conversation_id,
            role=ChatMessageRoleType.TOOL,
            content=json.dumps({"answered_in_text": True}),
            metadata={"tool_call_id": open_call["id"], "name": open_call["function"]["name"]},
        )

    if answered_card is not None:
        conv_service.add_message(
            conversation_id=conversation_id,
            role=ChatMessageRoleType.TOOL,
            content=content,
            metadata={"tool_call_id": answered_card["id"], "name": SHOW_CARD_TOOL_NAME},
        )
    else:
        conv_service.add_message(
            conversation_id=conversation_id,
            role=ChatMessageRoleType.USER,
            content=content,
        )
    db.commit()

    context_messages = conv_service.get_conversation_context(conversation_id, limit=CHAT_CONTEXT_WINDOW_SIZE)

    # profile_tree lazy-loads related rows on `db`, which the worker thread in _next_card must
    # not touch, so only the finished dict is handed over
    form_content = profile_tree(user_row) if user_row is not None else None
    form_types = _form_types(user_row) if user_row is not None else []

    tool_name_to_function_dict = {
        "get_user_table_schema": get_user_table_schema,
        "update_user_data": partial(update_user_data, current_user=current_user, db=db, user_service=user_service),
        "get_user_data": partial(get_user_data, current_user=current_user, db=db, user_service=user_service),
        "berlin_social_services_knowledge_base": berlin_social_services_knowledge_base,
    }

    session_id = str(conversation_id)
    user_id = str(user_row.id) if user_row is not None else None

    async def event_generator():
        with propagate_attributes(session_id=session_id, user_id=user_id):
            encoder = EventEncoder()

            thread_id = str(conversation_id)
            run_id = str(input_data.run_id)

            yield encoder.encode(RunStartedEvent(thread_id=thread_id, run_id=run_id))

            open_section, application_state = await _next_card(form_content, form_types)
            messages = _prepare_chat_messages(context_messages, application_state)
            state_message = messages[-1] if application_state else None
            reply = ""

            for round_num in range(1, MAX_TOOL_CALL_ROUNDS + 1):
                message_id = str(uuid.uuid4())
                accumulated_content = ""
                tool_calls_by_index: dict[int, dict] = {}

                try:
                    stream_response = await acompletion(
                        model="vertex_ai/" + os.getenv("GEMINI_MODEL_NAME"),
                        reasoning_effort="low",
                        messages=messages,
                        tools=AVAILABLE_TOOLS,
                        # last round forces a text answer
                        tool_choice="auto" if round_num < MAX_TOOL_CALL_ROUNDS else "none",
                        vertex_location="global",
                        vertex_project=os.getenv("GCLOUD_PROJECT"),
                        stream=True,
                        # litellm traces the call on its own span, which propagate_attributes does not reach
                        metadata={
                            "generation_name": "call-chat-model",
                            "session_id": session_id,
                            "trace_user_id": user_id,
                        },
                        **_mock_llm_kwargs(),
                    )
                    async for chunk in stream_response:
                        if hasattr(chunk.choices[0].delta, "content") and chunk.choices[0].delta.content:
                            content = chunk.choices[0].delta.content
                            accumulated_content += content
                            reply += content
                            yield encoder.encode(
                                TextMessageChunkEvent(
                                    message_id=message_id,
                                    delta=content,
                                )
                            )

                        if hasattr(chunk.choices[0].delta, "tool_calls") and chunk.choices[0].delta.tool_calls:
                            tool_calls = chunk.choices[0].delta.tool_calls
                            for tool_call in tool_calls:
                                idx = tool_call.index
                                if idx not in tool_calls_by_index:
                                    tool_calls_by_index[idx] = {
                                        "id": tool_call.id or "",
                                        "function": {"name": tool_call.function.name or "", "arguments": ""},
                                    }
                                if tool_call.function and tool_call.function.arguments:
                                    tool_calls_by_index[idx]["function"]["arguments"] += tool_call.function.arguments
                except Exception as e:
                    logger.exception(e)
                    yield encoder.encode(RunErrorEvent(message="Streaming Error"))
                    return

                if tool_calls_by_index:
                    tool_calls_list = [tool_calls_by_index[i] for i in sorted(tool_calls_by_index)]
                    assistant_dict: dict = {"role": "assistant", "content": accumulated_content or None}
                    assistant_dict["tool_calls"] = tool_calls_list

                    conv_service.add_message(
                        conversation_id=conversation_id,
                        role=ChatMessageRoleType.ASSISTANT,
                        content=accumulated_content or None,
                        metadata={"tool_calls": tool_calls_list},
                    )
                    db.commit()
                    messages.append(assistant_dict)

                    card_call = None
                    card_view = None
                    state_changed = False
                    for tool_call in tool_calls_list:
                        function_name = tool_call["function"]["name"]
                        if function_name == SHOW_CARD_TOOL_NAME:
                            person_ids = (
                                frozenset(str(p.id) for p in user_row.associated_persons) if user_row else frozenset()
                            )
                            view, card_error = _card_view(
                                tool_call, open_section, already_shown=card_call is not None, person_ids=person_ids
                            )
                            if view is not None:
                                # answered by the user's click, so it gets no result here
                                card_call, card_view = tool_call, view
                                continue
                            result = {"error": card_error}
                        else:
                            result = await _run_server_tool(tool_name_to_function_dict, tool_call)
                            # later calls of this list, and the next round, see what the write left open
                            if (
                                function_name == "update_user_data"
                                and user_row is not None
                                and result.get("status") == "success"
                            ):
                                open_section, application_state = await _next_card(
                                    profile_tree(user_row), _form_types(user_row)
                                )
                                state_changed = True

                        tool_content = json.dumps(result, default=str)
                        conv_service.add_message(
                            conversation_id=conversation_id,
                            role=ChatMessageRoleType.TOOL,
                            content=tool_content,
                            metadata={"tool_call_id": tool_call["id"], "name": function_name},
                        )
                        db.commit()
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tool_call["id"],
                                "name": function_name,
                                "content": tool_content,
                            },
                        )

                    if state_changed:
                        # after the tool results, which Gemini wants right behind their calls
                        messages[:] = [m for m in messages if m is not state_message]
                        state_message = {"role": "user", "content": application_state} if application_state else None
                        if state_message is not None:
                            messages.append(state_message)

                    if card_call is not None:
                        reply += ("\n\n" if reply else "") + _card_text(card_view)
                        yield encoder.encode(
                            ToolCallChunkEvent(
                                tool_call_id=card_call["id"],
                                tool_call_name=SHOW_CARD_TOOL_NAME,
                                parent_message_id=message_id,
                                delta=json.dumps(card_view, default=str),
                            )
                        )
                        break
                    continue

                if accumulated_content:
                    conv_service.add_message(
                        conversation_id=conversation_id,
                        role=ChatMessageRoleType.ASSISTANT,
                        content=accumulated_content,
                        metadata={},
                    )
                    db.commit()
                break

            get_client().update_current_span(output=reply)
            yield encoder.encode(RunFinishedEvent(thread_id=thread_id, run_id=run_id))

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.websocket("/ws/transcribe")
async def transcribe_live(websocket: WebSocket, token: str | None = None):
    """Relays 24 kHz PCM16 from the browser to Gemini Live and streams the transcript back,
    ending once the speaker goes quiet. Uses google-genai because litellm's realtime proxy
    drops the interim transcripts that make the text appear word by word."""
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

        tasks = [asyncio.create_task(upstream()), asyncio.create_task(downstream())]
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        for task in done:
            task.result()
    await websocket.close()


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
