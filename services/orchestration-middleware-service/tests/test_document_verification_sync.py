import uuid
import decimal
import datetime
import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from src.db import get_db
from src.main import app
from src.models import (
    Users as DbUser,
    UserDocuments as DbDocument,
    DocumentStatusType,
)
from unittest.mock import patch
from tests.http_mocks import validate_fields_error_response, validate_fields_success_response

client = TestClient(app)

# ==========================================
# UNIT TESTS: utils.py Parsers & Normalizers
# ==========================================


# =================================================
# INTEGRATION TESTS: verify_document Endpoint Sync
# =================================================


@pytest.fixture
def mock_db():
    return MagicMock(spec=Session)


@pytest.fixture(autouse=True)
def override_dependencies(mock_db):
    def override_get_current_user():
        return AuthUser(
            user_id="test-auth-id",
            user_name="test_user",
            session_id="test-session-id",
            is_authenticated=True,
        )

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[require_authenticated_user] = override_get_current_user
    yield
    app.dependency_overrides.clear()


@patch("requests.post")
def test_verify_document_syncs_mapped_keys_and_coerces_types(mock_post, mock_db):
    """
    Tests that:
    1. Document keys are translated to DB columns (given_names -> first_name, monthly_total_rent -> rent_total).
    2. Raw OCR inputs are batch validated via the Validation Engine.
    3. Safe conversions are resolved before database saving.
    """
    document_id = uuid.uuid4()

    # Setup mock user
    mock_user = MagicMock(spec=DbUser)
    mock_user.first_name = None
    mock_user.last_name = None
    mock_user.date_of_birth = None
    mock_user.nationality = None
    mock_user.rent_total = None
    mock_user.rent_total = None
    mock_user.living_area = None
    mock_user.identification_numbers = None
    mock_user.legal_gender = "original_unmodified"
    mock_user.street = None
    mock_user.house_number = None
    mock_user.zip_code = None
    mock_user.city = None
    mock_user.state = None

    # Setup mock document (identity_document type)
    mock_doc = MagicMock(spec=DbDocument)
    mock_doc.document_id = document_id
    mock_doc.document_type = "id_card"
    mock_doc.raw_data = {
        "given_names": "Helmut",
        "last_name": "Klar",
        "date_of_birth": "01.05.1959",
        "nationality": "DEUTSCH",
        "document_id": "XYZ123",
        "street": "Hauptstraße",
        "house_number": "12A",
        "zip_code": "12345",
        "city": "Berlin",
        "state": "Berlin",
    }

    def db_query_side_effect(model):
        query_mock = MagicMock()
        if model is DbDocument:
            query_mock.filter.return_value.first.return_value = mock_doc
        elif model is DbUser:
            query_mock.filter.return_value.first.return_value = mock_user
        return query_mock

    mock_db.query.side_effect = db_query_side_effect

    # Mock Validation Engine Batch Validation HTTP response
    mock_resp = validate_fields_success_response(
        validated_fields={
            "given_names": "Helmut",
            "last_name": "Klar",
            "date_of_birth": "1959-05-01",
            "nationality": "DEU",
            "document_id": "XYZ123",
        },
        profile_sync={
            "first_name": "Helmut",
            "last_name": "Klar",
            "date_of_birth": "1959-05-01",
            "nationality": "DE",
            "identification_numbers": "XYZ123",
        },
    )
    mock_post.return_value = mock_resp

    payload = {
        "corrected_data": {
            "given_names": "Helmut",
            "last_name": "Klar",
            "date_of_birth": "01.05.1959",
            "nationality": "DEUTSCH",
            "document_id": "XYZ123",
            "legal_gender": "UnrecognisedGenderRawString",
            "street": "Hauptstraße",
            "house_number": "12A",
            "zip_code": "12345",
            "city": "Berlin",
            "state": "Berlin",
        },
        "verified_fields": [
            "given_names",
            "last_name",
            "date_of_birth",
            "nationality",
            "document_id",
        ],
        "document_type": "id_card",
    }

    response = client.post(f"/api/v1/documents/{document_id}/verify", json=payload)

    assert response.status_code == 200

    # Assert key mapping and batch validations are persisted properly
    assert mock_user.first_name == "Helmut"
    assert mock_user.last_name == "Klar"
    assert mock_user.date_of_birth == datetime.date(1959, 5, 1)
    assert mock_user.nationality == "DE"
    assert mock_user.identification_numbers == "XYZ123"
    assert mock_user.street is None

    assert mock_doc.status == DocumentStatusType.VERIFIED
    assert mock_db.commit.call_count == 1


@patch("requests.post")
def test_verify_document_safety_gates(mock_post, mock_db):
    """
    Tests that writing to unauthorized fields (e.g. 'id' or 'authentik_id')
    via corrected_data does not sync to the user profile when only schema fields are verified.
    """
    document_id = uuid.uuid4()

    mock_user = MagicMock(spec=DbUser)
    mock_user.id = uuid.UUID("11111111-1111-1111-1111-111111111111")
    mock_user.authentik_id = "auth-id-original"

    mock_doc = MagicMock(spec=DbDocument)
    mock_doc.document_id = document_id
    mock_doc.document_type = "id_card"
    mock_doc.raw_data = {
        "id": "99999999-9999-9999-9999-999999999999",
        "authentik_id": "hacked-auth-id",
        "first_name": "Helmut",
    }

    def db_query_side_effect(model):
        query_mock = MagicMock()
        if model is DbDocument:
            query_mock.filter.return_value.first.return_value = mock_doc
        elif model is DbUser:
            query_mock.filter.return_value.first.return_value = mock_user
        return query_mock

    mock_db.query.side_effect = db_query_side_effect

    # Mock Validation Engine Response
    mock_post.return_value = validate_fields_success_response(
        profile_sync={"first_name": "Helmut"},
    )

    payload = {
        "corrected_data": {
            "id": "99999999-9999-9999-9999-999999999999",
            "authentik_id": "hacked-auth-id",
            "first_name": "Helmut",
        },
        "verified_fields": ["given_names"],
        "document_type": "id_card",
    }

    response = client.post(f"/api/v1/documents/{document_id}/verify", json=payload)

    assert response.status_code == 200

    # First name is allowed, should be updated
    assert mock_user.first_name == "Helmut"

    # Safety fields must NOT be modified
    assert mock_user.id == uuid.UUID("11111111-1111-1111-1111-111111111111")
    assert mock_user.authentik_id == "auth-id-original"


# ==================================================
# UNIT TESTS: mappers.py Validation Engine Casing Mapping
# ==================================================


@patch("requests.post")
def test_verify_document_extracts_and_verifies_address(mock_post, mock_db):
    """
    Tests that:
    1. A verified field "address" is parsed into street, house_number, zip_code, and city.
    2. These subfields are sent to validation-engine for validation.
    3. The database User record is updated with these individual fields.
    4. The Berlin district is correctly synced.
    """
    document_id = uuid.uuid4()

    # Setup mock user
    mock_user = MagicMock(spec=DbUser)
    mock_user.street = None
    mock_user.house_number = None
    mock_user.zip_code = None
    mock_user.city = None
    mock_user.district = None

    # Setup mock document
    mock_doc = MagicMock(spec=DbDocument)
    mock_doc.document_id = document_id
    mock_doc.document_type = "id_card"
    mock_doc.raw_data = {"address": "Hauptstraße 12, 10115 Berlin"}

    def db_query_side_effect(model):
        query_mock = MagicMock()
        if model is DbDocument:
            query_mock.filter.return_value.first.return_value = mock_doc
        elif model is DbUser:
            query_mock.filter.return_value.first.return_value = mock_user
        return query_mock

    mock_db.query.side_effect = db_query_side_effect

    # Mock Validation Engine Batch Validation response
    mock_post.return_value = validate_fields_success_response(
        validated_fields={"address": "Hauptstraße 12, 10115 Berlin"},
        profile_sync={
            "street": "Hauptstraße",
            "house_number": "12",
            "zip_code": "10115",
            "city": "Berlin",
        },
    )

    payload = {
        "corrected_data": {
            "address": "Hauptstraße 12, 10115 Berlin",
        },
        "verified_fields": ["address"],
        "document_type": "id_card",
    }

    response = client.post(f"/api/v1/documents/{document_id}/verify", json=payload)

    assert response.status_code == 200

    # Assert Validation Engine is called with individual parsed fields
    mock_post.assert_called()
    validation_engine_call = next(call for call in mock_post.call_args_list if "validate-fields" in call.args[0])
    called_json = validation_engine_call.kwargs["json"]
    assert "fields" in called_json
    assert called_json["fields"] == {"address": "Hauptstraße 12, 10115 Berlin"}
    assert called_json["document_type"] == "identity_document"

    # Assert user record is updated
    assert mock_user.street == "Hauptstraße"
    assert mock_user.house_number == "12"
    assert mock_user.zip_code == "10115"
    assert mock_user.city == "Berlin"
    # District should be resolved to "Mitte" since PLZ 10115 maps to Mitte
    assert mock_user.district == "Mitte"

    assert mock_doc.status == DocumentStatusType.VERIFIED
    assert mock_db.commit.call_count == 1


@patch("requests.post")
def test_verify_document_custom_field_mappings(mock_post, mock_db):
    """
    Tests that "monthly_total_rent" maps to rent_total and is coerced on save.
    """
    document_id = uuid.uuid4()

    # Setup mock user
    mock_user = MagicMock(spec=DbUser)
    mock_user.rent_total = None
    mock_user.monthly_income = None

    # Setup mock document
    mock_doc = MagicMock(spec=DbDocument)
    mock_doc.document_id = document_id
    mock_doc.document_type = "rent"
    mock_doc.raw_data = {"monthly_total_rent": "550.50"}

    def db_query_side_effect(model):
        query_mock = MagicMock()
        if model is DbDocument:
            query_mock.filter.return_value.first.return_value = mock_doc
        elif model is DbUser:
            query_mock.filter.return_value.first.return_value = mock_user
        return query_mock

    mock_db.query.side_effect = db_query_side_effect

    # Mock Validation Engine Batch Validation response
    mock_post.return_value = validate_fields_success_response(
        validated_fields={"monthly_total_rent": 550.50},
        profile_sync={
            "rent_total": 550.50,
        },
    )

    payload = {
        "corrected_data": {"monthly_total_rent": "550.50"},
        "verified_fields": ["monthly_total_rent"],
        "document_type": "rent",
    }

    response = client.post(f"/api/v1/documents/{document_id}/verify", json=payload)

    assert response.status_code == 200

    # Assert Validation Engine is called with mapped fields
    mock_post.assert_called()
    validation_engine_call = next(call for call in mock_post.call_args_list if "validate-fields" in call.args[0])
    called_json = validation_engine_call.kwargs["json"]
    assert "fields" in called_json
    assert called_json["fields"] == {"monthly_total_rent": "550.50"}
    assert called_json["document_type"] == "rental_contract"

    assert mock_user.rent_total == decimal.Decimal("550.50")

    assert mock_doc.status == DocumentStatusType.VERIFIED
    assert mock_db.commit.call_count == 1


@patch("requests.post")
def test_verify_id_card_rejects_gender_field_via_document_schema(mock_post, mock_db):
    document_id = uuid.uuid4()
    mock_user = MagicMock(spec=DbUser)
    mock_doc = MagicMock(spec=DbDocument)
    mock_doc.document_id = document_id
    mock_doc.document_type = "id_card"
    mock_doc.raw_data = {"given_names": "Helmut", "gender": ">"}

    def db_query_side_effect(model):
        query_mock = MagicMock()
        if model is DbDocument:
            query_mock.filter.return_value.first.return_value = mock_doc
        elif model is DbUser:
            query_mock.filter.return_value.first.return_value = mock_user
        return query_mock

    mock_db.query.side_effect = db_query_side_effect

    mock_post.return_value = validate_fields_error_response(
        {"gender": [{"field_path": "gender", "message": "Extra inputs are not permitted", "type": "extra_forbidden"}]}
    )

    payload = {
        "corrected_data": {"given_names": "Helmut", "gender": ">"},
        "verified_fields": ["given_names", "gender"],
        "document_type": "id_card",
    }

    response = client.post(f"/api/v1/documents/{document_id}/verify", json=payload)

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["message"] == "Validation failed"
    assert "gender" in detail["errors"]
    mock_post.assert_called_once()


@patch("requests.post")
def test_verify_registration_rejects_unknown_gender_field(mock_post, mock_db):
    document_id = uuid.uuid4()
    mock_user = MagicMock(spec=DbUser)
    mock_doc = MagicMock(spec=DbDocument)
    mock_doc.document_id = document_id
    mock_doc.document_type = "registration"
    mock_doc.raw_data = {"given_names": "Helmut", "gender": ">"}

    def db_query_side_effect(model):
        query_mock = MagicMock()
        if model is DbDocument:
            query_mock.filter.return_value.first.return_value = mock_doc
        elif model is DbUser:
            query_mock.filter.return_value.first.return_value = mock_user
        return query_mock

    mock_db.query.side_effect = db_query_side_effect

    mock_post.return_value = validate_fields_error_response(
        {"gender": [{"field_path": "gender", "message": "Extra inputs are not permitted", "type": "extra_forbidden"}]}
    )

    payload = {
        "corrected_data": {"given_names": "Helmut", "gender": ">"},
        "verified_fields": ["given_names", "gender"],
        "document_type": "registration",
    }

    response = client.post(f"/api/v1/documents/{document_id}/verify", json=payload)

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["message"] == "Validation failed"
    assert "gender" in detail["errors"]
