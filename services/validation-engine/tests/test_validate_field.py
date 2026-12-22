import pytest
from typing import Any, Dict
from fastapi.testclient import TestClient
from pydantic import EmailStr

from src.app.main import app

client = TestClient(app)


@pytest.fixture
def mock_field_registry(monkeypatch) -> Dict[str, Any]:
    mock_data = {"email_address": EmailStr}
    # patch the internal dictionary of the registry instance
    monkeypatch.setattr("src.app.main.field_registry._registry", mock_data)
    return mock_data


def test_error_for_unregistered_field_type(mock_field_registry: Dict[str, Any]) -> None:
    request_payload: Dict[str, Any] = {"field_type": "non_existent_type", "field_value": "some_value"}

    response = client.post("/validate-field", json=request_payload)
    response_data = response.json()

    assert response.status_code == 404
    assert "not found" in response_data["detail"]


def test_validation_error_for_invalid_email_format(mock_field_registry: Dict[str, Any]) -> None:
    request_payload: Dict[str, Any] = {"field_type": "email_address", "field_value": "invalid@email!com"}

    response = client.post("/validate-field", json=request_payload)
    response_data = response.json()

    assert response.status_code == 422
    assert len(response_data["validation_errors"]) > 0


def test_success_for_valid_email_format(mock_field_registry: Dict[str, Any]) -> None:
    valid_email: str = "test.user@example.com"
    request_payload: Dict[str, Any] = {"field_type": "email_address", "field_value": valid_email}

    response = client.post("/validate-field", json=request_payload)
    response_data = response.json()

    assert response.status_code == 200
    assert response_data["validated_value"] == valid_email


def test_validate_fields_address_mapping() -> None:
    request_payload = {
        "fields": {
            "street": "Hauptstraße",
            "house_number": "12A",
            "zip_code": "12345",
            "city": "Berlin",
            "state": "Berlin",
        }
    }
    response = client.post("/validate-fields", json=request_payload)
    response_data = response.json()

    assert response.status_code == 200
    validated = response_data["validated_fields"]
    assert validated["street"] == "Hauptstraße"
    assert validated["house_number"] == "12A"
    assert validated["zip_code"] == "12345"
    assert validated["city"] == "Berlin"
    assert validated["state"] == "Berlin"


def test_validate_fields_rejects_invalid_legal_gender() -> None:
    response = client.post("/validate-fields", json={"fields": {"legal_gender": ">"}})
    response_data = response.json()

    assert response.status_code == 422
    assert "legal_gender" in response_data["validation_errors"]


def test_validate_fields_checks_columns_only_associated_persons_have() -> None:
    response = client.post("/validate-fields", json={"fields": {"sort_order": -1}})

    assert response.status_code == 422
    assert "sort_order" in response.json()["validation_errors"]


def test_validate_fields_rejects_unrecognised_legal_gender() -> None:
    response = client.post(
        "/validate-fields",
        json={"fields": {"legal_gender": "UnrecognisedGenderRawString"}},
    )
    response_data = response.json()

    assert response.status_code == 422
    assert "legal_gender" in response_data["validation_errors"]


def test_validate_fields_with_document_type_rejects_unknown_field_on_identity_document():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "identity_document",
            "fields": {"given_names": "Max", "gender": ">"},
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert "gender" in body["validation_errors"]


def test_validate_fields_with_document_type_rejects_invalid_gender_on_residence_permit():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "residence_permit",
            "fields": {"given_names": "Max", "gender": ">"},
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert "gender" in body["validation_errors"]


def test_validate_fields_with_document_type_accepts_valid_residence_permit_gender():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "residence_permit",
            "fields": {"given_names": "Max", "gender": "M"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["validated_fields"]["gender"] == "M"
    assert body["profile_sync"]["legal_gender"] == "Male"


def test_validate_fields_with_document_type_unknown_document_type():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "not_a_real_document",
            "fields": {"given_names": "Max"},
        },
    )
    assert response.status_code == 400


def test_validate_fields_with_document_type_rejects_invalid_gender_via_profile_rules():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "residence_permit",
            "fields": {"given_names": "Max", "gender": "UnrecognisedGenderRawString"},
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert "gender" in body["validation_errors"]


def test_validate_fields_with_document_type_parses_address_into_profile_sync():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "identity_document",
            "fields": {"address": "Hauptstraße 12, 10115 Berlin"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["profile_sync"]["street"] == "Hauptstraße"
    assert body["profile_sync"]["house_number"] == "12"
    assert body["profile_sync"]["zip_code"] == "10115"
    assert body["profile_sync"]["city"] == "Berlin"


def test_validate_fields_with_document_type_syncs_same_named_profile_fields_without_alias_map():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "registration_certificate",
            "fields": {"marital_status": "married"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["profile_sync"]["marital_status"] == "Married"


def test_validate_fields_with_document_type_syncs_a_german_marital_status_as_the_database_spells_it():
    response = client.post(
        "/validate-fields",
        json={"document_type": "registration_certificate", "fields": {"marital_status": "verheiratet"}},
    )

    assert response.status_code == 200
    assert response.json()["profile_sync"]["marital_status"] == "Married"


def test_validate_fields_with_document_type_syncs_bank_statement_fields_but_not_the_net_pension():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "bank_statements",
            "fields": {
                "amount_pension": "650.00",
                "amount_rent": "430.00",
                "iban": "DE89370400440532013000",
                "account_holder_name": "Helmut Klar",
            },
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["validated_fields"]["amount_pension"] == 650.0
    assert body["validated_fields"]["amount_rent"] == 430.0
    assert "pension_income" not in body["profile_sync"]
    assert body["profile_sync"]["rent_total"] == 430.0
    assert body["profile_sync"]["iban"] == "DE89370400440532013000"
    assert body["profile_sync"]["account_holder"] == "Helmut Klar"


def test_validate_fields_with_pension_notice_syncs_to_profile():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "pension_notice",
            "fields": {
                "monthly_amount": "650.00",
                "pension_insurance_number": "33010259M041",
            },
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["validated_fields"]["monthly_amount"] == 650.0
    assert body["validated_fields"]["pension_insurance_number"] == "33010259M041"
    assert body["profile_sync"]["pension_income"] == 650.0
    assert body["profile_sync"]["pension_insurance_no"] == "33010259M041"


@pytest.mark.parametrize("amount", ["-650", "abc", ""])
def test_validate_fields_never_syncs_an_invented_pension_amount(amount):
    response = client.post(
        "/validate-fields", json={"document_type": "pension_notice", "fields": {"monthly_amount": amount}}
    )
    assert "pension_income" not in (response.json().get("profile_sync") or {})
    assert response.status_code == (200 if amount == "" else 422)


def test_validate_fields_with_document_type_maps_rental_contract_rent_to_profile():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "rental_contract",
            "fields": {"monthly_total_rent": "550.50"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["profile_sync"]["rent_total"] == 550.5


def test_validate_fields_with_identity_document_place_of_birth():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "identity_document",
            "fields": {"place_of_birth": "Berlin"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["profile_sync"]["place_of_birth"] == "Berlin"


def test_validate_fields_with_identity_document_nationality_de_syncs_german_citizenship():
    response = client.post(
        "/validate-fields",
        json={
            "document_type": "identity_document",
            "fields": {"nationality": "DE"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["profile_sync"]["nationality"] == "DE"
    assert body["profile_sync"]["is_german_citizen"] is True
    assert body["profile_sync"]["residence_status"] == "Citizen"


def test_validate_fields_checks_the_iban_format_and_normalises_pension_number() -> None:
    response = client.post(
        "/validate-fields",
        json={"fields": {"iban": "DE89 3704 0044 0532 0130 001", "pension_insurance_no": "52 171060 S 060"}},
    )

    assert response.status_code == 422
    assert set(response.json()["validation_errors"]) == {"iban"}


def test_validate_fields_takes_a_made_up_iban() -> None:
    response = client.post("/validate-fields", json={"fields": {"iban": "de19 1919 1919 1029 3058 39"}})

    assert response.json()["validated_fields"] == {"iban": "DE19191919191029305839"}

    response = client.post("/validate-fields", json={"fields": {"pension_insurance_no": "52 171060 S 060"}})
    assert response.json()["validated_fields"] == {"pension_insurance_no": "52171060S060"}


def test_validate_fields_rejects_future_previous_benefits_end() -> None:
    response = client.post("/validate-fields", json={"fields": {"previous_benefits_end_date": "2999-01-01"}})

    assert response.status_code == 422


def test_validate_fields_lets_columns_without_a_rule_through() -> None:
    response = client.post("/validate-fields", json={"fields": {"rent_total": "650,00", "related_to_landlord": True}})

    assert response.json()["validated_fields"] == {"rent_total": 650.0, "related_to_landlord": True}


def test_validate_fields_lets_a_value_be_cleared() -> None:
    response = client.post("/validate-fields", json={"fields": {"iban": None}})

    assert response.status_code == 200
    assert response.json()["validated_fields"] == {"iban": None}


@pytest.mark.parametrize("raw", ["DEU", "D", "deutsch", "de"])
def test_validate_fields_with_identity_document_normalises_nationality(raw):
    response = client.post(
        "/validate-fields",
        json={"document_type": "identity_document", "fields": {"nationality": raw}},
    )
    assert response.status_code == 200
    assert response.json()["profile_sync"]["nationality"] == "DE"
