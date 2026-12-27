from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

# reinvest_shares: how many shares each dividend payment buys when reinvested.
GoalMeasure = Literal["shares", "value", "annual_income", "reinvest_shares"]

GoalTarget = Field(gt=0, max_digits=18, decimal_places=6)


class GoalCreateRequest(BaseModel):
    measure: GoalMeasure
    target: Decimal = GoalTarget
    # Leave out for a goal that covers the whole account.
    security_id: UUID | None = None

    @model_validator(mode="after")
    def shares_need_a_security(self):
        if self.measure == "shares" and self.security_id is None:
            raise ValueError("A goal for a number of shares needs a security")

        return self


class GoalUpdateRequest(BaseModel):
    target: Decimal = GoalTarget


class GoalResponse(BaseModel):
    id: UUID
    symbol: str | None
    measure: GoalMeasure
    target: Decimal

    # These are empty when the price or dividend needed is missing.
    current: Decimal | None
    percent: Decimal | None
    shares_to_buy: Decimal | None
    cost: Decimal | None
    # How long today's dividends would take to pay the cost.
    years_by_reinvesting: Decimal | None
    missing: Literal["price", "dividend"] | None


class PlannedHoldingResponse(BaseModel):
    symbol: str
    company: str
    price: Decimal | None
    shares: Decimal
    planned_shares: Decimal
    value: Decimal | None
    planned_value: Decimal | None
    annual_income: Decimal
    planned_annual_income: Decimal
    cost: Decimal | None


class PlanTotalsResponse(BaseModel):
    value: Decimal
    planned_value: Decimal
    annual_income: Decimal
    planned_annual_income: Decimal
    cost: Decimal


class PlanResponse(BaseModel):
    goals: list[GoalResponse]
    holdings: list[PlannedHoldingResponse]
    totals: PlanTotalsResponse
