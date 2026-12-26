from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class PerformanceSummaryResponse(BaseModel):
    current_market_value: Decimal
    current_cost_basis: Decimal
    current_gain_loss: Decimal
    current_gain_loss_percent: Decimal | None
    realized_gain_loss: Decimal


class RealizedSaleResponse(BaseModel):
    symbol: str
    company: str
    sale_date: date
    shares: Decimal
    proceeds: Decimal
    cost_basis: Decimal
    realized_gain_loss: Decimal
