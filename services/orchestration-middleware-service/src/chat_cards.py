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

from sqlalchemy.orm import Session

from src.models import (
    AssetType,
    AssociatedPersons,
    AssociatedPersonsUpdate,
    AssociationType,
    IncomeType,
    MaritalStatusType,
    Users,
    UsersUpdateWithRelations,
)
from src.services.form_context import PARTNER_TYPES
from src.services.user_service import (
    RELATION_KEYS,
    missing_fields,
    ProfileWriteError,
    check_profile_values,
    write_profile_payload,
)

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
    asset_type: Optional[str] = None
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
    column_type = getattr(column_type, "data_type", column_type)
    return next((kind for type_, kind in _KIND_BY_COLUMN_TYPE if isinstance(column_type, type_)), "text")


def _column(name: str) -> sa.Column:
    """A card input's column; the columns only a person has come from `associated_persons`."""
    return (
        Users.__table__.columns.get(name)
        if name in Users.__table__.columns
        else AssociatedPersons.__table__.columns[name]
    )


def _card_input(entry: dict) -> CardInput:
    if "asset_type" in entry:
        asset_type = entry["asset_type"]
        return CardInput(f"asset_{_income_key(asset_type)}", "amount", asset_type=asset_type)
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


def _on_card(card_input: CardInput) -> bool:
    """Choices and lists, except yes or no: a card for those turns the chat into a form."""
    return card_input.kind in QUICK_ANSWER_KINDS and set(card_input.options) != {True, False}


def _quick_answer(path: list[str]) -> bool:
    table = AssociatedPersons.__table__ if "partner" in path else Users.__table__
    return path[-1] in table.columns and _on_card(card_inputs({"columns": [{"column": path[-1]}]})[0])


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


ASSET_FIELD_PREFIX = "assets."
INCOME_FIELD_PREFIX = "income."
WIZARD_INCOME_TYPES = (
    IncomeType.OLD_AGE_PENSION,
    IncomeType.REDUCED_EARNING_CAPACITY_PENSION,
    IncomeType.SURVIVOR_PENSION,
    IncomeType.EMPLOYMENT,
    IncomeType.OTHER_SELF_EMPLOYMENT,
    IncomeType.HEALTH_INSURANCE_BENEFITS,
    IncomeType.ALIMONY,
    IncomeType.RENTAL_AND_LEASING,
)


def _step_entry(field: Any) -> Optional[dict]:
    """A card field: a profile column, or a money line as the form names it, `assets.<asset type>` or
    `income.<income type>`."""
    if not isinstance(field, str):
        return None
    if field.startswith(ASSET_FIELD_PREFIX):
        asset_type = field.removeprefix(ASSET_FIELD_PREFIX)
        return {"asset_type": asset_type} if asset_type in AssetType._value2member_map_ else None
    if field.startswith(INCOME_FIELD_PREFIX):
        income_type = field.removeprefix(INCOME_FIELD_PREFIX)
        return {"income_type": income_type} if income_type in IncomeType._value2member_map_ else None
    known = {*Users.__table__.columns.keys(), *AssociatedPersons.__table__.columns.keys()}
    return {"column": field} if field in known else None


def card_step(fields: Any, quick_only: bool = True) -> Optional[dict[str, Any]]:
    """The card for these fields, in the shape the cards render; None unless each is a profile column or asset
    line and, with `quick_only`, has a fixed set of answers."""
    if not isinstance(fields, list) or not fields:
        return None
    entries = [_step_entry(field) for field in dict.fromkeys(fields)]
    if not all(entries):
        return None
    step = {"columns": entries}
    return step if not quick_only or all(_on_card(i) for i in card_inputs(step)) else None


def _input_view(card_input: CardInput) -> dict[str, Any]:
    view: dict[str, Any] = {"key": card_input.key, "kind": card_input.kind}
    if card_input.options:
        view["options"] = list(card_input.options)
    if card_input.options_source:
        view["options_source"] = card_input.options_source
    if card_input.optional:
        view["optional"] = True
    return view


WIZARD_FORM_TYPE = "antrag_grundsicherung_im_alter"


def wizard_state(form_content: dict, section: Optional[str] = None) -> Optional[dict[str, Any]]:
    """The wizard's next section, or `section`, for a profile tree; None while the validation engine is
    unavailable."""
    missing = missing_fields(WIZARD_FORM_TYPE, form_content)
    return None if missing is None else wizard_section(missing, section)


def _wizard_fields(path: list[str], person: str) -> list[dict[str, Any]]:
    """How the wizard asks an open field: as its column, as a money line, or, for someone's income, as the
    usual income lines. `input` is None for the money rows only the wizard's own pages ask."""
    leaf = path[-1]
    table = AssociatedPersons.__table__ if person == "partner" else Users.__table__
    if leaf == "income":
        names = [f"{INCOME_FIELD_PREFIX}{income_type.value}" for income_type in WIZARD_INCOME_TYPES]
    elif leaf in table.columns or leaf.startswith(ASSET_FIELD_PREFIX):
        names = [leaf]
    else:
        names = []
    fields = []
    for name in names:
        step = card_step([name], quick_only=False)
        input_view = _input_view(card_inputs(step)[0]) if step else None
        fields.append({"path": " -> ".join(path), "field": name, "person": person, "input": input_view})
    return fields or [{"path": " -> ".join(path), "field": leaf, "person": person, "input": None}]


def wizard_section(missing: dict[str, Any], section: Optional[str] = None) -> dict[str, Any]:
    """The open fields of the next section, or of `section`, in form order, for the wizard without the chat. Each
    says whose it is and how to ask it. `missing_fields` lists all open fields, so the wizard can pick its next
    page."""
    paths = [field.split(" -> ") for field in missing["missing_fields"]]
    if not paths:
        return {"is_complete": True, "section": None, "fields": [], "missing_fields": []}
    name = section or paths[0][0]
    fields = []
    for path in paths:
        if path[0] == name:
            fields += _wizard_fields(path, "partner" if "partner" in path else "applicant")
    return {"is_complete": False, "section": name, "fields": fields, "missing_fields": missing["missing_fields"]}


def option_key(value: Any) -> str:
    """Options are keyed by their JSON text, so booleans read "true"/"false"."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


APPLICATION_DONE_PROMPT = (
    "Everything this application needs is answered, so there is nothing left to ask for it. If they ask to "
    "continue, tell them their answers are complete and that they can review them under Antrag."
)


def card_prompt(section: dict) -> str:
    """The open quick answers, for whom, and the option keys `show_card` needs labels for."""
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
    return f"Open quick answers - {'; '.join(whose)}\n" + "\n".join(lines)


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
    payload: dict[str, Any] = {
        key: value for key, value in values.items() if not inputs[key].income_type and not inputs[key].asset_type
    }
    income = [i for i in inputs.values() if i.income_type]
    if income:
        payload["income_entries"] = [
            {"income_type": i.income_type, "monthly_amount": values.get(i.key) or 0} for i in income
        ]
    assets = [i for i in inputs.values() if i.asset_type]
    if assets:
        payload["asset_entries"] = [{"asset_type": i.asset_type, "amount": values.get(i.key)} for i in assets]
    try:
        return schema.model_validate(payload), []
    except ValidationError as error:
        return None, [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]


PARTNER_BY_MARITAL_STATUS = {
    MaritalStatusType.MARRIED: AssociationType.SPOUSE,
    MaritalStatusType.REGISTERED_CIVIL_PARTNERSHIP: AssociationType.REGISTERED_PARTNER,
    MaritalStatusType.COHABITING: AssociationType.COHABITING_PARTNER,
}


def card_person(user_row: Users, person: str) -> AssociatedPersons:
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


def validate_person_answer(
    step: dict, values: Any
) -> tuple[Optional[tuple[BaseModel, Optional[BaseModel]]], list[str]]:
    """Checks a card about another person: their columns against `associated_persons`, and their money lines as
    the user's rows, which `write_card_answer` then gives the person."""
    if not isinstance(values, dict):
        return None, ["values must be an object"]
    money = {"columns": [entry for entry in step["columns"] if "column" not in entry]}
    columns = {"columns": [entry for entry in step["columns"] if "column" in entry]}
    money_keys = {i.key for i in card_inputs(money)}
    errors: list[str] = []
    payload = rows = None
    if columns["columns"]:
        payload, errors = validate_card_answer(
            columns, {k: v for k, v in values.items() if k not in money_keys}, AssociatedPersonsUpdate
        )
    else:
        errors = [f"{key} is not part of this card" for key in values if key not in money_keys]
        payload = AssociatedPersonsUpdate()
    if money["columns"] and not errors:
        rows, errors = validate_card_answer(money, {k: v for k, v in values.items() if k in money_keys})
    return (None, errors) if errors else ((payload, rows), [])


def write_card_answer(
    db: Session, user_row: Users, person: Optional[str], payload: BaseModel, rows: Optional[BaseModel] = None
) -> None:
    """Writes a validated card answer onto the user, or onto `person` (`partner` or a stored id) with `rows`, their
    money lines. Raises ProfileWriteError or ValidationEngineUnavailable; the caller commits."""
    if person not in (None, "applicant"):
        fields = payload.model_dump(exclude_unset=True)
        check_profile_values({}, [fields])
        row = card_person(user_row, person)
        for key, value in fields.items():
            setattr(row, key, value)
        if rows is not None:
            owned = {
                key: [{**item, "person_sort_order": row.sort_order} for item in items]
                for key, items in rows.model_dump(exclude_unset=True, include=RELATION_KEYS).items()
            }
            write_profile_payload(db, user_row, UsersUpdateWithRelations.model_validate(owned))
        return
    check_profile_values(
        payload.model_dump(exclude_unset=True, exclude=RELATION_KEYS),
        [p.model_dump(exclude_unset=True) for p in payload.associated_persons or []],
    )
    write_profile_payload(db, user_row, payload)
