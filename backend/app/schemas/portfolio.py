from decimal import Decimal

from pydantic import BaseModel

from app.schemas.account import AccountResponse
from app.schemas.dashboard import PortfolioSummaryResponse


class AccountSummaryResponse(BaseModel):
    account: AccountResponse
    summary: PortfolioSummaryResponse


class CombinedPortfolioResponse(BaseModel):
    total_market_value: Decimal
    total_cost_basis: Decimal
    total_unrealized_gain_loss: Decimal

    monthly_dividend_income: Decimal
    quarterly_dividend_income: Decimal
    annual_dividend_income: Decimal

    # Pensions being paid today. Not part of the values or gains above.
    monthly_pension_income: Decimal
    annual_pension_income: Decimal

    accounts: list[AccountSummaryResponse]
