ALLOWED_PROFILE_FIELDS = {
    "first_name",
    "last_name",
    "date_of_birth",
    "place_of_birth",
    "legal_gender",
    "marital_status",
    "nationality",
    "second_nationality",
    "street",
    "house_number",
    "zip_code",
    "city",
    "state",
    "residence_status",
    "rent_total",
    "heating_costs",
    "hot_water_costs",
    "living_area",
    "number_of_rooms",
    "identification_numbers",
    "pension_insurance_no",
    "iban",
    "bank_name",
    "account_holder",
    "health_insurance_status",
    "health_insurance_provider",
    "is_main_tenant",
}

# OCR field name → profile column when names differ. Fields with the same name as a
# profile column sync automatically via the identity fallback in verified_fields.
OCR_TO_PROFILE_FIELD_MAP = {
    "given_names": "first_name",
    "family_name": "last_name",
    "birth_date": "date_of_birth",
    "birth_place": "place_of_birth",
    "city_of_birth": "place_of_birth",
    "sex": "legal_gender",
    "gender": "legal_gender",
    "street_name": "street",
    "postal_code": "zip_code",
    "monthly_total_rent": "rent_total",
    "monthly_rent": "rent_total",
    "monthly_heating_costs": "heating_costs",
    "square_meters": "living_area",
    "rooms": "number_of_rooms",
    "document_id": "identification_numbers",
    "card_number": "identification_numbers",
    "social_security_number": "pension_insurance_no",
    "pension_insurance_number": "pension_insurance_no",
    "amount_rent": "rent_total",
    "insurance_name": "health_insurance_provider",
    "account_holder_name": "account_holder",
}

# OCR fields holding a gross monthly pension, synced as `pension_income`: the orchestrator stores it as an income row.
# Not amount_pension from bank statements, which is the net amount paid out.
OCR_PENSION_INCOME_FIELDS = frozenset({"monthly_amount"})

ADDRESS_PROFILE_COMPONENTS = ("street", "house_number", "zip_code", "city", "state")
