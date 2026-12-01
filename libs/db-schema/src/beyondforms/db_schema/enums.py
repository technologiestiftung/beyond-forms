from enum import StrEnum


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
