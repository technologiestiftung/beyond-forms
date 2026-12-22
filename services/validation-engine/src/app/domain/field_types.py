import decimal
import re
from datetime import date
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, BeforeValidator, PastDate, FutureDate, StringConstraints
from pydantic_extra_types.country import CountryAlpha2
from pydantic_extra_types.phone_numbers import PhoneNumberValidator

from app.validators.ocr_preprocessors import (
    clean_decimal_string,
    parse_date_string,
    parse_german_bool,
    normalize_gender_string,
    normalize_marital_status,
    normalize_country_code,
    remove_whitespace,
)
from beyondforms.db_schema.enums import GenderType, MaritalStatusType


NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
PhoneNumber = Annotated[str, PhoneNumberValidator(default_region="DE", number_format="E164")]
Percentage = Annotated[float, Field(ge=0.0, le=100.0)]
CareDependencyLevel = Annotated[int, Field(ge=1, le=5)]
GermanZipCode = Annotated[str, Field(pattern=r"^\d{5}$")]
GermanLicensePlate = Annotated[
    str,
    StringConstraints(
        pattern=r"^[A-ZÄÖÜ]{1,3}[- ]?[A-Z]{1,2}[- ]?[1-9][0-9]{0,3}[HE]?$", strip_whitespace=True, to_upper=True
    ),
]
Bic = Annotated[str, Field(pattern=r"^[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?$")]


def _iban_format(iban: str) -> str:
    """Country, check digits and account, of the length a German IBAN has; the check digits aren't verified, so a
    made-up IBAN passes too."""
    if iban.startswith("DE"):
        if not re.fullmatch(r"DE\d{20}", iban):
            raise ValueError("Invalid IBAN: a German IBAN has 22 characters, DE and 20 digits")
    elif not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", iban):
        raise ValueError("Invalid IBAN")
    return iban


Iban = Annotated[
    str, BeforeValidator(remove_whitespace), StringConstraints(to_upper=True), AfterValidator(_iban_format)
]

# The strict IBAN, which also verifies the check digits (MOD-97). Off while testing with made-up IBANs.
# from pydantic_extra_types.iban import IBAN
#
# def _require_string(value: object) -> object:
#     if not isinstance(value, str):
#         raise ValueError("Input should be a valid string")
#     return value
#
# # IBAN's own validator calls string methods before it checks the type, so None would crash it
# Iban = Annotated[IBAN, BeforeValidator(_require_string)]

# Rentenversicherungsnummer: area, date of birth, initial, serial and check digit, often written with spaces
PensionInsuranceNumber = Annotated[str, BeforeValidator(remove_whitespace), Field(pattern=r"^\d{8}[A-Z]\d{3}$")]

CoercedDecimal = Annotated[decimal.Decimal, BeforeValidator(clean_decimal_string)]
Money = Annotated[decimal.Decimal, BeforeValidator(clean_decimal_string), Field(ge=0)]
CoercedDate = Annotated[date, BeforeValidator(parse_date_string)]
CoercedPastDate = Annotated[PastDate, BeforeValidator(parse_date_string)]
CoercedFutureDate = Annotated[FutureDate, BeforeValidator(parse_date_string)]
CoercedBool = Annotated[bool, BeforeValidator(parse_german_bool)]
CoercedCountry = Annotated[CountryAlpha2, BeforeValidator(normalize_country_code)]
CoercedGender = Annotated[GenderType, BeforeValidator(normalize_gender_string)]
CoercedMaritalStatus = Annotated[MaritalStatusType, BeforeValidator(normalize_marital_status)]


class PostalAddress(BaseModel):
    street_name: str
    house_number: str
    city: str
    zip_code: GermanZipCode
