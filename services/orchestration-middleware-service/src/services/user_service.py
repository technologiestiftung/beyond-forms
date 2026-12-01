import os
import uuid
import logging
from typing import Any, Mapping, Optional, Sequence
from google.cloud import storage

import requests
from fastapi import HTTPException, Depends
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session, object_session

from src.models import (
    AssetEntries,
    AssetEntriesCreate,
    AssociatedPersons,
    AssociatedPersonsCreate,
    BenefitClaimEntries,
    BenefitClaimEntriesCreate,
    ExpenseEntries,
    ExpenseEntriesCreate,
    IncomeEntries,
    IncomeEntriesCreate,
    Users as DbUser,
    UserApplications,
    UserDocuments,
    DocumentStatusType,
    UploadedFiles,
    UsersUpdateWithRelations,
)
from pydantic import BaseModel, ValidationError

from src.db import get_db
from src.services.berlin_districts import sync_berlin_district
from src.utils import get_google_id_token

logger = logging.getLogger(__name__)


ENDPOINT_VALIDATION_ENGINE = os.environ.get("ENDPOINT_VALIDATION_ENGINE", "http://validation-engine:8080")


class ProfileWriteError(Exception):
    """A payload the caller sent is not writable. Every route translates this into its own
    idiom (tool-error dict, HTTP 422, DemoSeedError) so one bad payload cannot mean three
    different things depending on which endpoint received it."""


class ProfileValuesRejected(ProfileWriteError):
    """The validation engine rejected values; `body` is its 422 response, field by field."""

    def __init__(self, body: dict):
        errors = body.get("validation_errors") or {}
        messages = [f"{field}: {error['message']}" for field, items in errors.items() for error in items]
        super().__init__("; ".join(messages) or "Invalid values")
        self.body = body


class ValidationEngineUnavailable(Exception):
    """The validation engine could not check the values, so nothing may be written."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def check_profile_values(columns: Mapping[str, Any], people: Sequence[Mapping[str, Any]] = ()) -> None:
    """Every write checks its values with the validation engine before anything is stored: the user's
    columns, and each person's. Raises ProfileValuesRejected or ValidationEngineUnavailable."""
    errors = _rejected_values(columns)
    for index, person in enumerate(people):
        errors |= {f"associated_persons.{index}.{name}": items for name, items in _rejected_values(person).items()}
    if errors:
        raise ProfileValuesRejected({"detail": "Validation failed", "validation_errors": errors})


def missing_fields(form_type: str, form_content: Mapping[str, Any], timeout: float = 10) -> Optional[dict[str, Any]]:
    """The validation engine's `/missing-fields` answer for a profile tree, or None while it is unavailable or has
    no model of the form yet."""
    headers = {}
    token = get_google_id_token(ENDPOINT_VALIDATION_ENGINE)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.post(
            f"{ENDPOINT_VALIDATION_ENGINE}/missing-fields",
            json={"form_type": form_type, "form_content": form_content},
            headers=headers,
            timeout=timeout,
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException:
        logger.warning("Validation engine /missing-fields is unavailable", exc_info=True)
        return None


def _rejected_values(fields: Mapping[str, Any]) -> dict[str, list]:
    if not fields:
        return {}
    headers = {}
    token = get_google_id_token(ENDPOINT_VALIDATION_ENGINE)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.post(
            f"{ENDPOINT_VALIDATION_ENGINE}/validate-fields",
            json={"fields": jsonable_encoder(fields)},
            headers=headers,
            timeout=10,
        )
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to call validation engine: {str(e)}", exc_info=True)
        raise ValidationEngineUnavailable(504, "Gateway Timeout: Could not reach upstream service.") from e
    if response.status_code in (401, 403):
        logger.error(f"Middleware failed to authenticate with Validation Engine: {response.status_code}")
        raise ValidationEngineUnavailable(502, "Upstream service authentication failure.")
    if response.status_code == 422:
        return response.json().get("validation_errors") or {}
    if response.status_code >= 400:
        logger.error(f"Validation engine failed to check profile values: {response.status_code}")
        raise ValidationEngineUnavailable(502, "Upstream service returned an error.")
    return {}


def _collection_writer(model: type, schema: type[BaseModel], attr: str):
    """Builds the writer for one child collection. `sort_order` is renumbered from list
    order so the PDFs' fixed person slots do not shift when someone is removed from the
    middle; the whole collection is replaced, and delete-orphan removes what dropped out."""

    def write(user_row: DbUser, items: object) -> None:
        if items is None:
            items = []
        if not isinstance(items, list):
            raise ProfileWriteError(f"{attr}: expected a list, got {type(items).__name__}")
        try:
            rows = [schema.model_validate(item) for item in items]
        except ValidationError as exc:
            raise ProfileWriteError(f"{attr}: {exc}") from exc
        setattr(
            user_row,
            attr,
            [model(**{**row.model_dump(), "sort_order": index}) for index, row in enumerate(rows)],
        )

    return write


def _money_grid_writer(model: type, schema: type[BaseModel], attr: str, type_field: Optional[str] = None):
    """Builds the writer for one money grid. Each row names its owner by
    `person_sort_order` rather than by id, because a person created in the same request
    has no id yet; the row is attached through the relationship so SQLAlchemy fills in
    both `user_id` and `person_id` on flush.

    `type_field` names the column the table's unique index is on, so a payload that lists
    the same form line twice for one person is rejected as a bad payload instead of
    surfacing as an IntegrityError at commit time. None for the free-list grids, whose
    rows are instead renumbered from list order so `sort_order` decides which of the
    form's blank numbered rows a record lands in."""

    def write(user_row: DbUser, items: object) -> None:
        if items is None:
            items = []
        if not isinstance(items, list):
            raise ProfileWriteError(f"{attr}: expected a list, got {type(items).__name__}")
        try:
            rows = [schema.model_validate(item) for item in items]
        except ValidationError as exc:
            raise ProfileWriteError(f"{attr}: {exc}") from exc

        # Emptying the collection and flushing before the replacements are built: within
        # one flush SQLAlchemy emits a mapper's INSERTs before its DELETEs, so replacing
        # the collection in place would insert a row for a form line the citizen already
        # has while the old row is still there - an IntegrityError against the
        # (person, type) unique index on every second write of the same line.
        session = object_session(user_row)
        if getattr(user_row, attr):
            setattr(user_row, attr, [])
            if session is not None:
                session.flush()

        by_sort_order = {person.sort_order: person for person in user_row.associated_persons}
        built = []
        seen: set[tuple] = set()
        for index, row in enumerate(rows):
            fields = row.model_dump()
            sort_order = fields.pop("person_sort_order")
            person = None
            if sort_order is not None:
                person = by_sort_order.get(sort_order)
                if person is None:
                    raise ProfileWriteError(
                        f"{attr}: no associated person with sort_order {sort_order}; "
                        "send associated_persons in the same payload"
                    )
            if type_field is not None:
                key = (sort_order, fields[type_field])
                if key in seen:
                    raise ProfileWriteError(
                        f"{attr}: duplicate {type_field} {fields[type_field]!r} for the same person; "
                        "send one row per form line"
                    )
                seen.add(key)
            else:
                fields["sort_order"] = index
            built.append(model(**fields, person=person))
        setattr(user_row, attr, built)

    return write


RELATION_WRITERS = {
    "associated_persons": _collection_writer(AssociatedPersons, AssociatedPersonsCreate, "associated_persons"),
    "income_entries": _money_grid_writer(IncomeEntries, IncomeEntriesCreate, "income_entries", "income_type"),
    "expense_entries": _money_grid_writer(ExpenseEntries, ExpenseEntriesCreate, "expense_entries", "expense_type"),
    "asset_entries": _money_grid_writer(AssetEntries, AssetEntriesCreate, "asset_entries", "asset_type"),
    "benefit_claim_entries": _money_grid_writer(BenefitClaimEntries, BenefitClaimEntriesCreate, "benefit_claim_entries"),
}
RELATION_KEYS = frozenset(RELATION_WRITERS)
RELATION_WRITE_ORDER = tuple(RELATION_WRITERS)

_MERGEABLE_MONEY_GRIDS: dict[str, tuple[type[BaseModel], str]] = {
    "income_entries": (IncomeEntriesCreate, "income_type"),
    "expense_entries": (ExpenseEntriesCreate, "expense_type"),
    "asset_entries": (AssetEntriesCreate, "asset_type"),
}


def stored_money_row(schema: type[BaseModel], row: Any) -> dict:
    """A stored money row in the shape a write sends it, naming its person by `sort_order`,
    which the row itself does not hold."""
    return {
        **schema.model_validate(row).model_dump(mode="json"),
        "person_sort_order": row.person.sort_order if row.person is not None else None,
    }


def _reconcile_money_grid_items(user_row: DbUser, key: str, items: object) -> object:
    spec = _MERGEABLE_MONEY_GRIDS.get(key)
    if spec is None or not isinstance(items, list):
        return items
    schema, type_field = spec

    merged: dict[tuple, dict] = {}
    for row in getattr(user_row, key):
        dumped = stored_money_row(schema, row)
        merged[(dumped["person_sort_order"], dumped[type_field])] = dumped

    for item in items:
        try:
            # SQLModel's model_validate copies an instance with every field marked as set, which exclude_unset relies on
            validated = item if isinstance(item, schema) else schema.model_validate(item)
        except ValidationError:
            return items
        dumped = validated.model_dump(mode="json")
        row_key = (dumped["person_sort_order"], dumped[type_field])
        # a row that only sends its amount keeps its stored office and reference
        stored = merged.get(row_key)
        merged[row_key] = {**stored, **validated.model_dump(mode="json", exclude_unset=True)} if stored else dumped

    return list(merged.values())


def ordered_profile_items(payload: Mapping[str, Any]) -> list[tuple[str, Any]]:
    """`payload` as (key, value) pairs with the relationship keys moved to the end in
    RELATION_WRITE_ORDER. Plain columns are order-independent; the relationships are not,
    and a caller that iterates an arbitrary dict (an LLM tool call, a persona JSON file)
    would otherwise write them in whatever order the keys happened to arrive in."""
    relations = [(key, payload[key]) for key in RELATION_WRITE_ORDER if key in payload]
    columns = [(key, value) for key, value in payload.items() if key not in RELATION_KEYS]
    return columns + relations


def apply_profile_key(user_row: DbUser, key: str, value: object) -> bool:
    """Writes one payload key that is a relationship. Returns False if `key` is a plain
    column, which the caller then assigns itself. Raises ProfileWriteError on bad input."""
    writer = RELATION_WRITERS.get(key)
    if writer is None:
        return False
    writer(user_row, _reconcile_money_grid_items(user_row, key, value))
    return True


DISTRICT_SYNC_FIELDS = frozenset({"street", "house_number", "zip_code", "city"})


def write_profile_payload(db: Session, user_row: DbUser, payload: UsersUpdateWithRelations) -> None:
    """Writes the fields a validated profile payload sets, the same way for POST /profile and
    for chat cards. Raises ProfileWriteError on bad input; the caller commits."""
    address_changed = False
    for key, value in ordered_profile_items(payload.model_dump(exclude_unset=True)):
        if key in RELATION_KEYS:
            # Already validated by the request schema, so hand over the model
            # instances rather than round-tripping the dumped dicts.
            value = getattr(payload, key)
        if apply_profile_key(user_row, key, value):
            continue
        if key in DISTRICT_SYNC_FIELDS and getattr(user_row, key) != value:
            address_changed = True
        setattr(user_row, key, value)

    if address_changed:
        user_row.district = sync_berlin_district(
            db=db,
            street=user_row.street,
            house_number=user_row.house_number,
            zip_code=user_row.zip_code,
            city=user_row.city,
        )


class UserService:
    def __init__(self, db: Session, storage_client: Optional[storage.Client] = None):
        self.db = db
        self.storage_client = storage_client

    def cleanup_missing_gcs_files(self, user_id: uuid.UUID):
        """
        Reconciles UserDocuments database entries against physical GCS bucket listings.
        If a GCS blob has been scrubbed by bucket TTL rules, updates the database row status or unlinks it.
        """
        docs = (
            self.db.query(UserDocuments, UploadedFiles)
            .outerjoin(UploadedFiles, UserDocuments.fk_file_id == UploadedFiles.id)
            .filter(
                UserDocuments.fk_user_id == user_id,
                UserDocuments.status == DocumentStatusType.VERIFIED,
                UserDocuments.fk_file_id.isnot(None),
            )
            .all()
        )

        if not docs:
            return

        client = self.storage_client
        if not client:
            try:
                client = storage.Client()
            except Exception as e:
                logger.warning(f"Storage client could not be initialized for scavenging: {e}")
                return

        changed = False
        for doc, file_record in docs:
            if file_record and file_record.bucket_name and file_record.object_name:
                try:
                    bucket = client.bucket(file_record.bucket_name)
                    blob = bucket.blob(file_record.object_name)
                    if not blob.exists():
                        doc.status = DocumentStatusType.FAILED
                        doc.user_error_code = "GCS_BLOB_MISSING"
                        doc.internal_error_log = (
                            doc.internal_error_log + "; " if doc.internal_error_log else ""
                        ) + f"Physical GCS object {file_record.object_name} was scrubbed by storage TTL policy."
                        self.db.add(doc)
                        changed = True
                        logger.info(
                            f"Reconciled orphaned document {doc.document_id} to FAILED. Physical GCS object missing."
                        )
                except Exception as e:
                    logger.warning(f"Error checking existence of GCS blob {file_record.object_name}: {e}")

        if changed:
            self.db.commit()

    def cleanup_stale_documents(self, user_id: uuid.UUID):
        """
        Finds documents in 'processing' state for too long and marks them as 'failed'.
        """
        from datetime import datetime, timezone, timedelta

        threshold = datetime.now(timezone.utc) - timedelta(minutes=5)

        stale_docs = (
            self.db.query(UserDocuments)
            .filter(
                UserDocuments.fk_user_id == user_id,
                UserDocuments.status == DocumentStatusType.PROCESSING,
                UserDocuments.created_at < threshold,
            )
            .all()
        )

        if stale_docs:
            for doc in stale_docs:
                doc.status = DocumentStatusType.FAILED
                doc.user_error_code = "PROCESSING_TIMEOUT"
                doc.internal_error_log = "Document processing timed out after 5 minutes."
                self.db.add(doc)
            self.db.commit()

    def get_internal_user_id(self, phone_number_id: str) -> str:
        """
        Looks up and returns the internal user ID from the phone_number ID.
        """
        user = self.db.query(DbUser).filter(DbUser.phone_number == phone_number_id).first()

        if not user:
            raise HTTPException(status_code=404, detail="User not found in internal database")

        return user.id

    def get_user_application(self, internal_user_id: str, application_id: uuid.UUID) -> UserApplications:
        """Fetches an application by id, scoped to the given user. Raises 404 if it does not
        exist or belongs to someone else, so a caller cannot attach a document to another
        user's application by guessing an id (IDOR prevention)."""
        application = (
            self.db.query(UserApplications)
            .filter(
                UserApplications.application_id == application_id,
                UserApplications.fk_user_id == internal_user_id,
            )
            .first()
        )
        if application is None:
            raise HTTPException(status_code=404, detail="Application not found")
        return application

    def get_or_create_user_application(self, internal_user_id: str, form_type: str) -> tuple[str, str]:
        """
        Finds the user's application for `form_type`, or creates one.
        """
        application = (
            self.db.query(UserApplications)
            .filter(
                UserApplications.fk_user_id == internal_user_id,
                UserApplications.form_type == form_type,
            )
            .first()
        )

        if application:
            application_id = application.application_id
        else:
            application_id = uuid.uuid4()
            new_app = UserApplications(
                application_id=application_id,
                fk_user_id=internal_user_id,
                form_type=form_type,
                status="in_progress",
                form_data={},
            )
            self.db.add(new_app)
            self.db.flush()

        return internal_user_id, application_id


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    """FastAPI dependency to get a UserService."""
    from src.routes.files import get_storage_client

    return UserService(db, storage_client=get_storage_client())
