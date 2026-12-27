from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.core.account_types import AccountType, TaxTreatment

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]
MonthlyAmount = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=2)]


class AccountCreateRequest(BaseModel):
    name: Name
    account_type: AccountType
    # Whose money it is. Leave empty for the person who is logged in.
    owner_name: Name | None = None
    # Only for pensions, which can have a monthly amount, holdings, or both.
    pension_monthly_amount: MonthlyAmount | None = None
    pension_starts_on: date | None = None


class AccountUpdateRequest(BaseModel):
    """Only the fields that are sent are changed."""

    name: Name | None = None
    account_type: AccountType | None = None
    owner_name: Name | None = None
    # Send null to reopen the account.
    closed_on: date | None = None
    pension_monthly_amount: MonthlyAmount | None = None
    pension_starts_on: date | None = None

    # Defaults aren't validated, so this only rejects a null that was sent.
    @field_validator("name", "account_type")
    @classmethod
    def reject_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Cannot be empty")

        return value


class AccountResponse(BaseModel):
    id: UUID
    name: str
    # Accounts created before types were checked can hold other labels.
    account_type: str
    # Worked out from the type. Empty when the type isn't a known one.
    tax_treatment: TaxTreatment | None
    owner_name: str | None
    closed_on: date | None
    pension_monthly_amount: Decimal | None
    pension_starts_on: date | None
    created_at: datetime

    model_config = {
        "from_attributes": True
    }
