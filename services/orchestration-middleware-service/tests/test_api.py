import io
import uuid
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from beyondforms.auth import User as AuthUser, get_current_user, require_authenticated_user
from src.services.conversation_service import ConversationService, get_conversation_service
from src.db import get_db
from src.main import app

client = TestClient(app)


@pytest.fixture
def mock_db():
    mock = MagicMock(spec=Session)
    # no profile row unless a test provides one
    mock.get.return_value = None
    return mock


@pytest.fixture
def mock_conv_service():
    mock = MagicMock(spec=ConversationService)
    return mock


@pytest.fixture(autouse=True)
def override_dependencies(mock_db, mock_conv_service):
    def override_get_current_user():
        return AuthUser(
            user_id="test-auth-id",
            user_name="1234567890",
            session_id="test-session-id",
            is_authenticated=True,
        )

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[require_authenticated_user] = override_get_current_user
    app.dependency_overrides[get_conversation_service] = lambda: mock_conv_service
    yield
    app.dependency_overrides.clear()


# ── App-level routes ──────────────────────────────────────────────────


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_verify_auth_authenticated():
    response = client.get("/verify_auth")
    assert response.status_code == 200
    data = response.json()
    assert data["is_authenticated"] is True
    assert data["user_id"] == "test-auth-id"
    assert data["session_id"] == "test-session-id"


def test_verify_auth_unauthenticated():
    app.dependency_overrides[get_current_user] = lambda: None

    response = client.get("/verify_auth")
    assert response.status_code == 200
    data = response.json()
    assert data["is_authenticated"] is False


# ── User routes ────────────────────────────────────────────────────────


def test_get_profile_unauthenticated():
    async def raise_401():
        from fastapi import HTTPException

        raise HTTPException(status_code=401, detail="Missing authentication token")

    app.dependency_overrides[require_authenticated_user] = raise_401

    response = client.get("/profile")
    assert response.status_code == 401


def test_login_not_implemented():
    response = client.post("/login")
    assert response.status_code == 200


def test_register_not_implemented():
    response = client.post("/register")
    assert response.status_code == 200


# ── Files routes ───────────────────────────────────────────────────────


def test_list_files_unauthenticated():
    async def raise_401():
        from fastapi import HTTPException

        raise HTTPException(status_code=401, detail="Missing authentication token")

    app.dependency_overrides[require_authenticated_user] = raise_401

    response = client.get("/files")
    assert response.status_code == 401


def test_upload_invalid_file_type(mock_db, mock_conv_service):
    file = io.BytesIO(b"some content")
    response = client.post(
        "/upload",
        files={"file": ("test.txt", file, "text/plain")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 400
    assert "Invalid file type" in response.json()["detail"]


@patch("google.cloud.storage.Client")
def test_upload_file_too_large(mock_storage_client, mock_db, mock_conv_service):
    large_size = 50 * 1024 * 1024 + 1
    file = io.BytesIO(b"x" * large_size)

    response = client.post(
        "/upload",
        files={"file": ("test.png", file, "image/png")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 400
    assert "File too large" in response.json()["detail"]


@patch("google.cloud.storage.Client")
def test_upload_gcs_failure(mock_storage_client, mock_db, mock_conv_service):
    import src.gcs

    src.gcs._gcs_client = None

    mock_storage_client.return_value.bucket.side_effect = Exception("GCS unavailable")

    file = io.BytesIO(b"test content")
    response = client.post(
        "/upload",
        files={"file": ("test.png", file, "image/png")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 500
    assert "GCS" in response.json()["detail"]


@patch("src.routes.files.publish_document_event")
@patch("google.cloud.storage.Client")
def test_upload_db_error_rollback(mock_storage_client, _mock_publish_event, mock_db):
    import src.gcs

    src.gcs._gcs_client = None

    mock_bucket = MagicMock()
    mock_blob = MagicMock()
    mock_storage_client.return_value.bucket.return_value = mock_bucket
    mock_bucket.blob.return_value = mock_blob

    mock_db.commit.side_effect = Exception("DB commit failed")

    file = io.BytesIO(b"test content")
    response = client.post(
        "/upload",
        files={"file": ("test.png", file, "image/png")},
        data={"application_id": str(uuid.uuid4())},
    )

    assert response.status_code == 500
    mock_db.rollback.assert_called()


def test_download_not_implemented():
    response = client.get("/download", params={"file_uri": "gs://bucket/file.pdf"})
    assert response.status_code == 200


def test_llm_health_check():
    response = client.get("/llm/health")
    assert response.status_code == 200
    assert response.json() == {"status": "LLM healthy"}


def test_list_conversations(mock_conv_service):
    """Test listing all conversations for the current user."""
    user_id = uuid.uuid4()

    conv1 = MagicMock()
    conv1.id = uuid.uuid4()
    conv1.user_id = user_id
    conv1.status.value = "in_progress"
    conv1.created_at = MagicMock()
    conv1.created_at.isoformat.return_value = "2024-01-01T00:00:00"
    conv1.updated_at = MagicMock()
    conv1.updated_at.isoformat.return_value = "2024-01-02T00:00:00"

    mock_conv_service.get_user_conversations.return_value = [conv1]

    response = client.get("/conversations")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "in_progress"


def test_get_conversation_messages(mock_conv_service):
    """Test getting messages for a specific conversation."""
    conversation_id = uuid.uuid4()

    msg1 = MagicMock()
    msg1.id = uuid.uuid4()
    msg1.message_role.value = "user"
    msg1.content = "Hello"
    msg1.message_metadata = {}
    msg1.created_at = MagicMock()
    msg1.created_at.isoformat.return_value = "2024-01-01T00:00:00"

    mock_conv_service.get_conversation_messages.return_value = [msg1]

    response = client.get(f"/conversations/{conversation_id}/messages")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["message_role"] == "user"
    assert data[0]["content"] == "Hello"


def test_close_conversation(mock_conv_service):
    """Test closing a conversation."""
    user_id = uuid.uuid4()
    conversation_id = uuid.uuid4()

    closed_conv = MagicMock()
    closed_conv.id = conversation_id
    closed_conv.user_id = user_id
    closed_conv.status.value = "closed"
    closed_conv.created_at = MagicMock()
    closed_conv.created_at.isoformat.return_value = "2024-01-01T00:00:00"
    closed_conv.updated_at = MagicMock()
    closed_conv.updated_at.isoformat.return_value = "2024-01-02T00:00:00"

    mock_conv_service.close_conversation.return_value = closed_conv

    response = client.post(f"/conversations/{conversation_id}/close")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "closed"


def test_delete_conversation(mock_conv_service):
    """Test deleting a conversation."""
    conversation_id = uuid.uuid4()

    response = client.delete(f"/conversations/{conversation_id}")

    assert response.status_code == 200
    data = response.json()
    assert data == {"message": "Conversation deleted"}
    mock_conv_service.delete_conversation.assert_called_once_with(conversation_id)
