import datetime
from typing import Any, Optional, Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveInt,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError
from pydantic_extra_types.iban import IBAN

from beyondforms.db_schema.enums import (
    AccomodationType,
    AssetType,
    AsylumStatusType,
    CareLevelType,
    DisabilityMerkzeichenType,
    DisplacedStatusType,
    EmploymentPermissionType,
    HealthInsuranceStatusType,
    MainTenantRelationshipType,
    MaintenanceProceedingsKind,
    MaintenanceTitleKind,
    MaintenanceWaiverKind,
    MaritalStatusType,
    RentDebtAssumptionStatus,
    RentDebtLandlordAction,
    ResidenceDocumentKind,
    SocialSecurityTypeType,
    SubletStatusType,
    TenancyStatusType,
    TravelDocumentKind,
)

from app.domain.field_types import (
    Bic,
    CoercedCountry,
    CoercedDate,
    CoercedDecimal,
    CoercedGender,
    CoercedMaritalStatus,
    CoercedPastDate,
    GermanLicensePlate,
    GermanZipCode,
    Money,
    NonEmptyString,
    PensionInsuranceNumber,
    Percentage,
)
from app.domain.registry import register_form


class FormSection(BaseModel):
    """A part of a form, read from the form's flat answers. A field that is itself a section gets the
    same answers. A follow-up's field validator checks the answers declared before it."""

    model_config = ConfigDict(validate_default=True)

    @model_validator(mode="before")
    @classmethod
    def pass_answers_to_subsections(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        subsections = {
            name: data
            for name, field in cls.model_fields.items()
            if isinstance(field.annotation, type) and issubclass(field.annotation, FormSection)
        }
        return {**data, **subsections}


class Form(FormSection):
    """Abstract class of whole form, registered by name; its fields are the form's sections."""


@register_form("parking_permit")
class ParkingPermitForm(FormSection):
    vehicle_license_plate: GermanLicensePlate
    permit_zone: Annotated[PositiveInt, Field(ge=1, le=104)]


ASSET_LINES = {
    AssetType.SAVINGS_AND_CASH: "has_savings_and_cash",
    AssetType.SECURITIES: "has_securities",
    AssetType.VALUABLES: "has_valuables",
    AssetType.MOTOR_VEHICLE: "has_motor_vehicle",
    AssetType.REAL_ESTATE: "has_real_estate",
    AssetType.SUBSIDISED_PRIVATE_PENSION: "has_subsidised_private_pension",
    AssetType.TRANSFER_CONTRACT_CLAIMS: "has_transfer_contract_claims",
    AssetType.OTHER_ASSETS: "has_other_assets",
}
VEHICLE = ("license_plate", "vehicle_year", "vehicle_make", "vehicle_holder")


class Citizenship(FormSection):
    is_german_citizen: bool
    nationality: Optional[CoercedCountry] = None

    @field_validator("nationality")
    @classmethod
    def nationality_required_unless_german(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("is_german_citizen") is False:
            raise PydanticCustomError("missing", "Field required")
        return value


class PreviousBenefits(FormSection):
    has_received_previous_benefits: bool
    previous_benefits_end_date: Optional[CoercedPastDate] = None
    previous_benefits_authority: Optional[NonEmptyString] = None
    previous_benefits_ref_no: Optional[NonEmptyString] = None

    @field_validator("previous_benefits_end_date", "previous_benefits_authority", "previous_benefits_ref_no")
    @classmethod
    def details_required_once_received(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_received_previous_benefits"):
            raise PydanticCustomError("missing", "Field required")
        return value


class Displacement(FormSection):
    displaced_status: DisplacedStatusType
    displaced_issued_on: Optional[CoercedPastDate] = None
    displaced_issued_by: Optional[NonEmptyString] = None

    @field_validator("displaced_issued_on", "displaced_issued_by")
    @classmethod
    def certificate_required_once_displaced(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("displaced_status") not in (None, DisplacedStatusType.NONE):
            raise PydanticCustomError("missing", "Field required")
        return value


class Person(FormSection):
    last_name: NonEmptyString
    birth_name: Optional[NonEmptyString] = None
    first_name: NonEmptyString
    legal_gender: CoercedGender
    date_of_birth: CoercedPastDate
    place_of_birth: NonEmptyString
    id_document_issuing_authority: NonEmptyString
    id_document_valid_until: CoercedDate
    has_guardian: bool
    has_custodian: bool
    citizenship: Citizenship
    previous_benefits: PreviousBenefits
    displacement: Displacement


class MaritalStatusSince(FormSection):
    marital_status: CoercedMaritalStatus
    married_since: Optional[CoercedPastDate] = None
    marital_status_since: Optional[CoercedPastDate] = None

    @field_validator("married_since")
    @classmethod
    def marriage_date_required_once_married(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("marital_status") in {
            MaritalStatusType.MARRIED,
            MaritalStatusType.REGISTERED_CIVIL_PARTNERSHIP,
        }:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("marital_status_since")
    @classmethod
    def marital_status_change_date_required_once_changed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("marital_status") in {
            MaritalStatusType.COHABITING,
            MaritalStatusType.PERMANENTLY_SEPARATED,
            MaritalStatusType.DIVORCED,
            MaritalStatusType.WIDOWED,
        }:
            raise PydanticCustomError("missing", "Field required")
        return value


class PersonalDetails(FormSection):
    applicant: Person
    marital: MaritalStatusSince
    partner: Optional[Person] = None


class Disability(FormSection):
    has_disability_id: bool
    disability_valid_until: Optional[CoercedDate] = None
    merkzeichen: Optional[DisabilityMerkzeichenType] = None
    disability_application_pending: Optional[bool] = None

    @field_validator("disability_valid_until", "merkzeichen")
    @classmethod
    def disability_id_details_required_once_held(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_disability_id"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("disability_application_pending")
    @classmethod
    def disability_application_required_without_id(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_disability_id") is False:
            raise PydanticCustomError("missing", "Field required")
        return value


class Insurance(FormSection):
    social_security_type: SocialSecurityTypeType
    health_insurance_provider: NonEmptyString
    health_insurance_status: HealthInsuranceStatusType
    pension_insurance_provider: Optional[NonEmptyString] = None
    pension_insurance_no: Optional[PensionInsuranceNumber] = None

    @field_validator("pension_insurance_provider", "pension_insurance_no")
    @classmethod
    def pension_details_required_once_insured(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("social_security_type") == SocialSecurityTypeType.PENSION_INSURANCE:
            raise PydanticCustomError("missing", "Field required")
        return value


class Care(FormSection):
    is_care_dependent: bool
    care_level: Optional[CareLevelType] = None

    @field_validator("care_level")
    @classmethod
    def care_level_required_once_dependent(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("is_care_dependent"):
            raise PydanticCustomError("missing", "Field required")
        return value


class EarningCapacity(FormSection):
    has_permanent_reduction_in_earning_capacity: bool
    reduced_work_capacity_is_permanent: Optional[bool] = None
    reduced_work_capacity_start_date: Optional[CoercedDate] = None
    reduced_work_capacity_end_date: Optional[CoercedDate] = None
    can_work_at_least_3h_daily: Optional[bool] = None
    reduced_work_capacity_reason: Optional[NonEmptyString] = None
    is_student_or_trainee: Optional[bool] = None
    education_or_study_subject: Optional[NonEmptyString] = None
    has_applied_for_sgb2_benefits: Optional[bool] = None
    employment_office_customer_number: Optional[NonEmptyString] = None

    @field_validator("reduced_work_capacity_is_permanent")
    @classmethod
    def permanence_required_once_reduced(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_permanent_reduction_in_earning_capacity"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("reduced_work_capacity_start_date", "reduced_work_capacity_end_date")
    @classmethod
    def reduction_period_required_unless_permanent(cls, value: Any, info: ValidationInfo) -> Any:
        if (
            value is None
            and info.data.get("has_permanent_reduction_in_earning_capacity")
            and info.data.get("reduced_work_capacity_is_permanent") is False
        ):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("can_work_at_least_3h_daily", "is_student_or_trainee", "has_applied_for_sgb2_benefits")
    @classmethod
    def work_questions_required_unless_assessed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_permanent_reduction_in_earning_capacity") is False:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("reduced_work_capacity_reason")
    @classmethod
    def reduction_reason_required_under_3h(cls, value: Any, info: ValidationInfo) -> Any:
        if (
            value is None
            and info.data.get("has_permanent_reduction_in_earning_capacity") is False
            and info.data.get("can_work_at_least_3h_daily") is False
        ):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("education_or_study_subject")
    @classmethod
    def subject_required_once_studying(cls, value: Any, info: ValidationInfo) -> Any:
        if (
            value is None
            and info.data.get("has_permanent_reduction_in_earning_capacity") is False
            and info.data.get("is_student_or_trainee")
        ):
            raise PydanticCustomError("missing", "Field required")
        return value


class ApplicantInpatientFacility(FormSection):
    has_inpatient_facility_accommodation: bool
    inpatient_facility_move_in_date: Optional[CoercedDate] = None
    inpatient_facility_assigned_until: Optional[CoercedDate] = None

    @field_validator("inpatient_facility_move_in_date", "inpatient_facility_assigned_until")
    @classmethod
    def facility_dates_required_once_accommodated(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_inpatient_facility_accommodation"):
            raise PydanticCustomError("missing", "Field required")
        return value


class PartnerInpatientFacility(FormSection):
    has_inpatient_facility_accommodation: bool
    inpatient_facility_assigned_from: Optional[CoercedDate] = None
    inpatient_facility_assigned_until: Optional[CoercedDate] = None

    @field_validator("inpatient_facility_assigned_from", "inpatient_facility_assigned_until")
    @classmethod
    def facility_dates_required_once_accommodated(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_inpatient_facility_accommodation"):
            raise PydanticCustomError("missing", "Field required")
        return value


class Employment(FormSection):
    is_currently_employed: Optional[bool] = None
    work_scope_and_type: Optional[NonEmptyString] = None
    employer_name: Optional[NonEmptyString] = None

    @field_validator("work_scope_and_type", "employer_name")
    @classmethod
    def job_required_once_employed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("is_currently_employed"):
            raise PydanticCustomError("missing", "Field required")
        return value


class PersonWorkCapacity(FormSection):
    disability: Disability
    insurance: Insurance
    care: Care
    earning_capacity: EarningCapacity


class ApplicantWorkCapacity(PersonWorkCapacity):
    inpatient_facility: ApplicantInpatientFacility
    employment: Employment


class PartnerWorkCapacity(PersonWorkCapacity):
    inpatient_facility: PartnerInpatientFacility


class WorkCapacity(FormSection):
    applicant: ApplicantWorkCapacity
    partner: Optional[PartnerWorkCapacity] = None


class BankDetails(FormSection):
    bank_name: NonEmptyString
    account_holder: NonEmptyString
    iban: IBAN
    bic: Optional[Bic] = None


class Residence(FormSection):
    street: NonEmptyString
    house_number: NonEmptyString
    zip_code: GermanZipCode
    city: NonEmptyString
    apartment_floor_location: NonEmptyString
    phone_number: Optional[NonEmptyString] = None
    resident_in_berlin_since: CoercedPastDate
    resident_in_district_since: CoercedPastDate
    previous_address: NonEmptyString


class Accommodation(FormSection):
    accomodation_type: AccomodationType
    tenancy_status: Optional[TenancyStatusType] = None
    landlord_name: Optional[NonEmptyString] = None
    landlord_address: Optional[NonEmptyString] = None
    main_tenant_name: Optional[NonEmptyString] = None
    main_tenant_relationship: Optional[MainTenantRelationshipType] = None
    rent_total: Optional[Money] = None
    hot_water_costs: Optional[Money] = None
    heating_costs: Optional[Money] = None
    cable_tv_costs: Optional[Money] = None
    rent_paid_until: Optional[CoercedDate] = None
    persons_in_household_count: Optional[PositiveInt] = None
    tenancy_terminated_on: Optional[CoercedDate] = None
    free_housing_right_holder: Optional[NonEmptyString] = None

    @field_validator(
        "tenancy_status",
        "landlord_name",
        "landlord_address",
        "rent_total",
        "hot_water_costs",
        "heating_costs",
        "cable_tv_costs",
        "rent_paid_until",
        "persons_in_household_count",
    )
    @classmethod
    def tenancy_required_once_rented(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("accomodation_type") == AccomodationType.RENTAL_APARTMENT:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("main_tenant_name", "main_tenant_relationship")
    @classmethod
    def main_tenant_required_once_subtenant(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("tenancy_status") == TenancyStatusType.SUBTENANT:
            raise PydanticCustomError("missing", "Field required")
        return value


class RentArrears(FormSection):
    rent_arrears_amount: Optional[Money] = None
    rent_arrears_period: Optional[NonEmptyString] = None

    @field_validator("rent_arrears_period")
    @classmethod
    def arrears_period_required_once_owed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and (info.data.get("rent_arrears_amount") or 0) > 0:
            raise PydanticCustomError("missing", "Field required")
        return value


class Subletting(FormSection):
    sublet_status: SubletStatusType
    sublet_room_count: Optional[NonNegativeInt] = None
    sublet_rent_income: Optional[Money] = None
    furnished_sublet_room_count: Optional[NonNegativeInt] = None
    furnished_sublet_rent_income: Optional[Money] = None
    sublet_unrentable_reason: Optional[NonEmptyString] = None

    @field_validator("sublet_room_count", "sublet_rent_income")
    @classmethod
    def sublet_details_required_once_sublet(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("sublet_status") == SubletStatusType.SUBLET:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("sublet_unrentable_reason")
    @classmethod
    def unrentable_reason_required_unless_sublettable(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("sublet_status") == SubletStatusType.CANNOT_BE_SUBLET:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("furnished_sublet_rent_income")
    @classmethod
    def furnished_income_required_once_sublet(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and (info.data.get("furnished_sublet_room_count") or 0) > 0:
            raise PydanticCustomError("missing", "Field required")
        return value


class InpatientLastResidence(FormSection):
    has_inpatient_facility_accommodation: Optional[bool] = None
    inpatient_facility_last_residence: Optional[NonEmptyString] = None

    @field_validator("inpatient_facility_last_residence")
    @classmethod
    def last_residence_required_once_accommodated(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_inpatient_facility_accommodation"):
            raise PydanticCustomError("missing", "Field required")
        return value


class Housing(FormSection):
    accommodation: Accommodation
    number_of_rooms: PositiveInt
    living_area: CoercedDecimal
    receives_housing_benefit: bool
    heating_type: NonEmptyString
    rent_arrears: RentArrears
    subletting: Subletting
    inpatient_facility: InpatientLastResidence
    partner: Optional[InpatientLastResidence] = None


class PersonMaintenance(FormSection):
    has_child_with_substantial_income: bool
    have_parents_substantial_joint_income: bool


class Maintenance(FormSection):
    applicant: PersonMaintenance
    partner: Optional[PersonMaintenance] = None


class PendingBenefitClaim(FormSection):
    event_date: CoercedDate
    benefit_type: NonEmptyString
    office_reference: NonEmptyString


class ExpectedOneTimePayment(FormSection):
    benefit_type: NonEmptyString
    event_date: CoercedDate
    amount: Money


class PersonIncome(FormSection):
    has_no_income: bool
    income: dict[str, Optional[Money]] = {}
    pending_benefit_claims: list[PendingBenefitClaim] = []
    expected_one_time_payments: list[ExpectedOneTimePayment] = []

    @field_validator("income")
    @classmethod
    def income_required_unless_none(cls, income: dict, info: ValidationInfo) -> dict:
        if info.data.get("has_no_income") is False and all(amount is None for amount in income.values()):
            raise PydanticCustomError("missing", "Field required")
        return income


class ApplicantIncome(PersonIncome):
    has_applied_for_benefits_awaiting_decision: bool
    are_one_time_payments_expected: bool


class Income(FormSection):
    applicant: ApplicantIncome
    partner: Optional[PersonIncome] = None

    @model_validator(mode="after")
    def rows_once_announced(self) -> "Income":
        people = [self.applicant, *([self.partner] if self.partner else [])]
        needed = []
        if self.applicant.has_applied_for_benefits_awaiting_decision and not any(
            person.pending_benefit_claims for person in people
        ):
            needed.append("pending_benefit_claims")
        if self.applicant.are_one_time_payments_expected and not any(
            person.expected_one_time_payments for person in people
        ):
            needed.append("expected_one_time_payments")
        if needed:
            raise PydanticCustomError("missing", "Field required", {"fields": needed})
        return self


class PersonDeductions(FormSection):
    expenses: dict[str, Optional[Money]] = {}
    expense_notes: dict[str, Optional[str]] = {}
    commute_distance_km: Optional[CoercedDecimal] = None

    @model_validator(mode="after")
    def note_on_other_commute(self) -> "PersonDeductions":
        if self.expenses.get("Commute Other") is not None and not self.expense_notes.get("Commute Other"):
            raise PydanticCustomError("missing", "Field required", {"fields": ["expense_notes.Commute Other"]})
        return self


class Deductions(FormSection):
    applicant: PersonDeductions
    partner: Optional[PersonDeductions] = None


class PartnerAssets(FormSection):
    assets: dict[str, Optional[Money]] = {}


class Assets(FormSection):
    has_savings_and_cash: bool
    has_securities: bool
    has_valuables: bool
    has_motor_vehicle: bool
    has_real_estate: bool
    has_subsidised_private_pension: bool
    has_transfer_contract_claims: bool
    has_other_assets: bool
    gave_away_assets_last_10_years: bool
    further_gifted_assets: bool
    assets: dict[str, Optional[Money]] = {}
    asset_descriptions: dict[str, Optional[str]] = {}
    license_plate: Optional[NonEmptyString] = None
    vehicle_year: Optional[NonEmptyString] = None
    vehicle_make: Optional[NonEmptyString] = None
    vehicle_holder: Optional[NonEmptyString] = None
    partner: Optional[PartnerAssets] = None

    def _amounts(self, line: str) -> list:
        return [self.assets.get(line), self.partner.assets.get(line) if self.partner else None]

    @model_validator(mode="after")
    def details_of_every_line_answered_yes(self) -> "Assets":
        """A line answered 'Yes' needs its amount from either person, plus the details the form asks."""
        needed = []
        for line, has_line in ASSET_LINES.items():
            amounts = self._amounts(line)
            if not (getattr(self, has_line) or any(amount is not None for amount in amounts)):
                continue
            if all(amount is None for amount in amounts):
                needed.append(f"assets.{line}")
            if line == AssetType.VALUABLES and not self.asset_descriptions.get(line):
                needed.append("asset_descriptions.Valuables")
            if line == AssetType.MOTOR_VEHICLE:
                needed += [name for name in VEHICLE if getattr(self, name) is None]
        if self.gave_away_assets_last_10_years:
            if all(amount is None for amount in self._amounts(AssetType.GIFTED_ASSETS)):
                needed.append("assets.Gifted Assets")
            if not self.asset_descriptions.get(AssetType.GIFTED_ASSETS):
                needed.append("asset_descriptions.Gifted Assets")
        if needed:
            raise PydanticCustomError("missing", "Field required", {"fields": needed})
        return self


class PartnerSocialSecurity(FormSection):
    social_security_type: Optional[SocialSecurityTypeType] = None


class OtherInformation(FormSection):
    social_security_type: Optional[SocialSecurityTypeType] = None
    partner: Optional[PartnerSocialSecurity] = None
    other_information: Optional[NonEmptyString] = None

    @field_validator("other_information")
    @classmethod
    def reason_required_without_social_security(cls, value: Any, info: ValidationInfo) -> Any:
        partner = info.data.get("partner")
        types = {info.data.get("social_security_type"), partner.social_security_type if partner else None}
        if value is None and SocialSecurityTypeType.NONE in types:
            raise PydanticCustomError("missing", "Field required")
        return value


class Pregnancy(FormSection):
    claims_pregnancy_additional_need: Optional[bool] = None
    expecting_mother_last_name: Optional[NonEmptyString] = None
    expecting_mother_first_name: Optional[NonEmptyString] = None
    expecting_mother_due_date: Optional[CoercedDate] = None

    @field_validator("expecting_mother_last_name", "expecting_mother_first_name", "expecting_mother_due_date")
    @classmethod
    def mother_required_once_claimed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("claims_pregnancy_additional_need"):
            raise PydanticCustomError("missing", "Field required")
        return value


class CostlyNutrition(FormSection):
    has_costly_medical_nutrition: Optional[bool] = None
    costly_nutrition_person_names: Optional[NonEmptyString] = None

    @field_validator("costly_nutrition_person_names")
    @classmethod
    def persons_required_once_claimed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_costly_medical_nutrition"):
            raise PydanticCustomError("missing", "Field required")
        return value


class AdditionalNeeds(FormSection):
    pregnancy: Pregnancy
    costly_nutrition: CostlyNutrition


class FormerSpouse(FormSection):
    marital_status: Optional[CoercedMaritalStatus] = None
    former_spouse_name: Optional[NonEmptyString] = None
    former_spouse_date_of_birth: Optional[CoercedPastDate] = None
    former_spouse_address: Optional[NonEmptyString] = None
    former_spouse_paid_pension_contributions: Optional[bool] = None
    former_spouse_pension_insurer: Optional[NonEmptyString] = None
    former_spouse_no_pension_contributions_reason: Optional[NonEmptyString] = None
    former_spouse_date_of_death: Optional[CoercedPastDate] = None
    divorce_date: Optional[CoercedPastDate] = None
    divorce_court: Optional[NonEmptyString] = None
    divorce_case_number: Optional[NonEmptyString] = None
    divorce_before_1977_fault: Optional[NonEmptyString] = None
    maintenance_ordered_by_court: Optional[bool] = None
    maintenance_order_court_and_case_number: Optional[NonEmptyString] = None
    maintenance_order_amount: Optional[Money] = None
    maintenance_payment_amount: Optional[Money] = None
    maintenance_last_payment: Optional[NonEmptyString] = None
    has_private_maintenance_agreement: Optional[bool] = None
    private_maintenance_agreement_lawyer: Optional[NonEmptyString] = None
    private_maintenance_agreement_amount_or_kind: Optional[NonEmptyString] = None
    has_maintenance_proceedings: Optional[bool] = None
    maintenance_proceedings_kind: Optional[MaintenanceProceedingsKind] = None
    has_waived_maintenance: Optional[bool] = None
    maintenance_waiver_kind: Optional[MaintenanceWaiverKind] = None

    @field_validator(
        "former_spouse_name",
        "former_spouse_date_of_birth",
        "former_spouse_address",
        "former_spouse_paid_pension_contributions",
        "maintenance_ordered_by_court",
        "maintenance_payment_amount",
        "has_private_maintenance_agreement",
        "has_maintenance_proceedings",
        "has_waived_maintenance",
    )
    @classmethod
    def former_spouse_required_once_separated(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("marital_status") in {
            MaritalStatusType.PERMANENTLY_SEPARATED,
            MaritalStatusType.DIVORCED,
        }:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("divorce_date", "divorce_court", "divorce_case_number")
    @classmethod
    def divorce_details_required_once_divorced(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("marital_status") == MaritalStatusType.DIVORCED:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("former_spouse_pension_insurer")
    @classmethod
    def insurer_required_once_contributions_paid(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("former_spouse_paid_pension_contributions") is True:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("former_spouse_no_pension_contributions_reason")
    @classmethod
    def reason_required_without_contributions(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("former_spouse_paid_pension_contributions") is False:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("divorce_before_1977_fault")
    @classmethod
    def fault_required_before_1977(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and (info.data.get("divorce_date") or datetime.date.max) < datetime.date(1977, 1, 1):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("maintenance_order_court_and_case_number", "maintenance_order_amount")
    @classmethod
    def order_details_required_once_ordered(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("maintenance_ordered_by_court"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("private_maintenance_agreement_amount_or_kind")
    @classmethod
    def agreement_details_required_once_agreed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_private_maintenance_agreement"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("maintenance_proceedings_kind")
    @classmethod
    def proceedings_kind_required_once_pending(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_maintenance_proceedings"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("maintenance_waiver_kind")
    @classmethod
    def waiver_kind_required_once_waived(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_waived_maintenance"):
            raise PydanticCustomError("missing", "Field required")
        return value


class Parents(FormSection):
    have_parents_substantial_joint_income: Optional[bool] = None
    father_name: Optional[NonEmptyString] = None
    father_address: Optional[NonEmptyString] = None
    father_occupation: Optional[NonEmptyString] = None
    father_employer: Optional[NonEmptyString] = None
    mother_name: Optional[NonEmptyString] = None
    mother_address: Optional[NonEmptyString] = None
    mother_occupation: Optional[NonEmptyString] = None
    mother_employer: Optional[NonEmptyString] = None
    paternity_established: Optional[bool] = None
    receives_parental_maintenance: Optional[bool] = None
    parental_maintenance_amount: Optional[Money] = None
    parental_maintenance_last_payment: Optional[NonEmptyString] = None
    parental_maintenance_set: Optional[bool] = None
    parental_maintenance_title_kind: Optional[MaintenanceTitleKind] = None
    parental_maintenance_authority: Optional[NonEmptyString] = None
    parental_maintenance_case_number: Optional[NonEmptyString] = None
    parental_maintenance_set_amount: Optional[Money] = None
    attends_school: Optional[bool] = None
    school_name: Optional[NonEmptyString] = None
    school_address: Optional[NonEmptyString] = None

    @field_validator(
        "father_name",
        "father_address",
        "mother_name",
        "mother_address",
        "receives_parental_maintenance",
        "parental_maintenance_set",
        "attends_school",
    )
    @classmethod
    def parents_required_once_liable(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("have_parents_substantial_joint_income"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("parental_maintenance_amount", "parental_maintenance_last_payment")
    @classmethod
    def maintenance_details_required_once_received(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("receives_parental_maintenance"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator(
        "parental_maintenance_title_kind",
        "parental_maintenance_authority",
        "parental_maintenance_case_number",
        "parental_maintenance_set_amount",
    )
    @classmethod
    def title_required_once_set(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("parental_maintenance_set"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("school_name", "school_address")
    @classmethod
    def school_required_once_attended(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("attends_school"):
            raise PydanticCustomError("missing", "Field required")
        return value


class ResidencePermit(FormSection):
    is_german_citizen: Optional[bool] = None
    travel_document_kind: Optional[TravelDocumentKind] = None
    travel_document_number: Optional[NonEmptyString] = None
    travel_document_issued_on: Optional[CoercedPastDate] = None
    travel_document_valid_until: Optional[CoercedDate] = None
    travel_document_issued_by: Optional[NonEmptyString] = None
    residence_document_kind: Optional[ResidenceDocumentKind] = None
    residence_document_valid_until: Optional[CoercedDate] = None
    residence_document_issued_by: Optional[NonEmptyString] = None
    residence_document_lawsuit_filed_on: Optional[CoercedPastDate] = None
    residence_document_lawyer: Optional[NonEmptyString] = None
    has_declaration_of_commitment: Optional[bool] = None
    declaration_of_commitment_sponsor: Optional[NonEmptyString] = None
    declaration_of_commitment_period: Optional[NonEmptyString] = None
    employment_permission: Optional[EmploymentPermissionType] = None
    employment_permission_valid_until: Optional[CoercedDate] = None
    employment_permission_issued_by: Optional[NonEmptyString] = None
    asylum_status: Optional[AsylumStatusType] = None
    asylum_applied_on: Optional[CoercedPastDate] = None
    asylum_rejected_on: Optional[CoercedPastDate] = None
    asylum_office: Optional[NonEmptyString] = None
    asylum_lawsuit_filed_on: Optional[CoercedPastDate] = None
    asylum_lawyer: Optional[NonEmptyString] = None
    last_entry_date: Optional[CoercedPastDate] = None
    previous_stays_in_germany: Optional[NonEmptyString] = None
    last_habitual_residence_abroad: Optional[NonEmptyString] = None
    reasons_for_stay: Optional[NonEmptyString] = None

    @field_validator(
        "travel_document_kind",
        "travel_document_number",
        "travel_document_issued_on",
        "travel_document_valid_until",
        "travel_document_issued_by",
        "residence_document_kind",
        "residence_document_issued_by",
        "has_declaration_of_commitment",
        "employment_permission",
        "asylum_status",
        "last_entry_date",
        "last_habitual_residence_abroad",
        "reasons_for_stay",
    )
    @classmethod
    def residence_papers_required_unless_german(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("is_german_citizen") is False:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("residence_document_valid_until")
    @classmethod
    def validity_required_unless_permanent(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("residence_document_kind") not in (
            None,
            ResidenceDocumentKind.SETTLEMENT_PERMIT,
            ResidenceDocumentKind.NOT_RECEIVED,
        ):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("residence_document_lawsuit_filed_on")
    @classmethod
    def lawsuit_required_unless_received(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("residence_document_kind") == ResidenceDocumentKind.NOT_RECEIVED:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("declaration_of_commitment_sponsor", "declaration_of_commitment_period")
    @classmethod
    def sponsor_required_once_committed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_declaration_of_commitment"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("employment_permission_valid_until", "employment_permission_issued_by")
    @classmethod
    def permission_limits_required_once_limited(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("employment_permission") == EmploymentPermissionType.PERMITTED_LIMITED:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("asylum_applied_on", "asylum_office")
    @classmethod
    def asylum_details_required_once_applied(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("asylum_status") not in (None, AsylumStatusType.NOT_APPLIED):
            raise PydanticCustomError("missing", "Field required")
        return value


class ResidencePermits(FormSection):
    applicant: ResidencePermit
    partner: Optional[ResidencePermit] = None


class RealEstate(FormSection):
    accomodation_type: Optional[AccomodationType] = None
    assets: dict[str, Optional[Money]] = {}
    income: dict[str, Optional[Money]] = {}
    partner: Optional[PartnerAssets] = None
    property_address: Optional[NonEmptyString] = None
    property_co_owners: Optional[NonEmptyString] = None
    property_plot_area: Optional[CoercedDecimal] = None
    property_living_area: Optional[CoercedDecimal] = None
    property_number_of_rooms: Optional[PositiveInt] = None
    property_assessed_value: Optional[Money] = None
    property_market_value: Optional[Money] = None
    mortgage_creditor: Optional[NonEmptyString] = None
    mortgage_amount: Optional[Money] = None
    mortgage_interest_rate: Optional[Percentage] = None
    mortgage_interest_monthly: Optional[Money] = None
    mortgage_admin_surcharge_monthly: Optional[Money] = None
    mortgage_repayment_monthly: Optional[Money] = None
    property_charge_chimney_sweep: Optional[Money] = None
    property_charge_water_supply: Optional[Money] = None
    property_charge_drainage: Optional[Money] = None
    property_charge_waste_collection: Optional[Money] = None
    property_charge_street_cleaning: Optional[Money] = None
    property_charge_property_tax: Optional[Money] = None
    property_charge_fire_insurance: Optional[Money] = None
    property_charge_liability_insurance: Optional[Money] = None
    property_charge_mortgage_profit_levy: Optional[Money] = None
    property_charge_capital_levy: Optional[Money] = None
    property_charge_capitalised_bvg_basic_pension: Optional[Money] = None
    is_subsidized_housing: Optional[bool] = None
    property_tenants: Optional[NonEmptyString] = None

    @field_validator(
        "property_address",
        "property_plot_area",
        "property_living_area",
        "property_number_of_rooms",
        "property_market_value",
        "is_subsidized_housing",
    )
    @classmethod
    def property_details_required_once_owned(cls, value: Any, info: ValidationInfo) -> Any:
        partner = info.data.get("partner")
        amounts = (
            info.data.get("assets", {}).get(AssetType.REAL_ESTATE),
            partner.assets.get(AssetType.REAL_ESTATE) if partner else None,
        )
        owns = info.data.get("accomodation_type") in {AccomodationType.OWN_HOME, AccomodationType.CONDOMINIUM} or any(amount is not None for amount in amounts)
        if value is None and owns:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("mortgage_amount", "mortgage_interest_rate")
    @classmethod
    def mortgage_terms_required_once_mortgaged(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("mortgage_creditor") is not None:
            raise PydanticCustomError("missing", "Field required")
        return value

    @model_validator(mode="after")
    def rental_income_once_let(self) -> "RealEstate":
        if self.property_tenants is not None and self.income.get("Rental and Leasing") is None:
            raise PydanticCustomError("missing", "Field required", {"fields": ["income.Rental and Leasing"]})
        return self


class RentDebts(FormSection):
    rent_arrears_amount: Optional[Money] = None
    rent_debt_landlord_action: Optional[RentDebtLandlordAction] = None
    rent_debt_landlord_action_date: Optional[CoercedDate] = None
    rent_debt_reason: Optional[NonEmptyString] = None
    receives_unemployment_benefit: Optional[bool] = None
    receives_citizens_benefit: Optional[bool] = None
    receives_maintenance_allowance: Optional[bool] = None
    receives_integration_assistance: Optional[bool] = None
    rent_debt_assumption_applied_at_employment_agency: Optional[bool] = None
    rent_debt_assumption_application_date: Optional[CoercedPastDate] = None
    rent_debt_assumption_status: Optional[RentDebtAssumptionStatus] = None
    rent_debt_instalments_impossible_reason: Optional[NonEmptyString] = None
    has_other_termination_reasons: Optional[bool] = None
    other_termination_reasons: Optional[NonEmptyString] = None
    had_rent_debts_before: Optional[bool] = None
    previous_rent_debts_when: Optional[NonEmptyString] = None
    previous_rent_debts_amount: Optional[Money] = None
    previous_rent_debts_covered_by: Optional[NonEmptyString] = None
    lost_home_over_rent_debts: Optional[bool] = None
    lost_home_when: Optional[NonEmptyString] = None
    lost_home_where: Optional[NonEmptyString] = None
    landlord_willing_to_continue: Optional[bool] = None
    landlord_not_willing_reasons: Optional[NonEmptyString] = None
    has_utility_arrears: Optional[bool] = None
    utility_arrears_kind: Optional[NonEmptyString] = None
    rent_debt_remarks: Optional[NonEmptyString] = None

    @field_validator(
        "rent_debt_landlord_action",
        "rent_debt_reason",
        "receives_unemployment_benefit",
        "receives_citizens_benefit",
        "receives_maintenance_allowance",
        "receives_integration_assistance",
        "rent_debt_assumption_applied_at_employment_agency",
        "rent_debt_instalments_impossible_reason",
        "has_other_termination_reasons",
        "had_rent_debts_before",
        "lost_home_over_rent_debts",
        "landlord_willing_to_continue",
        "has_utility_arrears",
    )
    @classmethod
    def rent_debt_questions_required_once_owed(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and (info.data.get("rent_arrears_amount") or 0) > 0:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("rent_debt_landlord_action_date")
    @classmethod
    def action_date_required_once_acted(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("rent_debt_landlord_action") not in (
            None,
            RentDebtLandlordAction.NONE,
            RentDebtLandlordAction.REMINDER,
        ):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("rent_debt_assumption_application_date", "rent_debt_assumption_status")
    @classmethod
    def assumption_details_required_once_applied(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("rent_debt_assumption_applied_at_employment_agency"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("other_termination_reasons")
    @classmethod
    def other_reasons_required_once_stated(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_other_termination_reasons"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("previous_rent_debts_when", "previous_rent_debts_amount", "previous_rent_debts_covered_by")
    @classmethod
    def previous_debts_required_once_had(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("had_rent_debts_before"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("lost_home_when", "lost_home_where")
    @classmethod
    def lost_home_details_required_once_lost(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("lost_home_over_rent_debts"):
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("landlord_not_willing_reasons")
    @classmethod
    def landlord_reasons_required_unless_willing(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("landlord_willing_to_continue") is False:
            raise PydanticCustomError("missing", "Field required")
        return value

    @field_validator("utility_arrears_kind")
    @classmethod
    def utility_kind_required_once_in_arrears(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.data.get("has_utility_arrears"):
            raise PydanticCustomError("missing", "Field required")
        return value


@register_form("antrag_grundsicherung_im_alter")
class BasicIncomeForElderlyAndDisabledForm(Form):
    personal_details: PersonalDetails
    work_capacity: WorkCapacity
    bank_details: BankDetails
    residence: Residence
    housing: Housing
    maintenance: Maintenance
    income: Income
    deductions: Deductions
    assets: Assets
    other_information: OtherInformation
    additional_needs: AdditionalNeeds
    former_spouse: FormerSpouse
    parents: Parents
    residence_permit: ResidencePermits
    real_estate: RealEstate
    rent_debts: RentDebts
