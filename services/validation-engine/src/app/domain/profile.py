from typing import Optional

from pydantic import BaseModel, EmailStr, NonNegativeInt, PositiveInt
from pydantic_extra_types.iban import IBAN

from beyondforms.db_schema.enums import (
    AbilityToWorkType,
    AccomodationType,
    AssociationType,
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
    GermanZipCode,
    Money,
    NonEmptyString,
    PensionInsuranceNumber,
    Percentage,
)


class ProfileBase(BaseModel):
    first_name: Optional[NonEmptyString] = None
    last_name: Optional[NonEmptyString] = None
    date_of_birth: Optional[CoercedPastDate] = None
    place_of_birth: Optional[NonEmptyString] = None
    legal_gender: Optional[CoercedGender] = None
    marital_status: Optional[CoercedMaritalStatus] = None
    is_german_citizen: Optional[bool] = None
    has_guardian: Optional[bool] = None
    has_custodian: Optional[bool] = None
    displaced_status: Optional[DisplacedStatusType] = None
    displaced_issued_on: Optional[CoercedPastDate] = None
    displaced_issued_by: Optional[NonEmptyString] = None
    social_security_type: Optional[SocialSecurityTypeType] = None
    health_insurance_provider: Optional[NonEmptyString] = None
    health_insurance_status: Optional[HealthInsuranceStatusType] = None
    pension_insurance_provider: Optional[NonEmptyString] = None
    pension_insurance_no: Optional[PensionInsuranceNumber] = None
    has_received_previous_benefits: Optional[bool] = None
    previous_benefits_authority: Optional[NonEmptyString] = None
    previous_benefits_start_date: Optional[CoercedPastDate] = None
    previous_benefits_end_date: Optional[CoercedPastDate] = None
    previous_benefits_ref_no: Optional[NonEmptyString] = None
    has_applied_for_asylum_benefits: Optional[bool] = None
    has_permanent_reduction_in_earning_capacity: Optional[bool] = None
    has_inpatient_facility_accommodation: Optional[bool] = None
    has_disability_id: Optional[bool] = None
    disability_valid_until: Optional[CoercedDate] = None
    merkzeichen: Optional[DisabilityMerkzeichenType] = None
    disability_application_pending: Optional[bool] = None
    nationality: Optional[CoercedCountry] = None
    second_nationality: Optional[CoercedCountry] = None
    birth_name: Optional[NonEmptyString] = None
    monthly_income: Optional[Money] = None
    is_care_dependent: Optional[bool] = None
    inpatient_facility_last_residence: Optional[NonEmptyString] = None
    reduced_work_capacity_start_date: Optional[CoercedDate] = None
    reduced_work_capacity_end_date: Optional[CoercedDate] = None
    reduced_work_capacity_reason: Optional[NonEmptyString] = None
    is_student_or_trainee: Optional[bool] = None
    inpatient_facility_assigned_until: Optional[CoercedDate] = None
    care_level: Optional[CareLevelType] = None
    can_work_at_least_3h_daily: Optional[bool] = None
    work_scope_and_type: Optional[NonEmptyString] = None
    employer_name: Optional[NonEmptyString] = None
    education_or_study_subject: Optional[NonEmptyString] = None
    employment_office_customer_number: Optional[NonEmptyString] = None
    commute_distance_km: Optional[CoercedDecimal] = None
    has_child_with_substantial_income: Optional[bool] = None
    have_parents_substantial_joint_income: Optional[bool] = None
    has_applied_for_sgb2_benefits: Optional[bool] = None
    has_no_income: Optional[bool] = None
    id_document_issuing_authority: Optional[NonEmptyString] = None
    id_document_valid_until: Optional[CoercedDate] = None
    reduced_work_capacity_is_permanent: Optional[bool] = None
    asylum_applied_on: Optional[CoercedPastDate] = None
    asylum_lawsuit_filed_on: Optional[CoercedPastDate] = None
    asylum_lawyer: Optional[NonEmptyString] = None
    asylum_office: Optional[NonEmptyString] = None
    asylum_rejected_on: Optional[CoercedPastDate] = None
    asylum_status: Optional[AsylumStatusType] = None
    declaration_of_commitment_period: Optional[NonEmptyString] = None
    declaration_of_commitment_sponsor: Optional[NonEmptyString] = None
    employment_permission: Optional[EmploymentPermissionType] = None
    employment_permission_issued_by: Optional[NonEmptyString] = None
    employment_permission_valid_until: Optional[CoercedDate] = None
    has_declaration_of_commitment: Optional[bool] = None
    last_entry_date: Optional[CoercedPastDate] = None
    last_habitual_residence_abroad: Optional[NonEmptyString] = None
    previous_stays_in_germany: Optional[NonEmptyString] = None
    reasons_for_stay: Optional[NonEmptyString] = None
    residence_document_issued_by: Optional[NonEmptyString] = None
    residence_document_kind: Optional[ResidenceDocumentKind] = None
    residence_document_lawsuit_filed_on: Optional[CoercedPastDate] = None
    residence_document_lawyer: Optional[NonEmptyString] = None
    residence_document_valid_until: Optional[CoercedDate] = None
    travel_document_issued_by: Optional[NonEmptyString] = None
    travel_document_issued_on: Optional[CoercedPastDate] = None
    travel_document_kind: Optional[TravelDocumentKind] = None
    travel_document_number: Optional[NonEmptyString] = None
    travel_document_valid_until: Optional[CoercedDate] = None


class Profile(ProfileBase):
    married_since: Optional[CoercedPastDate] = None
    is_resident_in_germany: Optional[bool] = None
    is_currently_employed: Optional[bool] = None
    ability_to_work: Optional[AbilityToWorkType] = None
    gave_away_assets_last_10_years: Optional[bool] = None
    gross_negligence_last_10_years: Optional[bool] = None
    accomodation_type: Optional[AccomodationType] = None
    tenancy_status: Optional[TenancyStatusType] = None
    rent_total: Optional[Money] = None
    hot_water_costs: Optional[Money] = None
    heating_costs: Optional[Money] = None
    cable_tv_costs: Optional[Money] = None
    number_of_rooms: Optional[PositiveInt] = None
    living_area: Optional[CoercedDecimal] = None
    persons_in_household_count: Optional[PositiveInt] = None
    bank_name: Optional[NonEmptyString] = None
    account_holder: Optional[NonEmptyString] = None
    iban: Optional[IBAN] = None
    street: Optional[NonEmptyString] = None
    house_number: Optional[NonEmptyString] = None
    zip_code: Optional[GermanZipCode] = None
    city: Optional[NonEmptyString] = None
    state: Optional[NonEmptyString] = None
    residence_status: Optional[NonEmptyString] = None
    identification_numbers: Optional[NonEmptyString] = None
    tax_id: Optional[NonEmptyString] = None
    has_assets: Optional[bool] = None
    assets_description: Optional[NonEmptyString] = None
    has_costly_medical_nutrition: Optional[bool] = None
    has_applied_for_benefits_awaiting_decision: Optional[bool] = None
    benefits_awaiting_decision_type: Optional[NonEmptyString] = None
    benefits_awaiting_decision_application_date: Optional[CoercedDate] = None
    benefits_awaiting_decision_office: Optional[NonEmptyString] = None
    benefits_awaiting_decision_reference: Optional[NonEmptyString] = None
    are_one_time_payments_expected: Optional[bool] = None
    one_time_payments_expected_type: Optional[NonEmptyString] = None
    one_time_payments_expected_amount: Optional[Money] = None
    one_time_payments_expected_date: Optional[CoercedDate] = None
    bic: Optional[Bic] = None
    sublet_room_count: Optional[NonNegativeInt] = None
    sublet_rent_income: Optional[Money] = None
    rent_paid_until: Optional[CoercedDate] = None
    landlord_name: Optional[NonEmptyString] = None
    heating_type: Optional[NonEmptyString] = None
    free_housing_right_holder: Optional[NonEmptyString] = None
    inpatient_facility_move_in_date: Optional[CoercedDate] = None
    email: Optional[EmailStr] = None
    license_plate: Optional[NonEmptyString] = None
    professional_expenses: Optional[Money] = None
    has_childcare_expenses: Optional[bool] = None
    is_subsidized_housing: Optional[bool] = None
    has_other_residence: Optional[bool] = None
    has_secondary_residence: Optional[bool] = None
    has_garage_costs: Optional[bool] = None
    garage_costs: Optional[Money] = None
    has_household_energy_costs: Optional[bool] = None
    household_energy_costs: Optional[Money] = None
    is_living_area_used_commercially: Optional[bool] = None
    commercially_used_area_sqm: Optional[CoercedDecimal] = None
    is_victim_of_national_socialist_persecution: Optional[bool] = None
    is_wohngeld_first_application: Optional[bool] = None
    receives_wohngeld_for_other_dwelling: Optional[bool] = None
    household_member_died_recently: Optional[bool] = None
    household_size_will_change: Optional[bool] = None
    receives_other_transfer_benefits: Optional[bool] = None
    pays_child_or_spousal_support: Optional[bool] = None
    receives_support_from_others: Optional[bool] = None
    expects_future_income_change: Optional[bool] = None
    assets_exceed_wohngeld_threshold: Optional[bool] = None
    related_to_landlord: Optional[bool] = None
    service_costs_included_in_rent: Optional[bool] = None
    rent_paid_partly_by_third_party: Optional[bool] = None
    receives_rent_contribution_from_others: Optional[bool] = None
    expects_rent_change: Optional[bool] = None
    wohngeld_payment_to_applicant: Optional[bool] = None
    consents_to_bank_statement_retention: Optional[bool] = None
    consents_to_registry_verification: Optional[bool] = None
    apartment_floor_location: Optional[NonEmptyString] = None
    resident_in_berlin_since: Optional[CoercedPastDate] = None
    resident_in_district_since: Optional[CoercedPastDate] = None
    previous_address: Optional[NonEmptyString] = None
    rent_arrears_period: Optional[NonEmptyString] = None
    rent_arrears_amount: Optional[Money] = None
    tenancy_terminated_on: Optional[CoercedDate] = None
    sublet_unrentable_reason: Optional[NonEmptyString] = None
    landlord_address: Optional[NonEmptyString] = None
    main_tenant_name: Optional[NonEmptyString] = None
    vehicle_make: Optional[NonEmptyString] = None
    vehicle_year: Optional[NonEmptyString] = None
    azr_number: Optional[NonEmptyString] = None
    has_unavoidable_special_need: Optional[bool] = None
    was_self_employed_last_5_years: Optional[bool] = None
    received_wage_replacement_last_5_years: Optional[bool] = None
    did_military_or_voluntary_service_last_5_years: Optional[bool] = None
    cared_for_relatives_last_5_years: Optional[bool] = None
    attends_school: Optional[bool] = None
    claims_pregnancy_additional_need: Optional[bool] = None
    costly_nutrition_person_names: Optional[NonEmptyString] = None
    divorce_before_1977_fault: Optional[NonEmptyString] = None
    divorce_case_number: Optional[NonEmptyString] = None
    divorce_court: Optional[NonEmptyString] = None
    divorce_date: Optional[CoercedPastDate] = None
    expecting_mother_due_date: Optional[CoercedDate] = None
    expecting_mother_first_name: Optional[NonEmptyString] = None
    expecting_mother_last_name: Optional[NonEmptyString] = None
    father_address: Optional[NonEmptyString] = None
    father_employer: Optional[NonEmptyString] = None
    father_name: Optional[NonEmptyString] = None
    father_occupation: Optional[NonEmptyString] = None
    former_spouse_address: Optional[NonEmptyString] = None
    former_spouse_date_of_birth: Optional[CoercedPastDate] = None
    former_spouse_date_of_death: Optional[CoercedPastDate] = None
    former_spouse_name: Optional[NonEmptyString] = None
    former_spouse_no_pension_contributions_reason: Optional[NonEmptyString] = None
    former_spouse_paid_pension_contributions: Optional[bool] = None
    former_spouse_pension_insurer: Optional[NonEmptyString] = None
    furnished_sublet_rent_income: Optional[Money] = None
    furnished_sublet_room_count: Optional[NonNegativeInt] = None
    further_gifted_assets: Optional[bool] = None
    had_rent_debts_before: Optional[bool] = None
    has_maintenance_proceedings: Optional[bool] = None
    has_motor_vehicle: Optional[bool] = None
    has_other_assets: Optional[bool] = None
    has_other_termination_reasons: Optional[bool] = None
    has_private_maintenance_agreement: Optional[bool] = None
    has_real_estate: Optional[bool] = None
    has_savings_and_cash: Optional[bool] = None
    has_securities: Optional[bool] = None
    has_subsidised_private_pension: Optional[bool] = None
    has_transfer_contract_claims: Optional[bool] = None
    has_utility_arrears: Optional[bool] = None
    has_valuables: Optional[bool] = None
    has_waived_maintenance: Optional[bool] = None
    landlord_not_willing_reasons: Optional[NonEmptyString] = None
    landlord_willing_to_continue: Optional[bool] = None
    lost_home_over_rent_debts: Optional[bool] = None
    lost_home_when: Optional[NonEmptyString] = None
    lost_home_where: Optional[NonEmptyString] = None
    main_tenant_relationship: Optional[MainTenantRelationshipType] = None
    maintenance_last_payment: Optional[NonEmptyString] = None
    maintenance_order_amount: Optional[Money] = None
    maintenance_order_court_and_case_number: Optional[NonEmptyString] = None
    maintenance_ordered_by_court: Optional[bool] = None
    maintenance_payment_amount: Optional[Money] = None
    maintenance_proceedings_kind: Optional[MaintenanceProceedingsKind] = None
    maintenance_waiver_kind: Optional[MaintenanceWaiverKind] = None
    marital_status_since: Optional[CoercedPastDate] = None
    mortgage_admin_surcharge_monthly: Optional[Money] = None
    mortgage_amount: Optional[Money] = None
    mortgage_creditor: Optional[NonEmptyString] = None
    mortgage_interest_monthly: Optional[Money] = None
    mortgage_interest_rate: Optional[Percentage] = None
    mortgage_repayment_monthly: Optional[Money] = None
    mother_address: Optional[NonEmptyString] = None
    mother_employer: Optional[NonEmptyString] = None
    mother_name: Optional[NonEmptyString] = None
    mother_occupation: Optional[NonEmptyString] = None
    other_information: Optional[NonEmptyString] = None
    other_termination_reasons: Optional[NonEmptyString] = None
    parental_maintenance_amount: Optional[Money] = None
    parental_maintenance_authority: Optional[NonEmptyString] = None
    parental_maintenance_case_number: Optional[NonEmptyString] = None
    parental_maintenance_last_payment: Optional[NonEmptyString] = None
    parental_maintenance_set: Optional[bool] = None
    parental_maintenance_set_amount: Optional[Money] = None
    parental_maintenance_title_kind: Optional[MaintenanceTitleKind] = None
    paternity_established: Optional[bool] = None
    previous_rent_debts_amount: Optional[Money] = None
    previous_rent_debts_covered_by: Optional[NonEmptyString] = None
    previous_rent_debts_when: Optional[NonEmptyString] = None
    private_maintenance_agreement_amount_or_kind: Optional[NonEmptyString] = None
    private_maintenance_agreement_lawyer: Optional[NonEmptyString] = None
    property_address: Optional[NonEmptyString] = None
    property_assessed_value: Optional[Money] = None
    property_charge_capital_levy: Optional[Money] = None
    property_charge_capitalised_bvg_basic_pension: Optional[Money] = None
    property_charge_chimney_sweep: Optional[Money] = None
    property_charge_drainage: Optional[Money] = None
    property_charge_fire_insurance: Optional[Money] = None
    property_charge_liability_insurance: Optional[Money] = None
    property_charge_mortgage_profit_levy: Optional[Money] = None
    property_charge_property_tax: Optional[Money] = None
    property_charge_street_cleaning: Optional[Money] = None
    property_charge_waste_collection: Optional[Money] = None
    property_charge_water_supply: Optional[Money] = None
    property_co_owners: Optional[NonEmptyString] = None
    property_living_area: Optional[CoercedDecimal] = None
    property_market_value: Optional[Money] = None
    property_number_of_rooms: Optional[PositiveInt] = None
    property_plot_area: Optional[CoercedDecimal] = None
    property_tenants: Optional[NonEmptyString] = None
    receives_citizens_benefit: Optional[bool] = None
    receives_housing_benefit: Optional[bool] = None
    receives_integration_assistance: Optional[bool] = None
    receives_maintenance_allowance: Optional[bool] = None
    receives_parental_maintenance: Optional[bool] = None
    receives_unemployment_benefit: Optional[bool] = None
    rent_debt_assumption_application_date: Optional[CoercedPastDate] = None
    rent_debt_assumption_applied_at_employment_agency: Optional[bool] = None
    rent_debt_assumption_status: Optional[RentDebtAssumptionStatus] = None
    rent_debt_instalments_impossible_reason: Optional[NonEmptyString] = None
    rent_debt_landlord_action: Optional[RentDebtLandlordAction] = None
    rent_debt_landlord_action_date: Optional[CoercedDate] = None
    rent_debt_reason: Optional[NonEmptyString] = None
    rent_debt_remarks: Optional[NonEmptyString] = None
    school_address: Optional[NonEmptyString] = None
    school_name: Optional[NonEmptyString] = None
    sublet_status: Optional[SubletStatusType] = None
    utility_arrears_kind: Optional[NonEmptyString] = None
    vehicle_holder: Optional[NonEmptyString] = None


class AssociatedPersonProfile(ProfileBase):
    association_type: Optional[AssociationType] = None
    lives_in_household: Optional[bool] = None
    sort_order: Optional[NonNegativeInt] = None
    relationship_to_applicant: Optional[NonEmptyString] = None
    employment_status: Optional[NonEmptyString] = None
    monthly_pension_income: Optional[Money] = None
    has_own_income: Optional[bool] = None
    is_alimony_obligated: Optional[bool] = None
    inpatient_facility_assigned_from: Optional[CoercedDate] = None
