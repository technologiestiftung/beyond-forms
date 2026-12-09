import re
import decimal
import datetime
from typing import Any, Optional

import pycountry
from beyondforms.db_schema.enums import GenderType, MaritalStatusType

def clean_decimal_string(val: Any) -> Optional[decimal.Decimal]:
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return decimal.Decimal(str(val))
    if isinstance(val, decimal.Decimal):
        return val
    s = str(val).strip().upper()
    s = re.sub(r"[^\d,\.\-]", "", s)
    s = re.sub(r",\-+$", ",00", s)
    s = re.sub(r"\.+$", "", s)
    if not s:
        return None
    if "," in s and "." in s:
        if s.find(".") < s.find(","):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return decimal.Decimal(s)
    except (decimal.InvalidOperation, ValueError):
        return None


def parse_date_string(val: Any) -> Any:
    if isinstance(val, datetime.datetime):
        return val.date()
    if isinstance(val, str):
        s = val.strip()
        # parse date string with support for German format
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.datetime.strptime(s, fmt).date()
            except ValueError:
                pass
    return val

def remove_whitespace(val: Any) -> Any:
    return re.sub(r"\s", "", val) if isinstance(val, str) else val


def parse_german_bool(val: Any) -> Any:
    if isinstance(val, str):
        s = val.strip().lower()
        if s in ("ja", "j"):
            return True
        if s == "nein":
            return False
    return val

_GENDER_MAP = {
    **{gender.value.upper(): gender for gender in GenderType},
    "M": GenderType.MALE,
    "F": GenderType.FEMALE,
    "D": GenderType.DIVERSE,
    "NON_BINARY": GenderType.DIVERSE,
}

def normalize_gender_string(val: Any) -> Any:
    if isinstance(val, str):
        return _GENDER_MAP.get(val.strip().upper(), val)
    return val

_MARITAL_STATUS_MAP = {
    **{status.value.upper(): status for status in MaritalStatusType},
    "LEDIG": MaritalStatusType.SINGLE,
    "VERHEIRATET": MaritalStatusType.MARRIED,
    "GESCHIEDEN": MaritalStatusType.DIVORCED,
    "VERWITWET": MaritalStatusType.WIDOWED,
    "DAUERND GETRENNT LEBEND": MaritalStatusType.PERMANENTLY_SEPARATED,
    "EINGETRAGENE LEBENSPARTNERSCHAFT": MaritalStatusType.REGISTERED_CIVIL_PARTNERSHIP,
}

def normalize_marital_status(val: Any) -> Any:
    if isinstance(val, str):
        return _MARITAL_STATUS_MAP.get(val.strip().upper(), val)
    return val

# ID documents print the ICAO alpha-3 code, German ID cards just "D", a Meldebescheinigung the adjective
_COUNTRY_ALIASES = {"D": "DE", "DEUTSCH": "DE"}

def normalize_country_code(val: Any) -> Any:
    if not isinstance(val, str):
        return val
    code = val.strip().upper()
    if code in _COUNTRY_ALIASES:
        return _COUNTRY_ALIASES[code]
    country = pycountry.countries.get(alpha_3=code) if len(code) == 3 else None
    return country.alpha_2 if country else code
