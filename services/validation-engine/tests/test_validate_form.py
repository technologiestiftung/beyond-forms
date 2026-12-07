import pytest
from datetime import date, timedelta
from typing import Any, Dict

from fastapi.testclient import TestClient

from src.app.main import app
from typing import Optional

from app.domain.field_types import CoercedCountry, CoercedGender, CoercedPastDate, Iban, NonEmptyString
from src.app.domain.forms import Form, FormSection

client = TestClient(app)


class UserInformation(FormSection):
    first_name: NonEmptyString
    last_name: NonEmptyString
    middle_name: Optional[NonEmptyString] = None
    birth_date: CoercedPastDate
    gender: CoercedGender
    nationality: CoercedCountry
    city_of_birth: NonEmptyString
    country_of_birth: CoercedCountry


class Name(FormSection):
    first_name: str
    last_name: str


class Applicant(FormSection):
    name: Name
    marital_status: str


class BankDetails(FormSection):
    iban: Iban
    bic: str | None = None


class TwoSectionForm(Form):
    personal_details: Applicant
    bank_details: BankDetails


@pytest.fixture
def mock_form_registry(monkeypatch) -> Dict[str, Any]:
    mock_data = {"user_information": UserInformation, "two_sections": TwoSectionForm}
    monkeypatch.setattr("src.app.main.form_registry._registry", mock_data)
    return mock_data


def test_validate_form_returns_success_for_valid_user_information(mock_form_registry: Dict[str, Any]) -> None:
    valid_payload: Dict[str, Any] = {
        "form_type": "user_information",
        "form_content": {
            "first_name": "Jane",
            "last_name": "Doe",
            "middle_name": "Quinn",
            "birth_date": "1990-05-15",
            "gender": "FEMALE",
            "nationality": "US",
            "city_of_birth": "New York",
            "country_of_birth": "US",
        },
    }

    response = client.post("/validate-form", json=valid_payload)
    response_data = response.json()

    assert response.status_code == 200
    assert response_data["form_content"]["first_name"] == "Jane"
    assert response_data["is_submittable"] is True


def test_validate_form_returns_error_for_unregistered_form_type(mock_form_registry: Dict[str, Any]) -> None:
    unregistered_payload: Dict[str, Any] = {
        "form_type": "invalid_form_slug",
        "form_content": {"some_field": "some_value"},
    }

    response = client.post("/validate-form", json=unregistered_payload)
    response_data = response.json()

    assert response.status_code == 404
    assert "not found. Available:" in response_data["detail"]


def test_validate_form_returns_error_for_missing_required_fields(mock_form_registry: Dict[str, Any]) -> None:
    incomplete_payload: Dict[str, Any] = {
        "form_type": "user_information",
        "form_content": {"first_name": "Jane"},
    }

    response = client.post("/validate-form?validate_entire_form=True", json=incomplete_payload)
    response_data = response.json()

    assert response.status_code == 422
    assert any("last_name" in error["field_path"] for error in response_data["validation_errors"])
    assert response_data["is_submittable"] is False


def test_validate_form_counts_an_unanswered_column_as_missing(mock_form_registry: Dict[str, Any]) -> None:
    response = client.post(
        "/validate-form",
        json={"form_type": "user_information", "form_content": {"first_name": "Jane", "last_name": None}},
    )
    response_data = response.json()

    assert response.status_code == 200
    assert "last_name" in response_data["missing_fields"]
    assert response_data["is_submittable"] is False


def test_validate_form_returns_error_for_invalid_field_data(mock_form_registry: Dict[str, Any]) -> None:
    future_date: str = (date.today() + timedelta(days=1)).isoformat()

    invalid_data_payload: Dict[str, Any] = {
        "form_type": "user_information",
        "form_content": {
            "first_name": "Jane",
            "last_name": "Doe",
            "birth_date": future_date,
            "gender": "FEMALE",
            "nationality": "US",
            "city_of_birth": "New York",
            "country_of_birth": "US",
        },
    }

    response = client.post("/validate-form", json=invalid_data_payload)
    response_data = response.json()

    assert response.status_code == 422
    assert any("date" in error["field_path"] for error in response_data["validation_errors"])
    assert any("past" in error["message"].lower() for error in response_data["validation_errors"])


def test_missing_fields_reads_every_section_from_the_same_flat_answers(mock_form_registry: Dict[str, Any]) -> None:
    answers = {"first_name": "Jane", "last_name": None, "marital_status": "Single", "iban": None, "bic": None}

    response = client.post("/missing-fields", json={"form_type": "two_sections", "form_content": answers})
    response_data = response.json()

    assert response_data["missing_fields"] == [
        "personal_details -> name -> last_name",
        "bank_details -> iban",
    ]
    assert response_data["is_complete"] is False


def test_missing_fields_is_complete_once_every_required_field_is_answered(mock_form_registry: Dict[str, Any]) -> None:
    answers = {"first_name": "Jane", "last_name": "Doe", "marital_status": "Single", "iban": "DE89370400440532013000"}

    response = client.post("/missing-fields", json={"form_type": "two_sections", "form_content": answers})

    assert response.json() == {"missing_fields": [], "missing_field_count": 0, "is_complete": True}
