from unittest.mock import MagicMock, patch

import pytest
from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.chat_cards import card_step, validate_card_answer, wizard_section
from src.db import get_db
from src.main import app
from src.models import AssetType, MaritalStatusType, Users

client = TestClient(app)

MISSING = {
    "missing_fields": [
        "personal_details -> applicant -> first_name",
        "personal_details -> applicant -> citizenship -> is_german_citizen",
        "personal_details -> partner -> legal_gender",
        "assets -> has_savings_and_cash",
    ]
}


def test_wizard_section_types_every_open_field_of_the_next_section():
    section = wizard_section(MISSING)

    assert section["section"] == "personal_details"
    assert section["missing_fields"] == MISSING["missing_fields"]
    assert [(f["field"], f["person"], f["input"]["kind"]) for f in section["fields"]] == [
        ("first_name", "applicant", "text"),
        ("is_german_citizen", "applicant", "choice"),
        ("legal_gender", "partner", "choice"),
    ]
    assert section["fields"][1]["input"]["options"] == [True, False]


def test_wizard_section_picks_the_asked_section_and_leaves_money_rows_to_the_pages():
    missing = {"missing_fields": [*MISSING["missing_fields"], "deductions -> applicant -> expenses"]}

    assert [f["field"] for f in wizard_section(missing, "assets")["fields"]] == ["has_savings_and_cash"]
    assert wizard_section(missing, "deductions")["fields"][0]["input"] is None


def test_wizard_section_of_a_complete_form():
    assert wizard_section({"missing_fields": []}) == {
        "is_complete": True,
        "section": None,
        "fields": [],
        "missing_fields": [],
    }


def test_an_asset_line_is_asked_as_an_amount_and_saved_as_an_asset_row():
    field = f"assets.{AssetType.SAVINGS_AND_CASH.value}"
    section = wizard_section({"missing_fields": [f"assets -> {field}"]})
    assert section["fields"][0]["input"] == {"key": "asset_savings_and_cash", "kind": "amount"}

    payload, errors = validate_card_answer(card_step([field], quick_only=False), {"asset_savings_and_cash": 5267.56})

    assert errors == []
    assert [(row.asset_type, float(row.amount)) for row in payload.asset_entries] == [
        (AssetType.SAVINGS_AND_CASH, 5267.56)
    ]


def test_card_step_rejects_unknown_asset_lines_and_quick_only_free_inputs():
    assert card_step(["assets.Yachts"], quick_only=False) is None
    assert card_step(["first_name"]) is None
    assert card_step(["first_name"], quick_only=False) is not None


@pytest.fixture
def user():
    db = MagicMock(spec=Session)
    row = Users(phone_number="1234567890", marital_status=MaritalStatusType.MARRIED, associated_persons=[])
    db.query.return_value.filter.return_value.first.return_value = row

    def current_user():
        return AuthUser(user_id="auth-id", user_name="1234567890", session_id="sid", is_authenticated=True)

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = current_user
    app.dependency_overrides[require_authenticated_user] = current_user
    with (
        patch("src.routes.application.profile_tree", return_value={}),
        patch("src.chat_cards.missing_fields", return_value=MISSING),
        patch("src.chat_cards.check_profile_values"),
    ):
        yield row, db
    app.dependency_overrides.clear()


def test_get_wizard_returns_the_next_section(user):
    response = client.get("/application/wizard")

    assert response.status_code == 200
    assert response.json()["section"] == "personal_details"


def test_get_wizard_is_unavailable_without_the_validation_engine(user):
    with patch("src.chat_cards.missing_fields", return_value=None):
        assert client.get("/application/wizard").status_code == 503


def test_wizard_answer_saves_the_user_and_the_partner(user):
    row, db = user

    response = client.post(
        "/application/wizard/answer", json={"fields": ["first_name"], "values": {"first_name": "Helmut"}}
    )
    assert response.status_code == 200
    assert row.first_name == "Helmut"

    response = client.post(
        "/application/wizard/answer",
        json={"fields": ["legal_gender"], "person": "partner", "values": {"legal_gender": "Female"}},
    )
    assert response.status_code == 200
    assert [p.legal_gender for p in row.associated_persons] == ["Female"]
    assert db.commit.call_count == 2


@pytest.mark.parametrize(
    "body",
    [
        {"fields": ["first_name"], "values": {}},
        {"fields": ["no_such_column"], "values": {"no_such_column": "x"}},
        {"fields": ["first_name"], "person": "someone", "values": {"first_name": "x"}},
        {"fields": ["legal_gender"], "values": {"legal_gender": "Robot"}},
    ],
)
def test_wizard_answer_rejects_bad_answers(user, body):
    _, db = user

    assert client.post("/application/wizard/answer", json=body).status_code == 422
    db.commit.assert_not_called()


def test_someones_income_is_asked_as_the_usual_income_lines():
    section = wizard_section({"missing_fields": ["income -> partner -> income"]})

    assert [f["field"] for f in section["fields"]][:2] == [
        "income.Old-Age Pension",
        "income.Reduced Earning Capacity Pension",
    ]
    assert {f["person"] for f in section["fields"]} == {"partner"}
    assert section["fields"][0]["input"] == {"key": "old_age_pension", "kind": "amount", "optional": True}


def test_wizard_answer_gives_the_partner_their_income_rows(user):
    row, _ = user

    response = client.post(
        "/application/wizard/answer",
        json={
            "fields": ["income.Old-Age Pension", "income.Alimony"],
            "person": "partner",
            "values": {"old_age_pension": 520},
        },
    )

    assert response.status_code == 200
    [partner] = row.associated_persons
    assert sorted((r.income_type, float(r.monthly_amount), r.person is partner) for r in row.income_entries) == [
        ("Alimony", 0.0, True),
        ("Old-Age Pension", 520.0, True),
    ]
