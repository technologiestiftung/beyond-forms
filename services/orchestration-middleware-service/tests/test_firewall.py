import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import requests
from src.main import app
from src.db import get_db
from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from src.services.user_service import UserService, get_user_service

client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_db():
    def override_get_current_user():
        return AuthUser(user_id="test-id", user_name="12345678", session_id="sid", is_authenticated=True)

    mock_db = MagicMock()
    mock_user_service = MagicMock(spec=UserService)
    mock_user_service.get_internal_user_id.return_value = "internal-uuid"

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[require_authenticated_user] = override_get_current_user
    app.dependency_overrides[get_user_service] = lambda: mock_user_service
    yield mock_db
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def write_profile_payload():
    with (
        patch("src.routes.user.write_profile_payload") as write,
        patch("src.routes.user.profile_tree", return_value={}),
        patch("src.routes.user.evaluation_payload", return_value={}),
        patch("src.routes.user.evaluate", return_value={}),
    ):
        yield write


def _response(status_code, body=None):
    response = MagicMock(status_code=status_code)
    response.json.return_value = body or {}
    if status_code >= 400:
        response.raise_for_status.side_effect = requests.exceptions.HTTPError(response=response)
    return response


# The profile route calls the validation engine twice: /validate-fields before storing,
# /validate-form after. Each failure must map to the same gateway error at either call.
CALLS_BEFORE_FAILURE = pytest.mark.parametrize("calls_before", [[], [_response(200)]], ids=["precheck", "validate_form"])


@CALLS_BEFORE_FAILURE
@pytest.mark.parametrize("status_code", [401, 403])
def test_update_profile_maps_upstream_auth_failure_to_502(calls_before, status_code):
    with patch("requests.post", side_effect=[*calls_before, _response(status_code)]):
        response = client.post("/profile", json={"first_name": "Sandor"})

    assert response.status_code == 502
    assert response.json()["detail"] == "Upstream service authentication failure."


@CALLS_BEFORE_FAILURE
def test_update_profile_maps_upstream_500_to_502(calls_before):
    with patch("requests.post", side_effect=[*calls_before, _response(500)]):
        response = client.post("/profile", json={"first_name": "S"})

    assert response.status_code == 502
    assert response.json()["detail"] == "Upstream service returned an error."


@CALLS_BEFORE_FAILURE
def test_update_profile_maps_timeout_to_504(calls_before):
    with patch("requests.post", side_effect=[*calls_before, requests.exceptions.Timeout("Connection timed out")]):
        response = client.post("/profile", json={"first_name": "S"})

    assert response.status_code == 504
    assert "Gateway Timeout" in response.json()["detail"]


def test_update_profile_rejects_invalid_values_without_storing_them(mock_db, write_profile_payload):
    rejected = _response(
        422,
        {
            "detail": "Validation failed",
            "validation_errors": {
                "iban": [{"field_path": "iban", "message": "Invalid IBAN", "type": "iban_invalid_checksum"}]
            },
        },
    )
    with patch("requests.post", side_effect=[rejected]):
        response = client.post("/profile", json={"iban": "DE89370400440532013001"})

    assert response.status_code == 422
    assert "iban" in response.json()["validation_errors"]
    write_profile_payload.assert_not_called()
    mock_db.commit.assert_not_called()


def test_update_profile_returns_an_incomplete_form_as_draft(mock_db):
    incomplete = _response(
        422,
        {"validation_errors": [{"field_path": "first_name", "message": "Field required", "type": "missing"}]},
    )
    with patch("requests.post", side_effect=[_response(200), incomplete]):
        response = client.post("/profile", json={"first_name": "Sandor"})

    assert response.status_code == 200
    assert response.json()["validation_status"] == "draft"
    assert response.json()["rules_warnings"]
    mock_db.commit.assert_called_once()
