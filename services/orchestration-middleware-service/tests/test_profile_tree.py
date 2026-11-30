import decimal
import uuid

from src.models import AssociatedPersons, AssociationType, IncomeEntries, IncomeType, MaritalStatusType, Users
from src.services.form_context import profile_tree

USER_ID = uuid.uuid4()
SPOUSE = AssociatedPersons(
    id=uuid.uuid4(), user_id=USER_ID, association_type=AssociationType.SPOUSE, first_name="Ingrid", sort_order=0
)
PENSION = IncomeEntries(user_id=USER_ID, income_type=IncomeType.OLD_AGE_PENSION, monthly_amount=decimal.Decimal(400))


def user(marital_status=MaritalStatusType.MARRIED, people=(SPOUSE,)) -> Users:
    return Users(id=USER_ID, marital_status=marital_status, associated_persons=list(people), income_entries=[PENSION])


def test_the_tree_carries_the_applicants_money_grids():
    assert profile_tree(user())["income"] == {"Old-Age Pension": 400.0, "Pension": 400.0}


def test_the_partner_is_the_spouse_while_the_applicant_has_one():
    assert profile_tree(user())["partner"]["first_name"] == "Ingrid"
    assert profile_tree(user(people=()))["partner"] == {}
    assert profile_tree(user(marital_status=MaritalStatusType.DIVORCED))["partner"] is None
