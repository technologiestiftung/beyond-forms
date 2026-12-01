import typing

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from app.domain.forms import BasicIncomeForElderlyAndDisabledForm, FormSection
from app.domain.profile import AssociatedPersonProfile, Profile, ProfileBase
from src.app.main import app

client = TestClient(app)

FORM_TYPE = "antrag_grundsicherung_im_alter"
# answered so far, hydrated as the middleware sends it
PROFILE = {
    "first_name": "Helmut",
    "last_name": "Klar",
    "date_of_birth": "1955-03-14",
    "marital_status": "Single",
    "is_german_citizen": True,
    "zip_code": "10820",
    "accomodation_type": "Rental Apartment",
    "income": {"Pension": 650.0},
    "partner": None,
}


def missing(form_content: dict) -> list[str]:
    response = client.post("/missing-fields", json={"form_type": FORM_TYPE, "form_content": form_content})
    assert response.status_code == 200, response.json()
    return response.json()["missing_fields"]


def validate_so_far(form_content: dict):
    return client.post(
        "/validate-form",
        params={"validate_entire_form": False},
        json={"form_type": FORM_TYPE, "form_content": form_content},
    )


def test_a_partial_profile_validates_with_its_gaps_listed() -> None:
    response = validate_so_far(PROFILE)

    assert response.status_code == 200, response.json()
    assert response.json()["validation_type"] == "partial"
    assert "housing -> accommodation -> landlord_address" in response.json()["missing_fields"]


def test_a_partial_profile_reports_an_invalid_answer() -> None:
    response = validate_so_far({**PROFILE, "zip_code": "1082"})

    assert response.status_code == 422
    assert [error["field_path"] for error in response.json()["validation_errors"]] == ["residence -> zip_code"]


def test_partnered_applicant_is_asked_about_the_partner_field_by_field() -> None:
    fields = missing({**PROFILE, "marital_status": "Married", "partner": {}})

    assert {
        "personal_details -> partner -> last_name",
        "personal_details -> partner -> date_of_birth",
        "work_capacity -> partner -> insurance -> health_insurance_status",
        "income -> partner -> has_no_income",
    } <= set(fields)


def test_single_applicant_is_not_asked_about_a_partner() -> None:
    assert not any("partner" in field for field in missing(PROFILE))


def test_a_follow_up_is_reported_at_its_field_once_its_question_is_answered() -> None:
    field = "personal_details -> applicant -> previous_benefits -> previous_benefits_authority"

    assert field not in missing(PROFILE)
    assert field in missing({**PROFILE, "has_received_previous_benefits": True})


def test_follow_ups_do_not_apply_to_unanswered_questions() -> None:
    fields = missing({})

    assert "personal_details -> applicant -> last_name" in fields
    assert not any(
        field.endswith(("married_since", "nationality", "rent_arrears_period", "former_spouse_name"))
        for field in fields
    )
    assert not any("partner" in field for field in fields)


@pytest.mark.parametrize(
    ("answers", "unlocked"),
    [
        ({"marital_status": "Divorced"}, "former_spouse -> divorce_court"),
        ({"is_german_citizen": False}, "residence_permit -> applicant -> residence_document_kind"),
        ({"accomodation_type": "Own Home"}, "real_estate -> property_market_value"),
        ({"rent_arrears_amount": 120}, "rent_debts -> rent_debt_reason"),
    ],
)
def test_annex_questions_belong_to_the_form_once_unlocked(answers: dict, unlocked: str) -> None:
    assert unlocked not in missing(PROFILE)
    assert unlocked in missing({**PROFILE, **answers})


def test_every_pending_claim_row_needs_date_kind_and_office() -> None:
    income = {"has_no_income": False, "has_applied_for_benefits_awaiting_decision": True}
    income["are_one_time_payments_expected"] = False

    assert "income -> pending_benefit_claims" in missing({**PROFILE, **income})
    fields = missing({**PROFILE, **income, "pending_benefit_claims": [{"benefit_type": "Wohngeld"}]})
    assert "income -> pending_benefit_claims" not in fields
    assert {
        "income -> applicant -> pending_benefit_claims -> 0 -> event_date",
        "income -> applicant -> pending_benefit_claims -> 0 -> office_reference",
    } <= set(fields)


def test_an_asset_amount_from_either_person_satisfies_the_line() -> None:
    answered = {
        **PROFILE,
        **dict.fromkeys(
            [
                "has_savings_and_cash",
                "has_valuables",
                "has_motor_vehicle",
                "has_real_estate",
                "has_subsidised_private_pension",
                "has_transfer_contract_claims",
                "has_other_assets",
                "gave_away_assets_last_10_years",
                "further_gifted_assets",
            ],
            False,
        ),
        "has_securities": True,
        "marital_status": "Married",
    }

    assert "assets -> assets.Securities" not in missing({**answered, "partner": {"assets": {"Securities": 1200}}})
    assert "assets -> assets.Securities" in missing({**answered, "partner": {}})


def _unwrap(annotation):
    args = [arg for arg in typing.get_args(annotation) if arg is not type(None)]
    return args[0] if typing.get_origin(annotation) is typing.Union and len(args) == 1 else annotation


def _column_fields(section: type[FormSection], profile: type[ProfileBase] = Profile):
    """Each field with the profile model its column belongs to: a partner's is an associated person's."""
    for name, field in section.model_fields.items():
        annotation = _unwrap(field.rebuild_annotation())
        inner = _unwrap(typing.get_args(annotation)[0]) if typing.get_origin(annotation) is list else annotation
        if isinstance(inner, type) and issubclass(inner, FormSection):
            yield from _column_fields(inner, AssociatedPersonProfile if name == "partner" else profile)
        else:
            yield section.__name__, name, annotation, profile


def _rule(annotation) -> dict:
    return TypeAdapter(annotation).json_schema()


def test_every_section_field_types_its_column_like_the_profile() -> None:
    """A form never accepts a value the write check rejects, or the other way round."""
    mismatches = [
        f"{section}.{name}"
        for section, name, annotation, profile in _column_fields(BasicIncomeForElderlyAndDisabledForm)
        if name in profile.model_fields
        and _rule(annotation) != _rule(_unwrap(profile.model_fields[name].rebuild_annotation()))
    ]

    assert mismatches == []


def test_the_partner_is_only_asked_what_a_person_can_store() -> None:
    unstorable = [
        f"{section}.{name}"
        for section, name, _, profile in _column_fields(BasicIncomeForElderlyAndDisabledForm)
        if profile is AssociatedPersonProfile
        and name in Profile.model_fields
        and name not in AssociatedPersonProfile.model_fields
    ]

    assert unstorable == []
