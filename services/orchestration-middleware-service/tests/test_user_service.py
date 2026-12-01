import decimal
import uuid
from unittest.mock import MagicMock, patch

import pytest
from src.models import (
    AssociatedPersons,
    AssociationType,
    IncomeEntries,
    IncomeType,
    Users,
    UsersUpdateWithRelations,
    UserDocuments,
    UploadedFiles,
    DocumentStatusType,
    UserApplications,
)
from src.services.user_service import (
    ProfileValuesRejected,
    UserService,
    check_profile_values,
    missing_fields,
    write_profile_payload,
)


def test_cleanup_missing_gcs_files():
    db = MagicMock()
    user_id = uuid.uuid4()
    file_id = uuid.uuid4()
    doc_id = uuid.uuid4()

    mock_doc = UserDocuments(
        document_id=doc_id,
        fk_user_id=user_id,
        fk_file_id=file_id,
        status=DocumentStatusType.VERIFIED,
    )
    mock_file = UploadedFiles(
        id=file_id,
        name="test.pdf",
        bucket_name="staging-bucket",
        object_name="missing_blob",
    )

    query_mock = db.query.return_value
    outerjoin_mock = query_mock.outerjoin.return_value
    filter_mock = outerjoin_mock.filter.return_value
    filter_mock.all.return_value = [(mock_doc, mock_file)]

    mock_client = MagicMock()
    mock_bucket = MagicMock()
    mock_client.bucket.return_value = mock_bucket
    mock_blob = MagicMock()
    mock_bucket.blob.return_value = mock_blob
    mock_blob.exists.return_value = False

    user_service = UserService(db, storage_client=mock_client)
    user_service.cleanup_missing_gcs_files(user_id)

    assert mock_doc.status == DocumentStatusType.FAILED
    assert mock_doc.user_error_code == "GCS_BLOB_MISSING"
    assert mock_doc.internal_error_log is not None
    assert "scrubbed by storage TTL policy" in mock_doc.internal_error_log
    db.commit.assert_called_once()


def test_get_or_create_user_application_reuses_matching_form_type():
    db = MagicMock()
    user_id = uuid.uuid4()
    existing = UserApplications(
        application_id=uuid.uuid4(),
        fk_user_id=user_id,
        form_type="antrag_wohngeld",
        status="in_progress",
        form_data={},
    )
    db.query.return_value.filter.return_value.first.return_value = existing

    _, application_id = UserService(db).get_or_create_user_application(user_id, "antrag_wohngeld")

    assert application_id == existing.application_id
    db.add.assert_not_called()


def test_get_or_create_user_application_creates_with_the_requested_form_type():
    db = MagicMock()
    user_id = uuid.uuid4()
    db.query.return_value.filter.return_value.first.return_value = None

    _, application_id = UserService(db).get_or_create_user_application(user_id, "antrag_grundsicherung_im_alter")

    db.add.assert_called_once()
    created = db.add.call_args.args[0]
    assert isinstance(created, UserApplications)
    assert created.fk_user_id == user_id
    assert created.form_type == "antrag_grundsicherung_im_alter"
    assert created.application_id == application_id
    db.flush.assert_called_once()


def test_an_applicant_income_write_keeps_the_partners_row_of_the_same_type():
    partner = AssociatedPersons(association_type=AssociationType.SPOUSE, sort_order=0)
    user = Users(
        associated_persons=[partner],
        income_entries=[
            IncomeEntries(income_type=IncomeType.OLD_AGE_PENSION, monthly_amount=decimal.Decimal("500")),
            IncomeEntries(
                income_type=IncomeType.OLD_AGE_PENSION,
                monthly_amount=decimal.Decimal("300"),
                awarding_office="DRV Bund",
                person=partner,
            ),
        ],
    )
    payload = UsersUpdateWithRelations.model_validate(
        {"income_entries": [{"income_type": "Old-Age Pension", "monthly_amount": 650}]}
    )

    write_profile_payload(MagicMock(), user, payload)

    rows = {(row.person is partner, row.monthly_amount, row.awarding_office) for row in user.income_entries}
    assert rows == {(False, 650, None), (True, 300, "DRV Bund")}


def _engine_answer(status_code, validation_errors=None):
    return MagicMock(status_code=status_code, json=MagicMock(return_value={"validation_errors": validation_errors}))


def test_missing_fields_is_none_for_a_form_the_engine_has_no_model_of():
    with patch("requests.post", return_value=_engine_answer(404)):
        assert missing_fields("antrag_wohngeld", {}) is None


def test_check_profile_values_names_the_person_whose_value_is_rejected():
    rejected = {"date_of_birth": [{"field_path": "date_of_birth", "message": "Date should be in the past"}]}
    with patch("requests.post", side_effect=[_engine_answer(200), _engine_answer(422, rejected)]) as post:
        with pytest.raises(ProfileValuesRejected) as raised:
            check_profile_values({"first_name": "Helmut"}, [{"date_of_birth": "2999-01-01"}])

    assert raised.value.body["validation_errors"] == {"associated_persons.0.date_of_birth": rejected["date_of_birth"]}
    assert [call.kwargs["json"] for call in post.call_args_list] == [
        {"fields": {"first_name": "Helmut"}},
        {"fields": {"date_of_birth": "2999-01-01"}},
    ]
