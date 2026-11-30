from typing import Optional
import datetime
import decimal
from enum import StrEnum
import uuid

from sqlalchemy import BigInteger, CHAR, CheckConstraint, Enum, FetchedValue, Index, NUMERIC, Text, UniqueConstraint, text
from pydantic import field_validator
from sqlalchemy.dialects.postgresql import DOMAIN, JSONB
from sqlmodel import Field, Relationship, SQLModel

ISO_COUNTRY = DOMAIN('iso_country', CHAR(2), constraint_name='iso_country_check', check="VALUE ~ '^[A-Z]{2}$'", create_type=False)
MONEY_NONNEG = DOMAIN('money_nonneg', NUMERIC(10, 2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False)


def pg_enum(enum_cls: type[StrEnum], name: str) -> Enum:
    return Enum(enum_cls, values_callable=lambda cls: [member.value for member in cls], name=name)


class AbilityToWorkType(StrEnum):
    FULLY_ABLE = 'Fully able'
    TEMPORARILY_DISABLED = 'Temporarily disabled'
    PERMANENTLY_DISABLED = 'Permanently disabled'


class AccomodationType(StrEnum):
    RENTAL_APARTMENT = 'Rental Apartment'
    OWN_HOME = 'Own Home'
    CONDOMINIUM = 'Condominium'
    RELATIVE = 'Relative'
    SHARED_HOUSEHOLD = 'Shared Household'


class AssetType(StrEnum):
    SAVINGS_AND_CASH = 'Savings and Cash'
    SECURITIES = 'Securities'
    VALUABLES = 'Valuables'
    GIFTED_ASSETS = 'Gifted Assets'
    MOTOR_VEHICLE = 'Motor Vehicle'
    REAL_ESTATE = 'Real Estate'
    SUBSIDISED_PRIVATE_PENSION = 'Subsidised Private Pension'
    TRANSFER_CONTRACT_CLAIMS = 'Transfer Contract Claims'
    OTHER_ASSETS = 'Other Assets'


class AssociationType(StrEnum):
    SPOUSE = 'Spouse'
    REGISTERED_PARTNER = 'Registered Partner'
    COHABITING_PARTNER = 'Cohabiting Partner'
    CHILD = 'Child'
    PARENT = 'Parent'
    OTHER_RELATIVE = 'Other Relative'
    OTHER = 'Other'


class BenefitClaimKind(StrEnum):
    PENDING_APPLICATION = 'Pending Application'
    EXPECTED_ONE_TIME_PAYMENT = 'Expected One-Time Payment'


class CareLevelType(StrEnum):
    PFLEGEGRAD_1 = 'Pflegegrad 1'
    PFLEGEGRAD_2 = 'Pflegegrad 2'
    PFLEGEGRAD_3 = 'Pflegegrad 3'
    PFLEGEGRAD_4 = 'Pflegegrad 4'
    PFLEGEGRAD_5 = 'Pflegegrad 5'


class ChatMessageRoleType(StrEnum):
    USER = 'user'
    ASSISTANT = 'assistant'
    SYSTEM = 'system'
    TOOL = 'tool'


class ConversationStatusType(StrEnum):
    IN_PROGRESS = 'in_progress'
    CLOSED = 'closed'


class DisabilityMerkzeichenType(StrEnum):
    G = 'G'
    AG = 'aG'
    H = 'H'
    B = 'B'
    BL = 'Bl'
    GL = 'Gl'
    TBL = 'TBl'
    RF = 'RF'
    _1_KL = '1 Kl'
    EB = 'EB'
    VB = 'VB'
    T = 'T'


class DisplacedStatusType(StrEnum):
    NONE = 'none'
    EXPELLEE__RESETTLER_ = 'Expellee (Resettler)'
    DISPLACED_PERSON__RESETTLER_ = 'Displaced Person (Resettler)'
    LATE_RESETTLER = 'Late Resettler'
    SPOUSE_OR_DESCENDANT_OF_A_LATE_RESETTLER = 'Spouse or Descendant of a Late Resettler'
    SOVIET_ZONE_REFUGEE = 'Soviet Zone Refugee'


class DocumentStatusType(StrEnum):
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'
    READY_FOR_REVIEW = 'ready_for_review'
    VERIFIED = 'verified'


class ExpenseType(StrEnum):
    INCOME_TAX = 'Income Tax'
    HEALTH_INSURANCE = 'Health Insurance'
    CARE_INSURANCE = 'Care Insurance'
    UNEMPLOYMENT_INSURANCE = 'Unemployment Insurance'
    PENSION_INSURANCE = 'Pension Insurance'
    CHURCH_TAX = 'Church Tax'
    ACCIDENT_INSURANCE = 'Accident Insurance'
    RETIREMENT_PROVISION = 'Retirement Provision'
    HOUSEHOLD_CONTENTS_INSURANCE = 'Household Contents Insurance'
    FUNERAL_INSURANCE = 'Funeral Insurance'
    LIFE_INSURANCE = 'Life Insurance'
    LIABILITY_INSURANCE = 'Liability Insurance'
    WORK_EQUIPMENT = 'Work Equipment'
    PROFESSIONAL_ASSOCIATION_FEES = 'Professional Association Fees'
    DOUBLE_HOUSEHOLD = 'Double Household'
    COMMUTE_PUBLIC_TRANSPORT = 'Commute Public Transport'
    COMMUTE_CAR = 'Commute Car'
    COMMUTE_SMALL_CAR = 'Commute Small Car'
    COMMUTE_MOTORCYCLE = 'Commute Motorcycle'
    COMMUTE_MOPED = 'Commute Moped'
    COMMUTE_OTHER = 'Commute Other'


class GenderType(StrEnum):
    MALE = 'Male'
    FEMALE = 'Female'
    DIVERSE = 'Diverse'


class HealthInsuranceStatusType(StrEnum):
    COMPULSORY_INSURANCE = 'Compulsory Insurance'
    VOLUNTARY_INSURANCE = 'Voluntary Insurance'
    FAMILY_INSURANCE = 'Family Insurance'
    PRIVATE_INSURANCE = 'Private Insurance'
    CARE_BY_HEALTH_FUNDS_UNDER___264_SGB_V = 'Care by Health Funds under § 264 SGB V'


class IncomeType(StrEnum):
    EMPLOYMENT = 'Employment'
    HEALTH_INSURANCE_BENEFITS = 'Health Insurance Benefits'
    BUSINESS = 'Business'
    AGRICULTURE_AND_FORESTRY = 'Agriculture and Forestry'
    OTHER_SELF_EMPLOYMENT = 'Other Self-Employment'
    RENTAL_AND_LEASING = 'Rental and Leasing'
    HOUSING_BENEFIT = 'Housing Benefit'
    PENSION = 'Pension'
    SOCIAL_ASSISTANCE = 'Social Assistance'
    BASIC_SECURITY_BENEFITS = 'Basic Security Benefits'
    ASYLUM_SEEKER_BENEFITS = 'Asylum Seeker Benefits'
    FEDERAL_WAR_VICTIMS_RELIEF = 'Federal War Victims Relief'
    EQUALISATION_OF_BURDENS = 'Equalisation of Burdens'
    EMPLOYMENT_AGENCY_BENEFITS = 'Employment Agency Benefits'
    CHILD_BENEFIT = 'Child Benefit'
    CHILD_BENEFIT_SUPPLEMENT = 'Child Benefit Supplement'
    PARENTAL_ALLOWANCE = 'Parental Allowance'
    EDUCATION_GRANT = 'Education Grant'
    ALIMONY = 'Alimony'
    ALIMONY_ADVANCE = 'Alimony Advance'
    PRIVATE_MONETARY_CLAIMS = 'Private Monetary Claims'
    TAX_REFUND = 'Tax Refund'
    CAPITAL_INCOME = 'Capital Income'
    OTHER_INCOME = 'Other Income'
    OLD_AGE_PENSION = 'Old-Age Pension'
    REDUCED_EARNING_CAPACITY_PENSION = 'Reduced Earning Capacity Pension'
    SURVIVOR_PENSION = 'Survivor Pension'


class MaritalStatusType(StrEnum):
    SINGLE = 'Single'
    MARRIED = 'Married'
    COHABITING = 'Cohabiting'
    PERMANENTLY_SEPARATED = 'Permanently Separated'
    REGISTERED_CIVIL_PARTNERSHIP = 'Registered Civil Partnership'
    DIVORCED = 'Divorced'
    WIDOWED = 'Widowed'


class SocialSecurityTypeType(StrEnum):
    NONE = 'None'
    PENSION_INSURANCE = 'Pension Insurance'
    LONG_TERM_CARE_INSURANCE = 'Long-term Care Insurance'


class StatusType(StrEnum):
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    SUBMITTED = 'submitted'


class TenancyStatusType(StrEnum):
    MAIN_TENANT = 'Main Tenant'
    SUBTENANT = 'Subtenant'


class TutorialStatusType(StrEnum):
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'


class AsylumStatusType(StrEnum):
    NOT_APPLIED = 'Not Applied'
    APPLIED = 'Applied'
    FOLLOW_UP_APPLICATION = 'Follow-up Application'
    SECOND_APPLICATION = 'Second Application'


class EmploymentPermissionType(StrEnum):
    NOT_PERMITTED = 'Not Permitted'
    PERMITTED_UNLIMITED = 'Permitted Unlimited'
    PERMITTED_LIMITED = 'Permitted Limited'


class MainTenantRelationshipType(StrEnum):
    RELATIVE = 'Relative'
    SHARED_HOUSEHOLD = 'Shared Household'


class MaintenanceProceedingsKind(StrEnum):
    APPLICATION = 'Application'
    INTERIM_ORDER_APPLICATION = 'Interim Order Application'


class MaintenanceTitleKind(StrEnum):
    JUDGMENT_OR_ORDER = 'Judgment or Order'
    CERTIFICATE = 'Certificate'


class MaintenanceWaiverKind(StrEnum):
    SETTLEMENT = 'Settlement'
    PRIVATE_AGREEMENT = 'Private Agreement'


class RentDebtAssumptionStatus(StrEnum):
    REJECTED = 'Rejected'
    PENDING = 'Pending'


class RentDebtLandlordAction(StrEnum):
    NONE = 'None'
    REMINDER = 'Reminder'
    TERMINATION = 'Termination'
    TERMINATION_WITHOUT_NOTICE = 'Termination Without Notice'
    LAWSUIT = 'Lawsuit'
    EVICTION_NOTICE = 'Eviction Notice'


class ResidenceDocumentKind(StrEnum):
    SETTLEMENT_PERMIT = 'Settlement Permit'
    VISA = 'Visa'
    HUMANITARIAN_RESIDENCE_PERMIT = 'Humanitarian Residence Permit'
    OTHER_RESIDENCE_PERMIT = 'Other Residence Permit'
    ASYLUM_SEEKER_PERMIT = 'Asylum Seeker Permit'
    TOLERATION = 'Toleration'
    FICTIONAL_CERTIFICATE_DEPORTATION_SUSPENDED = 'Fictional Certificate Deportation Suspended'
    FICTIONAL_CERTIFICATE_RESIDENCE_PERMITTED = 'Fictional Certificate Residence Permitted'
    NOT_RECEIVED = 'Not Received'


class SubletStatusType(StrEnum):
    SUBLET = 'Sublet'
    CAN_BE_SUBLET = 'Can Be Sublet'
    CANNOT_BE_SUBLET = 'Cannot Be Sublet'


class TravelDocumentKind(StrEnum):
    PASSPORT = 'Passport'
    PASSPORT_RETENTION_CERTIFICATE = 'Passport Retention Certificate'
    BORDER_CROSSING_CERTIFICATE = 'Border Crossing Certificate'


class BerlinAddresses(SQLModel, table=True):
    __tablename__ = 'berlin_addresses'
    __table_args__ = (
        Index('idx_berlin_addresses_lookup', 'plz', 'street', 'hnr'),
    )

    id: int = Field(primary_key=True, sa_type=BigInteger)
    plz: str = Field(sa_type=Text)
    street: str = Field(sa_type=Text)
    hnr: str = Field(sa_type=Text)
    bez_name: str = Field(sa_type=Text)


class CmsTutorialsBase(SQLModel):
    slug: str = Field(max_length=255)
    sort_order: int = Field(default=0, sa_column_kwargs={'server_default': text('0')})
    title: object = Field(default_factory=dict, sa_type=JSONB, sa_column_kwargs={'server_default': text("'{}'::jsonb")})
    content: object = Field(default_factory=list, sa_type=JSONB, sa_column_kwargs={'server_default': text("'[]'::jsonb")})
    subtitle: object = Field(default_factory=dict, sa_type=JSONB, sa_column_kwargs={'server_default': text("'{}'::jsonb")})


class CmsTutorialsPublic(CmsTutorialsBase):
    id: uuid.UUID


class CmsTutorials(CmsTutorialsBase, table=True):
    __tablename__ = 'cms_tutorials'
    __table_args__ = (
        UniqueConstraint('slug', name='cms_tutorials_slug_key'),
    )

    id: uuid.UUID = Field(primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    created_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})

    user_tutorial_states: list['UserTutorialStates'] = Relationship(back_populates='tutorial', passive_deletes='all')


class UploadedFiles(SQLModel, table=True):
    __tablename__ = 'uploaded_files'

    id: uuid.UUID = Field(primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    name: str = Field(max_length=255)
    object_name: str = Field(max_length=1024)
    bucket_name: str = Field(max_length=1024)
    created_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})

    user_documents: list['UserDocuments'] = Relationship(back_populates='fk_file')


class UsersBase(SQLModel):
    first_name: Optional[str] = Field(default=None, max_length=255)
    last_name: Optional[str] = Field(default=None, max_length=255)
    date_of_birth: Optional[datetime.date] = None
    place_of_birth: Optional[str] = Field(default=None, max_length=255)
    legal_gender: Optional[GenderType] = Field(default=None, sa_type=pg_enum(GenderType, 'gender_type'))
    marital_status: Optional[MaritalStatusType] = Field(default=None, sa_type=pg_enum(MaritalStatusType, 'marital_status_type'))
    married_since: Optional[datetime.date] = None
    is_german_citizen: Optional[bool] = None
    is_resident_in_germany: Optional[bool] = None
    has_guardian: Optional[bool] = Field(default=None, description='A court-appointed legal carer (rechtliche Betreuung) acts for the person')
    has_custodian: Optional[bool] = Field(default=None, description='A Beistandschaft exists: the youth welfare office supports the person, usually for a child')
    displaced_status: Optional[DisplacedStatusType] = Field(default=None, sa_type=pg_enum(DisplacedStatusType, 'displaced_status_type'), description='Status under the Federal Expellees Act (Heimatvertriebene, Vertriebene, Spätaussiedler, their spouses or descendants, Sowjetzonenflüchtlinge); none for everyone else')
    displaced_issued_on: Optional[datetime.date] = None
    displaced_issued_by: Optional[str] = Field(default=None, max_length=255)
    social_security_type: Optional[SocialSecurityTypeType] = Field(default=None, sa_type=pg_enum(SocialSecurityTypeType, 'social_security_type_type'), description='Which statutory insurance the person is covered by, or None, with the reason given under other information')
    health_insurance_provider: Optional[str] = Field(default=None, max_length=255)
    health_insurance_status: Optional[HealthInsuranceStatusType] = Field(default=None, sa_type=pg_enum(HealthInsuranceStatusType, 'health_insurance_status_type'))
    pension_insurance_provider: Optional[str] = Field(default=None, max_length=255)
    pension_insurance_no: Optional[str] = Field(default=None, max_length=255)
    has_received_previous_benefits: Optional[bool] = None
    previous_benefits_authority: Optional[str] = Field(default=None, max_length=255)
    previous_benefits_start_date: Optional[datetime.date] = None
    previous_benefits_end_date: Optional[datetime.date] = None
    previous_benefits_ref_no: Optional[str] = Field(default=None, max_length=255)
    has_applied_for_asylum_benefits: Optional[bool] = None
    is_currently_employed: Optional[bool] = None
    ability_to_work: Optional[AbilityToWorkType] = Field(default=None, sa_type=pg_enum(AbilityToWorkType, 'ability_to_work_type'))
    has_permanent_reduction_in_earning_capacity: Optional[bool] = Field(default=None, description='Whether a full reduction in earning capacity has already been assessed (begutachtete volle Erwerbsminderung)')
    has_inpatient_facility_accommodation: Optional[bool] = None
    gave_away_assets_last_10_years: Optional[bool] = Field(default=None, description='Whether the person gave away assets, real estate included, within the last 10 years')
    gross_negligence_last_10_years: Optional[bool] = Field(default=None, description='Whether the person gave away assets within the last 10 years (Verschenktes Vermögen innerhalb der letzten 10 Jahre)')
    accomodation_type: Optional[AccomodationType] = Field(default=None, sa_type=pg_enum(AccomodationType, 'accomodation_type'))
    tenancy_status: Optional[TenancyStatusType] = Field(default=None, sa_type=pg_enum(TenancyStatusType, 'tenancy_status_type'), description='Whether the person rents as main tenant (Hauptmieter) or as subtenant (Untermieter)')
    rent_total: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    hot_water_costs: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    heating_costs: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    cable_tv_costs: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    number_of_rooms: Optional[int] = None
    living_area: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    persons_in_household_count: Optional[int] = None
    bank_name: Optional[str] = Field(default=None, max_length=255)
    account_holder: Optional[str] = Field(default=None, max_length=255)
    iban: Optional[str] = Field(default=None, max_length=50)
    has_disability_id: Optional[bool] = None
    disability_valid_until: Optional[datetime.date] = None
    merkzeichen: Optional[DisabilityMerkzeichenType] = Field(default=None, sa_type=pg_enum(DisabilityMerkzeichenType, 'disability_merkzeichen_type'), description='The Merkzeichen (letter code) on the severe disability card, e.g. G, aG, H, Bl')
    disability_application_pending: Optional[bool] = None
    nationality: Optional[str] = Field(default=None, max_length=255)
    second_nationality: Optional[str] = Field(default=None, max_length=255)
    street: Optional[str] = Field(default=None, max_length=255)
    house_number: Optional[str] = Field(default=None, max_length=20)
    zip_code: Optional[str] = Field(default=None, max_length=10)
    city: Optional[str] = Field(default=None, max_length=255)
    state: Optional[str] = Field(default=None, max_length=255)
    birth_name: Optional[str] = Field(default=None, max_length=255)
    residence_status: Optional[str] = Field(default=None, max_length=255)
    identification_numbers: Optional[str] = Field(default=None, max_length=255, description='National personal identification number of the person\'s country of origin, if any')
    tax_id: Optional[str] = Field(default=None, max_length=255)
    monthly_income: Optional[decimal.Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    has_assets: Optional[bool] = None
    assets_description: Optional[str] = Field(default=None, max_length=1000, sa_type=Text)
    has_costly_medical_nutrition: Optional[bool] = None
    has_applied_for_benefits_awaiting_decision: Optional[bool] = None
    benefits_awaiting_decision_type: Optional[str] = Field(default=None, max_length=255)
    benefits_awaiting_decision_application_date: Optional[datetime.date] = None
    benefits_awaiting_decision_office: Optional[str] = Field(default=None, max_length=255)
    benefits_awaiting_decision_reference: Optional[str] = Field(default=None, max_length=255)
    are_one_time_payments_expected: Optional[bool] = None
    one_time_payments_expected_type: Optional[str] = Field(default=None, max_length=255)
    one_time_payments_expected_amount: Optional[decimal.Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    one_time_payments_expected_date: Optional[datetime.date] = None
    bic: Optional[str] = Field(default=None, max_length=11, schema_extra={"pattern": r"^[a-zA-Z]{6}[a-zA-Z0-9]{2}([a-zA-Z0-9]{3})?$"})
    sublet_room_count: Optional[int] = None
    sublet_rent_income: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    rent_paid_until: Optional[datetime.date] = None
    landlord_name: Optional[str] = Field(default=None, max_length=255)
    heating_type: Optional[str] = Field(default=None, max_length=255)
    free_housing_right_holder: Optional[str] = Field(default=None, max_length=255)
    is_care_dependent: Optional[bool] = None
    inpatient_facility_move_in_date: Optional[datetime.date] = None
    inpatient_facility_last_residence: Optional[str] = Field(default=None, max_length=255)
    reduced_work_capacity_start_date: Optional[datetime.date] = None
    reduced_work_capacity_end_date: Optional[datetime.date] = None
    reduced_work_capacity_reason: Optional[str] = Field(default=None, sa_type=Text)
    email: Optional[str] = Field(default=None, max_length=255)
    license_plate: Optional[str] = Field(default=None, max_length=20)
    is_student_or_trainee: Optional[bool] = None
    professional_expenses: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    has_childcare_expenses: Optional[bool] = None
    is_subsidized_housing: Optional[bool] = None
    has_other_residence: Optional[bool] = None
    has_secondary_residence: Optional[bool] = None
    has_garage_costs: Optional[bool] = None
    garage_costs: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    has_household_energy_costs: Optional[bool] = None
    household_energy_costs: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    is_living_area_used_commercially: Optional[bool] = None
    commercially_used_area_sqm: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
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
    apartment_floor_location: Optional[str] = Field(default=None, max_length=255)
    resident_in_berlin_since: Optional[datetime.date] = None
    resident_in_district_since: Optional[datetime.date] = None
    previous_address: Optional[str] = Field(default=None, max_length=255)
    rent_arrears_period: Optional[str] = Field(default=None, max_length=255)
    rent_arrears_amount: Optional[decimal.Decimal] = Field(default=None, ge=0, sa_type=MONEY_NONNEG)
    tenancy_terminated_on: Optional[datetime.date] = None
    sublet_unrentable_reason: Optional[str] = Field(default=None, max_length=255)
    inpatient_facility_assigned_until: Optional[datetime.date] = None
    care_level: Optional[CareLevelType] = Field(default=None, sa_type=pg_enum(CareLevelType, 'care_level_type'))
    can_work_at_least_3h_daily: Optional[bool] = Field(default=None, description='The person\'s own estimate whether they could work at least 3 hours a day on the general labour market')
    work_scope_and_type: Optional[str] = Field(default=None, max_length=255)
    employer_name: Optional[str] = Field(default=None, max_length=255)
    education_or_study_subject: Optional[str] = Field(default=None, max_length=255)
    employment_office_customer_number: Optional[str] = Field(default=None, max_length=255)
    commute_distance_km: Optional[decimal.Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    has_child_with_substantial_income: Optional[bool] = Field(default=None, description='Whether one of the person\'s children has an income of 100,000 EUR a year or more')
    have_parents_substantial_joint_income: Optional[bool] = Field(default=None, description='Whether the person\'s parents together have an income of 100,000 EUR a year or more')
    landlord_address: Optional[str] = Field(default=None, max_length=255)
    main_tenant_name: Optional[str] = Field(default=None, max_length=255)
    vehicle_make: Optional[str] = Field(default=None, max_length=255)
    vehicle_year: Optional[str] = Field(default=None, max_length=4)
    azr_number: Optional[str] = Field(default=None, max_length=12, description='Ausländerzentralregister number (AZR-Nummer), only for foreign nationals who have one')
    has_unavoidable_special_need: Optional[bool] = None
    was_self_employed_last_5_years: Optional[bool] = None
    received_wage_replacement_last_5_years: Optional[bool] = None
    did_military_or_voluntary_service_last_5_years: Optional[bool] = None
    cared_for_relatives_last_5_years: Optional[bool] = None
    attends_school: Optional[bool] = None
    claims_pregnancy_additional_need: Optional[bool] = None
    costly_nutrition_person_names: Optional[str] = Field(default=None, sa_type=Text)
    divorce_before_1977_fault: Optional[str] = Field(default=None, max_length=255)
    divorce_case_number: Optional[str] = Field(default=None, max_length=255)
    divorce_court: Optional[str] = Field(default=None, max_length=255)
    divorce_date: Optional[datetime.date] = None
    expecting_mother_due_date: Optional[datetime.date] = None
    expecting_mother_first_name: Optional[str] = Field(default=None, max_length=255)
    expecting_mother_last_name: Optional[str] = Field(default=None, max_length=255)
    father_address: Optional[str] = Field(default=None, max_length=255)
    father_employer: Optional[str] = Field(default=None, max_length=255)
    father_name: Optional[str] = Field(default=None, max_length=255)
    father_occupation: Optional[str] = Field(default=None, max_length=255)
    former_spouse_address: Optional[str] = Field(default=None, max_length=255)
    former_spouse_date_of_birth: Optional[datetime.date] = None
    former_spouse_date_of_death: Optional[datetime.date] = None
    former_spouse_name: Optional[str] = Field(default=None, max_length=255)
    former_spouse_no_pension_contributions_reason: Optional[str] = Field(default=None, max_length=255)
    former_spouse_paid_pension_contributions: Optional[bool] = None
    former_spouse_pension_insurer: Optional[str] = Field(default=None, max_length=255)
    furnished_sublet_rent_income: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    furnished_sublet_room_count: Optional[int] = None
    further_gifted_assets: Optional[bool] = None
    had_rent_debts_before: Optional[bool] = None
    has_applied_for_sgb2_benefits: Optional[bool] = None
    has_maintenance_proceedings: Optional[bool] = None
    has_motor_vehicle: Optional[bool] = None
    has_no_income: Optional[bool] = None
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
    id_document_issuing_authority: Optional[str] = Field(default=None, max_length=255)
    id_document_valid_until: Optional[datetime.date] = None
    landlord_not_willing_reasons: Optional[str] = Field(default=None, sa_type=Text)
    landlord_willing_to_continue: Optional[bool] = None
    lost_home_over_rent_debts: Optional[bool] = None
    lost_home_when: Optional[str] = Field(default=None, max_length=255)
    lost_home_where: Optional[str] = Field(default=None, max_length=255)
    main_tenant_relationship: Optional[MainTenantRelationshipType] = Field(default=None, sa_type=pg_enum(MainTenantRelationshipType, 'main_tenant_relationship_type'))
    maintenance_last_payment: Optional[str] = Field(default=None, max_length=255)
    maintenance_order_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    maintenance_order_court_and_case_number: Optional[str] = Field(default=None, max_length=255)
    maintenance_ordered_by_court: Optional[bool] = None
    maintenance_payment_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    maintenance_proceedings_kind: Optional[MaintenanceProceedingsKind] = Field(default=None, sa_type=pg_enum(MaintenanceProceedingsKind, 'maintenance_proceedings_kind'))
    maintenance_waiver_kind: Optional[MaintenanceWaiverKind] = Field(default=None, sa_type=pg_enum(MaintenanceWaiverKind, 'maintenance_waiver_kind'))
    marital_status_since: Optional[datetime.date] = None
    mortgage_admin_surcharge_monthly: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    mortgage_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    mortgage_creditor: Optional[str] = Field(default=None, max_length=255)
    mortgage_interest_monthly: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    mortgage_interest_rate: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    mortgage_repayment_monthly: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    mother_address: Optional[str] = Field(default=None, max_length=255)
    mother_employer: Optional[str] = Field(default=None, max_length=255)
    mother_name: Optional[str] = Field(default=None, max_length=255)
    mother_occupation: Optional[str] = Field(default=None, max_length=255)
    other_information: Optional[str] = Field(default=None, sa_type=Text)
    other_termination_reasons: Optional[str] = Field(default=None, sa_type=Text)
    parental_maintenance_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    parental_maintenance_authority: Optional[str] = Field(default=None, max_length=255)
    parental_maintenance_case_number: Optional[str] = Field(default=None, max_length=255)
    parental_maintenance_last_payment: Optional[str] = Field(default=None, max_length=255)
    parental_maintenance_set: Optional[bool] = None
    parental_maintenance_set_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    parental_maintenance_title_kind: Optional[MaintenanceTitleKind] = Field(default=None, sa_type=pg_enum(MaintenanceTitleKind, 'maintenance_title_kind'))
    paternity_established: Optional[bool] = None
    previous_rent_debts_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    previous_rent_debts_covered_by: Optional[str] = Field(default=None, max_length=255)
    previous_rent_debts_when: Optional[str] = Field(default=None, max_length=255)
    private_maintenance_agreement_amount_or_kind: Optional[str] = Field(default=None, max_length=255)
    private_maintenance_agreement_lawyer: Optional[str] = Field(default=None, max_length=255)
    property_address: Optional[str] = Field(default=None, max_length=255)
    property_assessed_value: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_capital_levy: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_capitalised_bvg_basic_pension: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_chimney_sweep: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_drainage: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_fire_insurance: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_liability_insurance: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_mortgage_profit_levy: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_property_tax: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_street_cleaning: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_waste_collection: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_charge_water_supply: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_co_owners: Optional[str] = Field(default=None, max_length=255)
    property_living_area: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    property_market_value: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    property_number_of_rooms: Optional[int] = None
    property_plot_area: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    property_tenants: Optional[str] = Field(default=None, max_length=255)
    receives_citizens_benefit: Optional[bool] = None
    receives_housing_benefit: Optional[bool] = None
    receives_integration_assistance: Optional[bool] = None
    receives_maintenance_allowance: Optional[bool] = None
    receives_parental_maintenance: Optional[bool] = None
    receives_unemployment_benefit: Optional[bool] = None
    reduced_work_capacity_is_permanent: Optional[bool] = None
    rent_debt_assumption_application_date: Optional[datetime.date] = None
    rent_debt_assumption_applied_at_employment_agency: Optional[bool] = None
    rent_debt_assumption_status: Optional[RentDebtAssumptionStatus] = Field(default=None, sa_type=pg_enum(RentDebtAssumptionStatus, 'rent_debt_assumption_status'))
    rent_debt_instalments_impossible_reason: Optional[str] = Field(default=None, sa_type=Text)
    rent_debt_landlord_action: Optional[RentDebtLandlordAction] = Field(default=None, sa_type=pg_enum(RentDebtLandlordAction, 'rent_debt_landlord_action'))
    rent_debt_landlord_action_date: Optional[datetime.date] = None
    rent_debt_reason: Optional[str] = Field(default=None, sa_type=Text)
    rent_debt_remarks: Optional[str] = Field(default=None, sa_type=Text)
    school_address: Optional[str] = Field(default=None, max_length=255)
    school_name: Optional[str] = Field(default=None, max_length=255)
    sublet_status: Optional[SubletStatusType] = Field(default=None, sa_type=pg_enum(SubletStatusType, 'sublet_status_type'), description='Whether part of the home is sublet, could be sublet, or cannot be sublet')
    utility_arrears_kind: Optional[str] = Field(default=None, max_length=255)
    vehicle_holder: Optional[str] = Field(default=None, max_length=255)
    # Anlage 2 of the Grundsicherung application, asked of every non-German in the household
    asylum_applied_on: Optional[datetime.date] = None
    asylum_lawsuit_filed_on: Optional[datetime.date] = None
    asylum_lawyer: Optional[str] = Field(default=None, max_length=255)
    asylum_office: Optional[str] = Field(default=None, max_length=255)
    asylum_rejected_on: Optional[datetime.date] = None
    asylum_status: Optional[AsylumStatusType] = Field(default=None, sa_type=pg_enum(AsylumStatusType, 'asylum_status_type'))
    declaration_of_commitment_period: Optional[str] = Field(default=None, max_length=255)
    declaration_of_commitment_sponsor: Optional[str] = Field(default=None, max_length=255)
    employment_permission: Optional[EmploymentPermissionType] = Field(default=None, sa_type=pg_enum(EmploymentPermissionType, 'employment_permission_type'))
    employment_permission_issued_by: Optional[str] = Field(default=None, max_length=255)
    employment_permission_valid_until: Optional[datetime.date] = None
    has_declaration_of_commitment: Optional[bool] = None
    last_entry_date: Optional[datetime.date] = None
    last_habitual_residence_abroad: Optional[str] = Field(default=None, max_length=255)
    previous_stays_in_germany: Optional[str] = Field(default=None, max_length=255)
    reasons_for_stay: Optional[str] = Field(default=None, sa_type=Text)
    residence_document_issued_by: Optional[str] = Field(default=None, max_length=255)
    residence_document_kind: Optional[ResidenceDocumentKind] = Field(default=None, sa_type=pg_enum(ResidenceDocumentKind, 'residence_document_kind'))
    residence_document_lawsuit_filed_on: Optional[datetime.date] = None
    residence_document_lawyer: Optional[str] = Field(default=None, max_length=255)
    residence_document_valid_until: Optional[datetime.date] = None
    travel_document_issued_by: Optional[str] = Field(default=None, max_length=255)
    travel_document_issued_on: Optional[datetime.date] = None
    travel_document_kind: Optional[TravelDocumentKind] = Field(default=None, sa_type=pg_enum(TravelDocumentKind, 'travel_document_kind'))
    travel_document_number: Optional[str] = Field(default=None, max_length=255)
    travel_document_valid_until: Optional[datetime.date] = None


    @field_validator("iban", "bic", mode="before")
    @classmethod
    def _without_spaces_upper_case(cls, value: Optional[str]) -> Optional[str]:
        return "".join(value.split()).upper() if isinstance(value, str) else value


class UsersCreate(UsersBase):
    pass


class UsersPublic(UsersBase):
    id: uuid.UUID
    phone_number: Optional[str] = Field(default=None, max_length=32)
    district: Optional[str] = Field(default=None, max_length=255)
    monthly_expenses_total: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)


class UsersUpdate(UsersBase):
    pass


class Users(UsersBase, table=True):
    __table_args__ = (
        CheckConstraint('previous_benefits_start_date IS NULL OR previous_benefits_end_date IS NULL OR previous_benefits_end_date >= previous_benefits_start_date', name='users_previous_benefits_period'),
        CheckConstraint('inpatient_facility_move_in_date IS NULL OR inpatient_facility_assigned_until IS NULL OR inpatient_facility_assigned_until >= inpatient_facility_move_in_date', name='users_facility_period'),
        UniqueConstraint('authentik_id', name='users_authentik_id_key'),
        UniqueConstraint('phone_number', name='users_phone_number_key'),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    created_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    authentik_id: Optional[str] = Field(default=None, max_length=255)
    fcm_token: Optional[str] = Field(default=None, max_length=512)
    demo_seed_fixture_hash: Optional[str] = Field(default=None, max_length=64)
    phone_number: Optional[str] = Field(default=None, max_length=32)
    district: Optional[str] = Field(default=None, max_length=255)
    monthly_expenses_total: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)

    conversations: list['Conversations'] = Relationship(back_populates='fk_user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    user_applications: list['UserApplications'] = Relationship(back_populates='fk_user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    user_tutorial_states: list['UserTutorialStates'] = Relationship(back_populates='user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    associated_persons: list['AssociatedPersons'] = Relationship(back_populates='user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    asset_entries: list['AssetEntries'] = Relationship(back_populates='user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    benefit_claim_entries: list['BenefitClaimEntries'] = Relationship(back_populates='user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    expense_entries: list['ExpenseEntries'] = Relationship(back_populates='user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    income_entries: list['IncomeEntries'] = Relationship(back_populates='user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    user_documents: list['UserDocuments'] = Relationship(back_populates='fk_user', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})


class AssociatedPersonsBase(SQLModel):
    association_type: AssociationType = Field(sa_type=pg_enum(AssociationType, 'association_type'))
    lives_in_household: bool = Field(default=True, sa_column_kwargs={'server_default': text('true')})
    sort_order: int = Field(default=0, sa_column_kwargs={'server_default': text('0')})
    first_name: Optional[str] = Field(default=None, max_length=255)
    last_name: Optional[str] = Field(default=None, max_length=255)
    birth_name: Optional[str] = Field(default=None, max_length=255)
    date_of_birth: Optional[datetime.date] = None
    place_of_birth: Optional[str] = Field(default=None, max_length=255)
    legal_gender: Optional[GenderType] = Field(default=None, sa_type=pg_enum(GenderType, 'gender_type'))
    marital_status: Optional[MaritalStatusType] = Field(default=None, sa_type=pg_enum(MaritalStatusType, 'marital_status_type'))
    nationality: Optional[str] = Field(default=None, schema_extra={"pattern": r"^[A-Z]{2}$"}, sa_type=ISO_COUNTRY)
    second_nationality: Optional[str] = Field(default=None, schema_extra={"pattern": r"^[A-Z]{2}$"}, sa_type=ISO_COUNTRY)
    relationship_to_applicant: Optional[str] = Field(default=None, max_length=255)
    employment_status: Optional[str] = Field(default=None, max_length=255)
    monthly_income: Optional[decimal.Decimal] = Field(default=None, ge=0, sa_type=MONEY_NONNEG)
    monthly_pension_income: Optional[decimal.Decimal] = Field(default=None, ge=0, sa_type=MONEY_NONNEG)
    has_own_income: Optional[bool] = None
    is_alimony_obligated: Optional[bool] = None
    is_german_citizen: Optional[bool] = None
    id_document_issuing_authority: Optional[str] = Field(default=None, max_length=255)
    id_document_valid_until: Optional[datetime.date] = None
    has_guardian: Optional[bool] = None
    has_custodian: Optional[bool] = None
    displaced_status: Optional[DisplacedStatusType] = Field(default=None, sa_type=pg_enum(DisplacedStatusType, 'displaced_status_type'))
    displaced_issued_on: Optional[datetime.date] = None
    displaced_issued_by: Optional[str] = Field(default=None, max_length=255)
    has_received_previous_benefits: Optional[bool] = None
    previous_benefits_authority: Optional[str] = Field(default=None, max_length=255)
    previous_benefits_start_date: Optional[datetime.date] = None
    previous_benefits_end_date: Optional[datetime.date] = None
    previous_benefits_ref_no: Optional[str] = Field(default=None, max_length=255)
    has_disability_id: Optional[bool] = None
    disability_valid_until: Optional[datetime.date] = None
    merkzeichen: Optional[DisabilityMerkzeichenType] = Field(default=None, sa_type=pg_enum(DisabilityMerkzeichenType, 'disability_merkzeichen_type'))
    disability_application_pending: Optional[bool] = None
    social_security_type: Optional[SocialSecurityTypeType] = Field(default=None, sa_type=pg_enum(SocialSecurityTypeType, 'social_security_type_type'))
    health_insurance_provider: Optional[str] = Field(default=None, max_length=255)
    health_insurance_status: Optional[HealthInsuranceStatusType] = Field(default=None, sa_type=pg_enum(HealthInsuranceStatusType, 'health_insurance_status_type'))
    pension_insurance_provider: Optional[str] = Field(default=None, max_length=255)
    pension_insurance_no: Optional[str] = Field(default=None, max_length=255)
    is_care_dependent: Optional[bool] = None
    care_level: Optional[CareLevelType] = Field(default=None, sa_type=pg_enum(CareLevelType, 'care_level_type'))
    has_inpatient_facility_accommodation: Optional[bool] = None
    inpatient_facility_assigned_from: Optional[datetime.date] = None
    inpatient_facility_assigned_until: Optional[datetime.date] = None
    inpatient_facility_last_residence: Optional[str] = Field(default=None, max_length=255)
    has_permanent_reduction_in_earning_capacity: Optional[bool] = None
    reduced_work_capacity_is_permanent: Optional[bool] = None
    reduced_work_capacity_start_date: Optional[datetime.date] = None
    reduced_work_capacity_end_date: Optional[datetime.date] = None
    reduced_work_capacity_reason: Optional[str] = Field(default=None, sa_type=Text)
    can_work_at_least_3h_daily: Optional[bool] = None
    work_scope_and_type: Optional[str] = Field(default=None, max_length=255)
    employer_name: Optional[str] = Field(default=None, max_length=255)
    is_student_or_trainee: Optional[bool] = None
    education_or_study_subject: Optional[str] = Field(default=None, max_length=255)
    employment_office_customer_number: Optional[str] = Field(default=None, max_length=255)
    commute_distance_km: Optional[decimal.Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    has_applied_for_sgb2_benefits: Optional[bool] = None
    has_applied_for_asylum_benefits: Optional[bool] = None
    has_child_with_substantial_income: Optional[bool] = None
    have_parents_substantial_joint_income: Optional[bool] = None
    has_no_income: Optional[bool] = None
    # Anlage 2 of the Grundsicherung application, asked of every non-German in the household
    asylum_applied_on: Optional[datetime.date] = None
    asylum_lawsuit_filed_on: Optional[datetime.date] = None
    asylum_lawyer: Optional[str] = Field(default=None, max_length=255)
    asylum_office: Optional[str] = Field(default=None, max_length=255)
    asylum_rejected_on: Optional[datetime.date] = None
    asylum_status: Optional[AsylumStatusType] = Field(default=None, sa_type=pg_enum(AsylumStatusType, 'asylum_status_type'))
    declaration_of_commitment_period: Optional[str] = Field(default=None, max_length=255)
    declaration_of_commitment_sponsor: Optional[str] = Field(default=None, max_length=255)
    employment_permission: Optional[EmploymentPermissionType] = Field(default=None, sa_type=pg_enum(EmploymentPermissionType, 'employment_permission_type'))
    employment_permission_issued_by: Optional[str] = Field(default=None, max_length=255)
    employment_permission_valid_until: Optional[datetime.date] = None
    has_declaration_of_commitment: Optional[bool] = None
    last_entry_date: Optional[datetime.date] = None
    last_habitual_residence_abroad: Optional[str] = Field(default=None, max_length=255)
    previous_stays_in_germany: Optional[str] = Field(default=None, max_length=255)
    reasons_for_stay: Optional[str] = Field(default=None, sa_type=Text)
    residence_document_issued_by: Optional[str] = Field(default=None, max_length=255)
    residence_document_kind: Optional[ResidenceDocumentKind] = Field(default=None, sa_type=pg_enum(ResidenceDocumentKind, 'residence_document_kind'))
    residence_document_lawsuit_filed_on: Optional[datetime.date] = None
    residence_document_lawyer: Optional[str] = Field(default=None, max_length=255)
    residence_document_valid_until: Optional[datetime.date] = None
    travel_document_issued_by: Optional[str] = Field(default=None, max_length=255)
    travel_document_issued_on: Optional[datetime.date] = None
    travel_document_kind: Optional[TravelDocumentKind] = Field(default=None, sa_type=pg_enum(TravelDocumentKind, 'travel_document_kind'))
    travel_document_number: Optional[str] = Field(default=None, max_length=255)
    travel_document_valid_until: Optional[datetime.date] = None


    @field_validator("date_of_birth")
    @classmethod
    def _date_of_birth_is_plausible(cls, value: Optional[datetime.date]) -> Optional[datetime.date]:
        """Mirrors the `associated_persons_dob_plausible` CHECK, so a typo'd year is a 422, not a 500."""
        if value is not None and not (datetime.date(1900, 1, 1) <= value <= datetime.date.today()):
            raise ValueError("must be between 1900-01-01 and today")
        return value


class AssociatedPersonsCreate(AssociatedPersonsBase):
    pass


class AssociatedPersonsPublic(AssociatedPersonsBase):
    id: uuid.UUID
    monthly_expenses_total: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)


class AssociatedPersonsUpdate(AssociatedPersonsBase):
    association_type: Optional[AssociationType] = None
    lives_in_household: Optional[bool] = None
    sort_order: Optional[int] = None


class AssociatedPersons(AssociatedPersonsBase, table=True):
    __tablename__ = 'associated_persons'
    __table_args__ = (
        CheckConstraint("date_of_birth IS NULL OR date_of_birth >= '1900-01-01'::date AND date_of_birth <= CURRENT_DATE", name='associated_persons_dob_plausible'),
        CheckConstraint('inpatient_facility_assigned_from IS NULL OR inpatient_facility_assigned_until IS NULL OR inpatient_facility_assigned_until >= inpatient_facility_assigned_from', name='associated_persons_facility_period'),
        CheckConstraint('previous_benefits_start_date IS NULL OR previous_benefits_end_date IS NULL OR previous_benefits_end_date >= previous_benefits_start_date', name='associated_persons_previous_benefits_period'),
        CheckConstraint('reduced_work_capacity_start_date IS NULL OR reduced_work_capacity_end_date IS NULL OR reduced_work_capacity_end_date >= reduced_work_capacity_start_date', name='associated_persons_work_capacity_period'),
        Index('associated_persons_user_id_idx', 'user_id', 'sort_order'),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    
    created_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    
    monthly_expenses_total: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)

    user: 'Users' = Relationship(back_populates='associated_persons')
    asset_entries: list['AssetEntries'] = Relationship(back_populates='person', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    benefit_claim_entries: list['BenefitClaimEntries'] = Relationship(back_populates='person', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    expense_entries: list['ExpenseEntries'] = Relationship(back_populates='person', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})
    income_entries: list['IncomeEntries'] = Relationship(back_populates='person', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})


class ConversationsBase(SQLModel):
    status: ConversationStatusType = Field(default=ConversationStatusType.IN_PROGRESS, sa_type=pg_enum(ConversationStatusType, 'conversation_status_type'), sa_column_kwargs={'server_default': text("'in_progress'::conversation_status_type")})
    application_type: Optional[str] = Field(default=None, max_length=255)

class ConversationsPublic(ConversationsBase):
    pass


class Conversations(ConversationsBase, table=True):
    id: uuid.UUID = Field(primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    fk_user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    
    created_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})

    fk_user: 'Users' = Relationship(back_populates='conversations')
    conversation_messages: list['ConversationMessages'] = Relationship(back_populates='fk_conversation', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})


class UserApplications(SQLModel, table=True):
    __tablename__ = 'user_applications'

    application_id: uuid.UUID = Field(primary_key=True)
    fk_user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    form_type: str = Field(max_length=255)
    status: Optional[StatusType] = Field(default=None, sa_type=pg_enum(StatusType, 'status_type'), sa_column_kwargs={'server_default': text("'in_progress'::status_type")})
    form_data: Optional[object] = Field(default=None, sa_type=JSONB, sa_column_kwargs={'server_default': text("'{}'::jsonb")})
    created_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    last_reminded_at: Optional[datetime.datetime] = None

    fk_user: 'Users' = Relationship(back_populates='user_applications')
    user_documents: list['UserDocuments'] = Relationship(back_populates='fk_application', sa_relationship_kwargs={'cascade': 'all, delete-orphan'})


class PersonRowCreate(SQLModel):
    """A money row on write names its person by `sort_order`, None for the applicant: a person written
    in the same request has no id yet."""

    person_sort_order: Optional[int] = None


class UserTutorialStatesBase(SQLModel):
    status: TutorialStatusType = Field(default=TutorialStatusType.IN_PROGRESS, sa_type=pg_enum(TutorialStatusType, 'tutorial_status_type'), sa_column_kwargs={'server_default': text("'in_progress'::tutorial_status_type")})
    current_step: Optional[str] = Field(default=None, max_length=255)


class UserTutorialStatesCreate(UserTutorialStatesBase):
    tutorial_id: uuid.UUID
    status: TutorialStatusType


class UserTutorialStatesPublic(UserTutorialStatesBase):
    user_id: uuid.UUID


class UserTutorialStatesUpdate(UserTutorialStatesBase):
    status: Optional[TutorialStatusType] = None


class UserTutorialStates(UserTutorialStatesBase, table=True):
    __tablename__ = 'user_tutorial_states'

    user_id: uuid.UUID = Field(primary_key=True, foreign_key='users.id', ondelete='CASCADE')
    tutorial_id: uuid.UUID = Field(primary_key=True, foreign_key='cms_tutorials.id', ondelete='CASCADE')
    updated_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})

    tutorial: 'CmsTutorials' = Relationship(back_populates='user_tutorial_states')
    user: 'Users' = Relationship(back_populates='user_tutorial_states')


class AssetEntriesBase(SQLModel):
    asset_type: AssetType = Field(sa_type=pg_enum(AssetType, 'asset_type'))
    amount: Optional[decimal.Decimal] = Field(default=None, ge=0, sa_type=MONEY_NONNEG)
    description: Optional[str] = Field(default=None, sa_type=Text)


class AssetEntriesCreate(AssetEntriesBase, PersonRowCreate):
    pass


class AssetEntriesPublic(AssetEntriesBase):
    id: uuid.UUID
    user_id: uuid.UUID
    person_id: Optional[uuid.UUID]


class AssetEntriesUpdate(AssetEntriesBase):
    asset_type: Optional[AssetType] = None


class AssetEntries(AssetEntriesBase, table=True):
    __tablename__ = 'asset_entries'
    __table_args__ = (
        Index('asset_entries_applicant_type_idx', 'user_id', 'asset_type', postgresql_where='(person_id IS NULL)', unique=True),
        Index('asset_entries_person_type_idx', 'person_id', 'asset_type', postgresql_where='(person_id IS NOT NULL)', unique=True),
        Index('asset_entries_user_id_idx', 'user_id')
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    created_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    person_id: Optional[uuid.UUID] = Field(default=None, foreign_key='associated_persons.id', ondelete='CASCADE')

    person: Optional['AssociatedPersons'] = Relationship(back_populates='asset_entries')
    user: 'Users' = Relationship(back_populates='asset_entries')


class BenefitClaimEntriesBase(SQLModel):
    claim_kind: BenefitClaimKind = Field(sa_type=pg_enum(BenefitClaimKind, 'benefit_claim_kind'))
    sort_order: int = Field(default=0, sa_column_kwargs={'server_default': text('0')})
    benefit_type: Optional[str] = Field(default=None, max_length=255)
    event_date: Optional[datetime.date] = None
    amount: Optional[decimal.Decimal] = Field(default=None, ge=0, sa_type=MONEY_NONNEG)
    office_reference: Optional[str] = Field(default=None, max_length=255)


class BenefitClaimEntriesCreate(BenefitClaimEntriesBase, PersonRowCreate):
    pass


class BenefitClaimEntriesPublic(BenefitClaimEntriesBase):
    id: uuid.UUID
    user_id: uuid.UUID
    person_id: Optional[uuid.UUID]


class BenefitClaimEntriesUpdate(BenefitClaimEntriesBase):
    claim_kind: Optional[BenefitClaimKind] = None
    sort_order: Optional[int] = None


class BenefitClaimEntries(BenefitClaimEntriesBase, table=True):
    __tablename__ = 'benefit_claim_entries'
    __table_args__ = (
        Index('benefit_claim_entries_lookup_idx', 'user_id', 'claim_kind', 'sort_order'),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    created_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    person_id: Optional[uuid.UUID] = Field(default=None, foreign_key='associated_persons.id', ondelete='CASCADE')
    benefit_type: Optional[str] = Field(default=None, max_length=255)
    event_date: Optional[datetime.date] = None
    amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    office_reference: Optional[str] = Field(default=None, max_length=255)

    person: Optional['AssociatedPersons'] = Relationship(back_populates='benefit_claim_entries')
    user: 'Users' = Relationship(back_populates='benefit_claim_entries')


class ConversationMessagesBase(SQLModel):
    message_role: ChatMessageRoleType = Field(sa_type=pg_enum(ChatMessageRoleType, 'chat_message_role_type'))
    content: Optional[str] = Field(default=None, sa_type=Text)
    message_metadata: Optional[object] = Field(default=None, sa_type=JSONB, sa_column_kwargs={'server_default': text("'{}'::jsonb")})


class ConversationMessagesPublic(ConversationMessagesBase):
    id: uuid.UUID


class ConversationMessages(ConversationMessagesBase, table=True):
    __tablename__ = 'conversation_messages'
    __table_args__ = (
        Index('idx_messages_conversation_created', 'fk_conversation_id', 'created_at'),
    )

    id: uuid.UUID = Field(primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    fk_conversation_id: uuid.UUID = Field(foreign_key='conversations.id', ondelete='CASCADE')
    created_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})

    fk_conversation: 'Conversations' = Relationship(back_populates='conversation_messages')


class ExpenseEntriesBase(SQLModel):
    expense_type: ExpenseType = Field(sa_type=pg_enum(ExpenseType, 'expense_type'))
    monthly_amount: Optional[decimal.Decimal] = Field(default=None, ge=0, sa_type=MONEY_NONNEG)
    note: Optional[str] = Field(default=None, max_length=255)


class ExpenseEntriesCreate(ExpenseEntriesBase, PersonRowCreate):
    pass


class ExpenseEntriesPublic(ExpenseEntriesBase):
    id: uuid.UUID
    user_id: uuid.UUID
    person_id: Optional[uuid.UUID]


class ExpenseEntriesUpdate(ExpenseEntriesBase):
    expense_type: Optional[ExpenseType] = None


class ExpenseEntries(ExpenseEntriesBase, table=True):
    __tablename__ = 'expense_entries'
    __table_args__ = (
        Index('expense_entries_applicant_type_idx', 'user_id', 'expense_type', postgresql_where='(person_id IS NULL)', unique=True),
        Index('expense_entries_person_type_idx', 'person_id', 'expense_type', postgresql_where='(person_id IS NOT NULL)', unique=True),
        Index('expense_entries_user_id_idx', 'user_id')
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    created_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    person_id: Optional[uuid.UUID] = Field(default=None, foreign_key='associated_persons.id', ondelete='CASCADE')
    monthly_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    note: Optional[str] = Field(default=None, max_length=255)

    person: Optional['AssociatedPersons'] = Relationship(back_populates='expense_entries')
    user: 'Users' = Relationship(back_populates='expense_entries')


class IncomeEntriesBase(SQLModel):
    income_type: IncomeType = Field(sa_type=pg_enum(IncomeType, 'income_type'))
    monthly_amount: Optional[decimal.Decimal] = Field(default=None, ge=0, sa_type=MONEY_NONNEG)
    awarding_office: Optional[str] = Field(default=None, max_length=255)
    reference_no: Optional[str] = Field(default=None, max_length=255)


class IncomeEntriesCreate(IncomeEntriesBase, PersonRowCreate):
    pass


class IncomeEntriesPublic(IncomeEntriesBase):
    id: uuid.UUID
    user_id: uuid.UUID
    person_id: Optional[uuid.UUID]


class IncomeEntriesUpdate(IncomeEntriesBase):
    income_type: Optional[IncomeType] = None


class IncomeEntries(IncomeEntriesBase, table=True):
    __tablename__ = 'income_entries'
    __table_args__ = (
        Index('income_entries_applicant_type_idx', 'user_id', 'income_type', postgresql_where='(person_id IS NULL)', unique=True),
        Index('income_entries_person_type_idx', 'person_id', 'income_type', postgresql_where='(person_id IS NOT NULL)', unique=True),
        Index('income_entries_user_id_idx', 'user_id')
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    created_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, nullable=False, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    person_id: Optional[uuid.UUID] = Field(default=None, foreign_key='associated_persons.id', ondelete='CASCADE')
    monthly_amount: Optional[decimal.Decimal] = Field(default=None, sa_type=MONEY_NONNEG)
    awarding_office: Optional[str] = Field(default=None, max_length=255)
    reference_no: Optional[str] = Field(default=None, max_length=255)

    person: Optional['AssociatedPersons'] = Relationship(back_populates='income_entries')
    user: 'Users' = Relationship(back_populates='income_entries')


class UserDocumentsBase(SQLModel):
    document_type: str = Field(max_length=255)
    status: DocumentStatusType = Field(default=DocumentStatusType.PROCESSING, sa_type=pg_enum(DocumentStatusType, 'document_status_type'), sa_column_kwargs={'server_default': text("'processing'::document_status_type")})
    confidence_score: Optional[decimal.Decimal] = Field(default=None, max_digits=10, decimal_places=2)


class UserDocumentsPublic(UserDocumentsBase):
    document_id: uuid.UUID



class UserDocuments(UserDocumentsBase, table=True):
    __tablename__ = 'user_documents'

    document_id: uuid.UUID = Field(primary_key=True, sa_column_kwargs={'server_default': text('gen_random_uuid()')})
    fk_user_id: uuid.UUID = Field(foreign_key='users.id', ondelete='CASCADE')
    fk_application_id: uuid.UUID = Field(foreign_key='user_applications.application_id', ondelete='CASCADE')
    created_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()')})
    updated_at: Optional[datetime.datetime] = Field(default=None, sa_column_kwargs={'server_default': text('now()'), 'server_onupdate': FetchedValue()})
    fk_file_id: Optional[uuid.UUID] = Field(default=None, foreign_key='uploaded_files.id', ondelete='RESTRICT')
    raw_data: Optional[object] = Field(default=None, sa_type=JSONB)
    user_error_code: Optional[str] = Field(default=None, max_length=255)
    internal_error_log: Optional[str] = Field(default=None, sa_type=Text)

    fk_application: 'UserApplications' = Relationship(back_populates='user_documents')
    fk_file: Optional['UploadedFiles'] = Relationship(back_populates='user_documents')
    fk_user: 'Users' = Relationship(back_populates='user_documents')


class UsersPublicWithRelations(UsersPublic):
    associated_persons: list[AssociatedPersonsPublic] = []
    income_entries: list[IncomeEntriesPublic] = []
    expense_entries: list[ExpenseEntriesPublic] = []
    asset_entries: list[AssetEntriesPublic] = []
    benefit_claim_entries: list[BenefitClaimEntriesPublic] = []


class UsersUpdateWithRelations(UsersUpdate):
    """A profile write: the columns it sets, and each relation it sends replacing the stored list."""

    associated_persons: Optional[list[AssociatedPersonsCreate]] = None
    income_entries: Optional[list[IncomeEntriesCreate]] = None
    expense_entries: Optional[list[ExpenseEntriesCreate]] = None
    asset_entries: Optional[list[AssetEntriesCreate]] = None
    benefit_claim_entries: Optional[list[BenefitClaimEntriesCreate]] = None
