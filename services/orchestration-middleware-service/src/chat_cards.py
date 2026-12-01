"""
Chat cards: quick answers inside the chat for the open questions with a fixed set of answers
(`next_section`). The model picks which of them to ask together; each input's type follows its column, so the
model only writes the texts: the question, a hint and the labels.
"""

import datetime
import decimal
from dataclasses import dataclass
from typing import Any, Optional

import sqlalchemy as sa
from pydantic import BaseModel, ValidationError

from src.models import AssociatedPersons, Users, UsersUpdateWithRelations

MAX_TEXT_LENGTH = 255
# ISO codes, picked from the countries list the frontend fills in
COUNTRY_COLUMNS = frozenset({"nationality", "second_nationality"})


@dataclass(frozen=True)
class CardInput:
    # the `users` column, or a snake_case name for an income row
    key: str
    # "choice", "select", "amount", "number", "date" or "text"
    kind: str
    options: tuple[Any, ...] = ()
    options_source: Optional[str] = None
    optional: bool = False
    income_type: Optional[str] = None
    max_length: int = MAX_TEXT_LENGTH


def _income_key(income_type: str) -> str:
    return income_type.lower().replace("-", "_").replace(" ", "_")


def _options(entry: dict, column_type: sa.types.TypeEngine) -> tuple[Any, ...]:
    """The rules' own options win over the ones the column allows."""
    if "options" in entry:
        return tuple(entry["options"])
    if isinstance(column_type, sa.Enum):
        return tuple(column_type.enums)
    if isinstance(column_type, sa.Boolean):
        return (True, False)
    return ()


_KIND_BY_COLUMN_TYPE = ((sa.Date, "date"), (sa.Numeric, "amount"), (sa.Integer, "number"))


def _free_input_kind(column_type: sa.types.TypeEngine) -> str:
    return next((kind for type_, kind in _KIND_BY_COLUMN_TYPE if isinstance(column_type, type_)), "text")


def _column(name: str) -> sa.Column:
    """A card input's column; the columns only a person has come from `associated_persons`."""
    return (
        Users.__table__.columns.get(name)
        if name in Users.__table__.columns
        else AssociatedPersons.__table__.columns[name]
    )


def _card_input(entry: dict) -> CardInput:
    if "income_type" in entry:
        # an income line left empty is stored as 0
        income_type = entry["income_type"]
        return CardInput(_income_key(income_type), "amount", optional=True, income_type=income_type)
    name = entry["column"]
    optional = entry.get("optional", False)
    column_type = _column(name).type
    if entry.get("options_source") or name in COUNTRY_COLUMNS:
        return CardInput(name, "select", options_source=entry.get("options_source", "countries"), optional=optional)
    options = _options(entry, column_type)
    kind = entry.get("input", "choice") if options else _free_input_kind(column_type)
    max_length = getattr(column_type, "length", None) or MAX_TEXT_LENGTH
    return CardInput(name, kind, options, optional=optional, max_length=max_length)


def card_inputs(step: dict) -> list[CardInput]:
    return [_card_input(entry) for entry in step.get("columns", [])]


# a fixed set of answers is quicker to tap than to say; dates, amounts and names are answered in words
QUICK_ANSWER_KINDS = {"choice", "select"}


def _quick_answer(path: list[str]) -> bool:
    table = AssociatedPersons.__table__ if "partner" in path else Users.__table__
    return path[-1] in table.columns and card_inputs({"columns": [{"column": path[-1]}]})[0].kind in QUICK_ANSWER_KINDS


def next_section(missing_fields: list[str]) -> Optional[dict[str, Any]]:
    """The next PDF section's open fields, `partner.` for the partner's, and per person the ones a card can
    ask. The engine lists missing fields in form order, so the first one's section is next."""
    paths = [field.split(" -> ") for field in missing_fields]
    if not paths:
        return None
    name = paths[0][0]
    open_paths = [path for path in paths if path[0] == name]
    card: dict[str, list[str]] = {"applicant": [], "partner": []}
    for path in open_paths:
        person = "partner" if "partner" in path else "applicant"
        if _quick_answer(path) and path[-1] not in card[person]:
            card[person].append(path[-1])
    return {
        "name": name,
        "open": [".".join(part for part in path[1:] if part != "applicant") for path in open_paths],
        "card": card,
    }


def card_step(fields: Any) -> Optional[dict[str, Any]]:
    """The card for these fields, in the shape the cards render; None unless each is a profile column with
    a fixed set of answers."""
    known = {*Users.__table__.columns.keys(), *AssociatedPersons.__table__.columns.keys()}
    if not isinstance(fields, list) or not fields or not all(isinstance(f, str) and f in known for f in fields):
        return None
    step = {"columns": [{"column": field} for field in dict.fromkeys(fields)]}
    return step if all(i.kind in QUICK_ANSWER_KINDS for i in card_inputs(step)) else None


def option_key(value: Any) -> str:
    """Options are keyed by their JSON text, so booleans read "true"/"false"."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


APPLICATION_DONE_PROMPT = (
    "Everything the user's Grundsicherungsantrag needs is answered, so there is nothing left to ask. If they ask to "
    "continue, tell them their answers are complete and that they can review them under Antrag."
)


def card_prompt(section: dict) -> str:
    """Tells the model which open questions a card can ask, for whom, and which texts `show_card` needs."""
    whose = [
        f"{'the user' if person == 'applicant' else 'their partner'}: {', '.join(fields)}"
        for person, fields in section["card"].items()
        if fields
    ]
    if not whose:
        return ""
    columns = list(dict.fromkeys(field for fields in section["card"].values() for field in fields))
    lines = []
    for i in card_inputs({"columns": [{"column": column} for column in columns]}):
        if i.options_source:
            detail = f"dropdown filled from the {i.options_source} list, no option labels"
        else:
            detail = "choice; option_labels keys: " + ", ".join(option_key(o) for o in i.options)
        lines.append(f'- "{i.key}": {detail}')
    return (
        "While helping the user with their Grundsicherungsantrag (Grundsicherung im Alter und bei "
        "Erwerbsminderung), questions with a fixed set of answers can be asked as a quick answer: when you ask "
        "them, call `show_card` with their fields so the user can tap or pick instead of typing, with one short, "
        "natural sentence before it. Put questions that belong together on one card. Ask like a person would in "
        "conversation. Not while the user is explaining something or asking you something: answer them first. "
        "When you ask about the user's spouse or partner, set `person` to `partner`; for another person, to "
        "their id.\n"
        f"Open quick answers - {'; '.join(whose)}\n"
        "For a card, write the question, an optional hint, a label for each field and a label for each option "
        "value:\n" + "\n".join(lines)
    )


def _text_errors(value: Any, name: str, required: bool = True) -> list[str]:
    if value is None and not required:
        return []
    if not isinstance(value, str) or not 0 < len(value.strip()) <= MAX_TEXT_LENGTH:
        return [f"{name} must be a text of 1 to {MAX_TEXT_LENGTH} characters"]
    return []


def build_card_view(step_id: str, step: dict, args: dict) -> tuple[Optional[dict], list[str]]:
    """The card the frontend renders, from the model's texts. Returns readable errors so the
    model can call again with fixed texts."""
    labels = args.get("labels") if isinstance(args.get("labels"), dict) else {}
    option_labels = args.get("option_labels") if isinstance(args.get("option_labels"), dict) else {}
    errors = _text_errors(args.get("question"), "question") + _text_errors(args.get("hint"), "hint", required=False)
    rendered = []
    for i in card_inputs(step):
        errors += _text_errors(labels.get(i.key), f"labels.{i.key}")
        item: dict[str, Any] = {"field": i.key, "kind": i.kind, "label": labels.get(i.key)}
        if i.optional:
            item["optional"] = True
        if i.options_source:
            item["options_source"] = i.options_source
        elif i.options:
            given = option_labels.get(i.key) if isinstance(option_labels.get(i.key), dict) else {}
            for o in i.options:
                errors += _text_errors(given.get(option_key(o)), f"option_labels.{i.key}.{option_key(o)}")
            item["options"] = [{"value": o, "label": given.get(option_key(o))} for o in i.options]
        rendered.append(item)
    if errors:
        return None, errors
    view = {"card_id": step_id, "question": args["question"], "inputs": rendered}
    if args.get("hint"):
        view["hint"] = args["hint"]
    return view, []


def _matches_kind(card_input: CardInput, value: Any) -> bool:
    if card_input.options:
        return any(value == o and type(value) is type(o) for o in card_input.options)
    if card_input.kind in ("amount", "number"):
        return isinstance(value, (int, float, decimal.Decimal)) and not isinstance(value, bool) and value >= 0
    if card_input.kind == "date":
        try:
            datetime.date.fromisoformat(value)
            return True
        except (TypeError, ValueError):
            return False
    return isinstance(value, str) and 0 < len(value) <= card_input.max_length


def validate_card_answer(
    step: dict, values: Any, schema: type[BaseModel] = UsersUpdateWithRelations
) -> tuple[Optional[BaseModel], list[str]]:
    """Checks a submitted card against its step and `schema`, the applicant's columns unless it is about
    another person; income lines become `income_entries` rows."""
    if not isinstance(values, dict):
        return None, ["values must be an object"]
    values = {key: value.strip() if isinstance(value, str) else value for key, value in values.items()}
    inputs = {i.key: i for i in card_inputs(step)}
    errors = [f"{key} is not part of this card" for key in values if key not in inputs]
    errors += [f"{key} is missing" for key, i in inputs.items() if not i.optional and values.get(key) is None]
    errors += [
        f"invalid value for {key}"
        for key, value in values.items()
        if key in inputs and value is not None and not _matches_kind(inputs[key], value)
    ]
    if errors:
        return None, errors
    payload: dict[str, Any] = {key: value for key, value in values.items() if not inputs[key].income_type}
    income = [i for i in inputs.values() if i.income_type]
    if income:
        payload["income_entries"] = [
            {"income_type": i.income_type, "monthly_amount": values.get(i.key) or 0} for i in income
        ]
    try:
        return schema.model_validate(payload), []
    except ValidationError as error:
        return None, [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
