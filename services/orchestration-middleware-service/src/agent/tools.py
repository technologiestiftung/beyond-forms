import dataclasses
import functools
import logging
import os
import uuid
from typing import Annotated, Any, Callable, Optional

from pydantic import BaseModel, Field, ValidationError
from pydantic_ai import ApprovalRequired, DeferredToolResults, FunctionToolset, RunContext, ToolDenied
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
import vertexai
from vertexai import rag

from src.agent.application_state import refresh_state
from src.agent.deps import KlaroDeps
from src.chat_cards import MAX_TEXT_LENGTH, build_card_view, card_step, validate_card_answer
from src.models import (
    AssetEntriesCreate,
    AssociatedPersons,
    AssociatedPersonsCreate,
    AssociatedPersonsUpdate,
    AssociationType,
    BenefitClaimEntriesCreate,
    ExpenseEntriesCreate,
    IncomeEntriesCreate,
    MaritalStatusType,
    Users as DbUser,
    UsersPublicWithRelations,
    UsersUpdate,
)
from src.services.form_context import PARTNER_TYPES
from src.services.user_service import (
    RELATION_KEYS,
    ProfileWriteError,
    ValidationEngineUnavailable,
    apply_profile_key,
    check_profile_values,
    ordered_profile_items,
    write_profile_payload,
)

logger = logging.getLogger(__name__)


beyond_forms_toolset = FunctionToolset[KlaroDeps](sequential=True)

Text = Annotated[str, Field(max_length=MAX_TEXT_LENGTH)]


class CardRequest(BaseModel):
    fields: list[str] = Field(
        description="The open quick answers this card asks, from the application state's list; the ones that "
        "belong together"
    )
    person: Optional[str] = Field(
        default=None,
        min_length=1,
        description="Who the answer is about: leave it out for the user, `partner` for their spouse or partner, or "
        "the id of another person in the household from get_user_data. Ids are internal: never show them to the user",
    )
    question: Text = Field(description="The question, in the language of the conversation")
    hint: Optional[Text] = Field(default=None, description="Optional short explanation below the question")
    labels: dict[str, Text] = Field(description="A short label for each input key")
    option_labels: dict[str, dict[str, Text]] = Field(
        default_factory=dict, description="For each choice input key, an object with a label per option value"
    )


@beyond_forms_toolset.tool
def get_user_data(ctx: RunContext[KlaroDeps]) -> dict:
    """Returns all data currently stored about the user, including their address and the people and money rows
    of their application.
    **CALL THIS FIRST** when the user asks location-based questions like 'where is my nearest social welfare
    office?' to check if address information is available."""
    if ctx.deps.user_row is None:
        return {"error": "User not found in the database."}
    return UsersPublicWithRelations.model_validate(ctx.deps.user_row).model_dump(mode="json")


@beyond_forms_toolset.tool
def update_user_data(ctx: RunContext[KlaroDeps], updates: UsersUpdate) -> dict:
    """Updates the user's own data. Send only the fields that change. People go through save_person; income,
    expenses, assets and pending benefits through update_money_rows."""
    user_row = ctx.deps.user_row
    if user_row is None:
        return {"error": "User not found in the database."}
    if error := _unknown_fields(_call_args(ctx), UsersUpdate):
        return error

    def write() -> None:
        check_profile_values(updates.model_dump(exclude_unset=True))
        write_profile_payload(ctx.deps.db, user_row, updates)

    return _write(ctx, write) or {"status": "success"}


@beyond_forms_toolset.tool
def save_person(
    ctx: RunContext[KlaroDeps], person: AssociatedPersonsUpdate, person_id: Optional[uuid.UUID] = None
) -> dict:
    """Adds or changes someone besides the user who bears on the application: a household member, or a spouse or
    partner even if they live elsewhere. Send only the fields that change.

    Args:
        person: The person's fields. A new person needs `association_type`.
        person_id: A stored person's id from get_user_data, to change that person; leave it out to add someone.
            Ids are internal: never show them to the user.
    """
    user_row = ctx.deps.user_row
    if user_row is None:
        return {"error": "User not found in the database."}
    if error := _unknown_fields(_call_args(ctx).get("person") or {}, AssociatedPersonsUpdate):
        return error
    fields = person.model_dump(exclude_unset=True)
    fields.pop("sort_order", None)
    saved: list[AssociatedPersons] = []

    def write() -> None:
        check_profile_values({}, [fields])
        if person_id is not None:
            row = next((p for p in user_row.associated_persons if str(p.id) == str(person_id)), None)
            if row is None:
                raise ProfileWriteError(f"no stored person with id {person_id}")
        else:
            row = _same_person(user_row.associated_persons, fields)
        if row is None:
            try:
                new = AssociatedPersonsCreate.model_validate(fields).model_dump(exclude_unset=True)
            except ValidationError as exc:
                raise ProfileWriteError(str(exc)) from exc
            row = AssociatedPersons(**new, sort_order=len(user_row.associated_persons))
            user_row.associated_persons.append(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        saved.append(row)

    if error := _write(ctx, write):
        return error
    # money rows name the person by sort_order; a later save_person needs the id
    return {"status": "success", "person_id": str(saved[0].id), "sort_order": saved[0].sort_order}


@beyond_forms_toolset.tool
def update_money_rows(
    ctx: RunContext[KlaroDeps],
    income_entries: Optional[list[IncomeEntriesCreate]] = None,
    expense_entries: Optional[list[ExpenseEntriesCreate]] = None,
    asset_entries: Optional[list[AssetEntriesCreate]] = None,
    benefit_claim_entries: Optional[list[BenefitClaimEntriesCreate]] = None,
) -> dict:
    """Saves the money rows of the application. A row belongs to the user, or with `person_sort_order` to the
    person with that sort_order from save_person or get_user_data.

    Args:
        income_entries: One row per income line of the form, per person. A row changes the stored row of that
            person and income type; rows you leave out stay as they are.
        expense_entries: One row per expense line of the form, per person, kept like income_entries.
        asset_entries: One row per asset line of the form, per person, kept like income_entries.
        benefit_claim_entries: Benefits still being decided, and expected one-time payments. This list replaces
            the stored one: send all of them.
    """
    user_row = ctx.deps.user_row
    if user_row is None:
        return {"error": "User not found in the database."}
    rows = {
        "income_entries": income_entries,
        "expense_entries": expense_entries,
        "asset_entries": asset_entries,
        "benefit_claim_entries": benefit_claim_entries,
    }

    def write() -> None:
        for key, value in ordered_profile_items({k: v for k, v in rows.items() if v is not None}):
            apply_profile_key(user_row, key, value)

    return _write(ctx, write) or {"status": "success"}


RAG_TOP_K = 5


@functools.cache
def _rag_corpus() -> str:
    project, location = os.environ["GCLOUD_PROJECT"], os.environ["GCP_RAG_ENGINE_REGION"]
    # the RAG client takes its regional endpoint from the global config
    vertexai.init(project=project, location=location)
    return f"projects/{project}/locations/{location}/ragCorpora/{os.environ['RAG_ENGINE_CORPUS']}"


@beyond_forms_toolset.tool_plain
async def berlin_social_services_knowledge_base(question: str) -> str:
    """Search official Berlin social services documentation, including Grundsicherung (basic income support)
    regulations, eligibility criteria, application processes, and locations of social offices (Sozialämter) in all
    Berlin districts (Bezirke). Use this for ANY question about social benefits, welfare offices, or district-specific
    social services in Berlin; never guess rules or addresses."""
    try:
        response = await rag.async_retrieve_contexts(
            text=question,
            rag_resources=[rag.RagResource(rag_corpus=_rag_corpus())],
            rag_retrieval_config=rag.RagRetrievalConfig(top_k=RAG_TOP_K),
        )
    except Exception:
        logger.exception("Knowledge base search failed")
        return "Error: The knowledge base is temporarily unavailable."
    chunks = [context.text for context in response.contexts.contexts if context.text]
    return "\n\n---\n\n".join(chunks) or "No relevant information found."


@beyond_forms_toolset.tool
async def show_card(ctx: RunContext[KlaroDeps], card: CardRequest, values: Optional[dict[str, Any]] = None) -> dict:
    """Shows a quick answer inside the chat, options to tap or a list to pick from, so the user need not type. Use
    it while helping with an application, when you ask questions with a fixed set of answers, with one short, natural
    sentence before it. Only the open quick answers the application state lists can go on a card; put questions that
    belong together on one card. Ask like a person would in conversation; not while the user is explaining something
    or asking you something: answer them first.

    Args:
        card: What to ask.
        values: Never set this: the app fills in the user's answer.
    """
    if ctx.tool_call_approved:
        return _save_card_answer(ctx, card, values)
    if ctx.deps.card_shown:
        return {"error": "Only one card can be shown per answer."}
    await refresh_state(ctx.deps)
    view, error = _card_view(ctx.deps, card)
    if error:
        return {"error": error}
    ctx.deps.card_shown = True
    # the user's click resumes this call with `values`; typing instead denies it
    raise ApprovalRequired(metadata={"card": view, "args": {"card": card.model_dump(exclude_none=True)}})


ANSWERED_IN_CHAT = (
    "The card was closed: the user wrote in the chat instead. If their message answers the card, save the answer "
    "with update_user_data, or save_person for another person, before you reply."
)


def open_cards(history: list[ModelMessage]) -> list[ToolCallPart]:
    """The calls of the last response that have no result yet: the cards still waiting for the user."""
    responses = [i for i, message in enumerate(history) if isinstance(message, ModelResponse)]
    if not responses:
        return []
    answered = {
        part.tool_call_id
        for message in history[responses[-1] + 1 :]
        if isinstance(message, ModelRequest)
        for part in message.parts
        if isinstance(part, ToolReturnPart)
    }
    return [call for call in history[responses[-1]].tool_calls if call.tool_call_id not in answered]


def deny_open_cards(history: list[ModelMessage]) -> Optional[DeferredToolResults]:
    """Closes the cards the user answered by typing instead; the run can't take a new message while they are open."""
    calls = open_cards(history)
    if not calls:
        return None
    return DeferredToolResults(approvals={call.tool_call_id: ToolDenied(ANSWERED_IN_CHAT) for call in calls})


def closed_cards(history: list[ModelMessage]) -> list[ToolReturnPart]:
    """The results of the cards still open, for a turn that answers them some other way."""
    return [
        ToolReturnPart(call.tool_name, ANSWERED_IN_CHAT, tool_call_id=call.tool_call_id, outcome="denied")
        for call in open_cards(history)
    ]


def failed_turn(history: list[ModelMessage], prompt: str) -> ModelRequest:
    """The user's message of a run that failed, with the cards it closed, so the next run follows on from it."""
    return ModelRequest(parts=[*closed_cards(history), UserPromptPart(content=prompt)])


def added_messages(
    history: list[ModelMessage], messages: list[ModelMessage], stored_call_ids: frozenset[str] | set[str] = frozenset()
) -> list[ModelMessage]:
    """What a run added to `history`, with each message cut to its new parts, leaving out the results of
    `stored_call_ids`. The run merges adjacent requests, like the card's results that the paused and the resumed run
    stored, so a slice at `len(history)` misses messages."""
    stored = {id(part) for message in history for part in message.parts}

    def new(part) -> bool:
        return id(part) not in stored and not (
            isinstance(part, ToolReturnPart) and part.tool_call_id in stored_call_ids
        )

    return [
        dataclasses.replace(message, parts=parts)
        for message in messages
        if (parts := [part for part in message.parts if new(part)])
    ]


def _write(ctx: RunContext[KlaroDeps], write: Callable[[], None]) -> Optional[dict]:
    """Runs a profile write and commits it; the error for the model if it failed, else None."""
    db = ctx.deps.db
    try:
        write()
        db.commit()
    except ProfileWriteError as exc:
        db.rollback()
        return {"error": str(exc)}
    except ValidationEngineUnavailable:
        db.rollback()
        return {"error": "The data could not be checked right now, so nothing was saved."}
    except Exception:
        logger.exception("Profile write from the chat failed")
        db.rollback()
        return {"error": "Database error, nothing was saved."}
    ctx.deps.state_dirty = True
    return None


def _same_person(people: list[AssociatedPersons], fields: dict) -> Optional[AssociatedPersons]:
    """The stored person a write without id is about: the one with that first name and, if the write
    names one, that association type, or the partner when it names a partner type, as there is only one.
    A name that still fits several people needs the id."""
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
                f"several people are named {first_name!r}. Send the `person_id` of the one you mean, "
                "from get_user_data; if the conversation does not tell which, ask the user how they are related. "
                "Ids are internal: never show them to the user."
            )
        return matches[0] if matches else None
    if fields.get("association_type") in PARTNER_TYPES:
        return next((p for p in people if p.association_type in PARTNER_TYPES), None)
    return None


def _card_view(deps: KlaroDeps, card: CardRequest) -> tuple[Optional[dict], Optional[str]]:
    """The card the model asks for, if its fields are open quick answers. The form lists them for the user and
    the partner; another stored person, whom the form does not ask about, may get any quick answer."""
    person = card.person or "applicant"
    person_ids = {str(p.id) for p in deps.user_row.associated_persons} if deps.user_row else set()
    if person not in ("applicant", "partner") and person not in person_ids:
        return None, f"Unknown person: {person}. Leave `person` out for the user, or use `partner` or a stored id."
    section = deps.open_section
    step = card_step(card.fields)
    open_for = (section or {}).get("card", {}).get(person)
    if section is None or step is None or (open_for is not None and not set(card.fields) <= set(open_for)):
        return None, (
            f"These can't be asked as a quick answer now: {card.fields}. "
            "Use the open quick answers the system prompt lists."
        )
    view, errors = build_card_view(",".join(card.fields), step, card.model_dump())
    if errors:
        return None, "Fix the card texts and call show_card again: " + "; ".join(errors)
    return view, None


def _save_card_answer(ctx: RunContext[KlaroDeps], card: CardRequest, values: Optional[dict[str, Any]]) -> dict:
    """Validates and saves the values the user clicked, onto the user or the person the card is about."""
    user_row = ctx.deps.user_row
    shown = _shown_card(ctx)
    # the client resumes with the card's arguments plus `values`; it may not change what was asked
    if shown is None or shown.get("fields") != card.fields or shown.get("person") != card.person:
        return {"error": "The answer does not match the card that was shown."}
    step = card_step(card.fields)
    if step is None or user_row is None:
        return {"error": "This card can't be saved."}
    about_someone_else = card.person not in (None, "applicant")
    payload, errors = (
        validate_card_answer(step, values, AssociatedPersonsUpdate)
        if about_someone_else
        else validate_card_answer(step, values)
    )
    if errors:
        return {"error": "The answer was not saved: " + "; ".join(errors)}
    result = {"card_id": ",".join(card.fields), "saved": values}

    def write() -> None:
        if about_someone_else:
            fields = payload.model_dump(exclude_unset=True)
            check_profile_values({}, [fields])
            row = _card_person(user_row, card.person)
            for key, value in fields.items():
                setattr(row, key, value)
        else:
            check_profile_values(
                payload.model_dump(exclude_unset=True, exclude=RELATION_KEYS),
                [p.model_dump(exclude_unset=True) for p in payload.associated_persons or []],
            )
            write_profile_payload(ctx.deps.db, user_row, payload)
        # the card's result commits with the answer, so a reply that fails after it can't leave the card open
        if ctx.deps.add_messages is not None:
            ctx.deps.add_messages(
                [ModelRequest(parts=[ToolReturnPart("show_card", result, tool_call_id=ctx.tool_call_id)])]
            )

    if error := _write(ctx, write):
        return {"error": "The answer was not saved: " + error["error"]}
    ctx.deps.stored_call_ids.add(ctx.tool_call_id)
    return result


def _shown_card(ctx: RunContext[KlaroDeps]) -> Optional[dict]:
    """The card arguments of the call being answered, as the model made it."""
    return _call_args(ctx).get("card")


def _call_args(ctx: RunContext[KlaroDeps]) -> dict:
    """The arguments of the running call as the model sent them, before validation dropped any keys."""
    for message in reversed(ctx.messages):
        for part in getattr(message, "parts", []):
            if isinstance(part, ToolCallPart) and part.tool_call_id == ctx.tool_call_id:
                return part.args_as_dict()
    return {}


def _unknown_fields(args: dict, model: type[BaseModel]) -> Optional[dict]:
    """Validation drops keys the model doesn't know, so a misspelt field would report success without a write."""
    unknown = sorted(set(args) - set(model.model_fields))
    return {"error": f"Unknown fields: {', '.join(unknown)}"} if unknown else None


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
