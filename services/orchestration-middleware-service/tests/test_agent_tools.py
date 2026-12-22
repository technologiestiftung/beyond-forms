import decimal
import uuid
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, RetryPromptPart, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel
from sqlalchemy.orm import Session

from src.agent.deps import KlaroDeps
from src.agent.tools import beyond_forms_toolset, berlin_social_services_knowledge_base
from src.models import AssociatedPersons, AssociationType, GenderType, Users as DbUser
from src.services.user_service import ProfileValuesRejected, ValidationEngineUnavailable


@pytest.fixture
def mock_db():
    return MagicMock(spec=Session)


@pytest.fixture(autouse=True)
def profile_values():
    """The validation engine's check of the values a write sends; accepts them unless a test says otherwise."""
    with (
        patch("src.agent.tools.check_profile_values") as check,
        patch("src.chat_cards.check_profile_values", new=check),
    ):
        yield check


def _call(tool: str, args: dict, user_row, db):
    """Runs one tool call as the model would make it; returns what the model was told."""
    told = []

    def model(messages, info):
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart(tool, args)])
        told.extend(p.content for p in messages[-1].parts if isinstance(p, (ToolReturnPart, RetryPromptPart)))
        return ModelResponse(parts=[TextPart("ok")])

    agent = Agent(FunctionModel(model), deps_type=KlaroDeps, toolsets=[beyond_forms_toolset])
    agent.run_sync("x", deps=KlaroDeps(db=db, user_row=user_row))
    return told[0]


def _user_with_ingrid() -> tuple[DbUser, AssociatedPersons]:
    ingrid = AssociatedPersons(
        id=uuid.uuid4(),
        association_type=AssociationType.SPOUSE,
        first_name="Ingrid",
        date_of_birth=date(1949, 11, 3),
        sort_order=0,
    )
    user = DbUser(id=uuid.uuid4())
    user.associated_persons = [ingrid]
    return user, ingrid


# ── update_user_data ──────────────────────────────────────────────────


def test_update_user_data_writes_and_commits(mock_db):
    user = DbUser(id=uuid.uuid4())

    result = _call("update_user_data", {"email": "anna@example.org"}, user, mock_db)

    assert result == {"status": "success"}
    assert user.email == "anna@example.org"
    mock_db.commit.assert_called_once()


@pytest.mark.parametrize("field", ["nonexistent_field", "phone_number", "district", "monthly_expenses_total"])
def test_update_user_data_rejects_unknown_and_unwritable_fields(field, mock_db):
    """phone_number is the login; district and monthly_expenses_total are derived."""
    result = _call("update_user_data", {"email": "anna@example.org", field: "value"}, DbUser(), mock_db)

    assert result == {"error": f"Unknown fields: {field}"}
    mock_db.commit.assert_not_called()


def test_update_user_data_stores_nothing_the_validation_engine_rejects(mock_db, profile_values):
    profile_values.side_effect = ProfileValuesRejected(
        {"validation_errors": {"iban": [{"field_path": "iban", "message": "Invalid IBAN", "type": "iban_invalid"}]}}
    )
    user = DbUser()

    result = _call("update_user_data", {"iban": "DE89370400440532013001"}, user, mock_db)

    assert result == {"error": "iban: Invalid IBAN"}
    profile_values.assert_called_once_with({"iban": "DE89370400440532013001"})
    assert user.iban is None
    mock_db.commit.assert_not_called()


def test_update_user_data_saves_nothing_while_the_validation_engine_is_down(mock_db, profile_values):
    profile_values.side_effect = ValidationEngineUnavailable(503, "down")

    result = _call("update_user_data", {"email": "anna@example.org"}, DbUser(), mock_db)

    assert result == {"error": "The data could not be checked right now, so nothing was saved."}
    mock_db.commit.assert_not_called()


def test_update_user_data_rolls_back_a_database_error(mock_db):
    mock_db.commit.side_effect = Exception("DB error")

    result = _call("update_user_data", {"email": "anna@example.org"}, DbUser(), mock_db)

    assert result == {"error": "Database error, nothing was saved."}
    mock_db.rollback.assert_called()


def test_update_user_data_without_a_profile(mock_db):
    assert _call("update_user_data", {"first_name": "Anna"}, None, mock_db) == {
        "error": "User not found in the database."
    }


# ── save_person ───────────────────────────────────────────────────────


def test_save_person_changes_a_person_in_place(mock_db):
    user, ingrid = _user_with_ingrid()

    result = _call(
        "save_person",
        {"person_id": str(ingrid.id), "person": {"previous_benefits_ref_no": "GS-TS-2021-4471"}},
        user,
        mock_db,
    )

    assert result == {"status": "success", "person_id": str(ingrid.id), "sort_order": 0}
    assert user.associated_persons == [ingrid]
    assert (ingrid.previous_benefits_ref_no, ingrid.date_of_birth) == ("GS-TS-2021-4471", date(1949, 11, 3))


def test_save_person_needs_an_id_when_a_first_name_fits_several_people(mock_db):
    user, ingrid = _user_with_ingrid()
    child = AssociatedPersons(
        id=uuid.uuid4(), association_type=AssociationType.CHILD, first_name="Ingrid", sort_order=1
    )
    user.associated_persons.append(child)

    ambiguous = _call("save_person", {"person": {"first_name": "Ingrid", "birth_name": "Klar"}}, user, mock_db)
    by_type = _call(
        "save_person",
        {"person": {"first_name": "Ingrid", "association_type": "Child", "birth_name": "Klar"}},
        user,
        mock_db,
    )

    assert "several people are named" in ambiguous["error"]
    assert by_type["person_id"] == str(child.id)
    assert child.birth_name == "Klar" and ingrid.birth_name is None


def test_save_person_adds_a_person_without_id_and_keeps_the_others(mock_db):
    user, _ = _user_with_ingrid()

    result = _call("save_person", {"person": {"association_type": "Child", "first_name": "Jan"}}, user, mock_db)

    assert result["sort_order"] == 1
    assert [(p.first_name, p.sort_order) for p in user.associated_persons] == [("Ingrid", 0), ("Jan", 1)]


def test_save_person_matches_a_partner_sent_without_id(mock_db):
    user, ingrid = _user_with_ingrid()

    result = _call("save_person", {"person": {"association_type": "Spouse", "has_guardian": False}}, user, mock_db)

    assert result["person_id"] == str(ingrid.id)
    assert user.associated_persons == [ingrid]
    assert ingrid.has_guardian is False


def test_save_person_rejects_an_unknown_person_id(mock_db):
    user, _ = _user_with_ingrid()

    result = _call("save_person", {"person_id": str(uuid.uuid4()), "person": {"first_name": "X"}}, user, mock_db)

    assert result["error"].startswith("no stored person with id")
    mock_db.commit.assert_not_called()


def test_save_person_rejects_unknown_fields(mock_db):
    user, ingrid = _user_with_ingrid()

    result = _call("save_person", {"person_id": str(ingrid.id), "person": {"shoe_size": 42}}, user, mock_db)

    assert result == {"error": "Unknown fields: shoe_size"}
    mock_db.commit.assert_not_called()


def test_save_person_needs_an_association_type_for_someone_new(mock_db):
    user, _ = _user_with_ingrid()

    result = _call("save_person", {"person": {"first_name": "Jan"}}, user, mock_db)

    assert "association_type" in result["error"]
    assert len(user.associated_persons) == 1


# ── get_user_data ─────────────────────────────────────────────────────


def test_get_user_data_returns_serialized_fields(mock_db):
    user = DbUser(
        id=uuid.uuid4(),
        first_name="Anna",
        legal_gender=GenderType.FEMALE,
        date_of_birth=date(1990, 5, 15),
        rent_total=decimal.Decimal("550.00"),
        zip_code="10178",
        city="Berlin",
        street="Rathausstraße",
    )

    result = _call("get_user_data", {}, user, mock_db)

    assert result["first_name"] == "Anna"
    assert result["legal_gender"] == "Female"
    assert result["date_of_birth"] == "1990-05-15"
    assert result["rent_total"] == "550.00"
    assert (result["zip_code"], result["city"], result["street"]) == ("10178", "Berlin", "Rathausstraße")


def test_get_user_data_without_a_profile(mock_db):
    assert _call("get_user_data", {}, None, mock_db) == {"error": "User not found in the database."}


# ── Knowledge base ────────────────────────────────────────────────────


@pytest.fixture
def rag(monkeypatch):
    monkeypatch.setenv("GCP_RAG_ENGINE_REGION", "europe-west3")
    monkeypatch.setenv("RAG_ENGINE_CORPUS", "corpus-1")
    with patch("src.agent.tools.vertexai.init"), patch("src.agent.tools.rag.async_retrieve_contexts") as retrieve:
        yield retrieve


def _contexts(*texts):
    return SimpleNamespace(contexts=SimpleNamespace(contexts=[SimpleNamespace(text=t) for t in texts]))


@pytest.mark.asyncio
async def test_knowledge_base_joins_the_retrieved_chunks(rag):
    rag.return_value = _contexts("Grundsicherung …", "", "Sozialamt Mitte …")

    result = await berlin_social_services_knowledge_base("Wo ist das Sozialamt?")

    assert result == "Grundsicherung …\n\n---\n\nSozialamt Mitte …"
    kwargs = rag.call_args.kwargs
    assert kwargs["text"] == "Wo ist das Sozialamt?"
    assert kwargs["rag_resources"][0].rag_corpus.endswith("/locations/europe-west3/ragCorpora/corpus-1")


@pytest.mark.asyncio
async def test_knowledge_base_says_when_nothing_matches(rag):
    rag.return_value = _contexts()

    assert await berlin_social_services_knowledge_base("?") == "No relevant information found."


@pytest.mark.asyncio
async def test_knowledge_base_hides_its_errors(rag):
    rag.side_effect = RuntimeError("permission denied for projects/secret")

    result = await berlin_social_services_knowledge_base("?")

    assert result == "Error: The knowledge base is temporarily unavailable."
