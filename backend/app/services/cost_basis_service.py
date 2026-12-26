"""Average-cost accounting for one security's transactions.

A sale removes cost in proportion to the shares sold. The difference between
the sale proceeds and that cost is the realized gain or loss.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.models.transaction import Transaction

ZERO = Decimal("0")

BUY_TYPES = {"BUY", "DRIP_BUY"}


@dataclass
class RealizedSale:
    sale_date: date
    shares: Decimal
    proceeds: Decimal
    cost_basis: Decimal

    @property
    def gain_loss(self) -> Decimal:
        return self.proceeds - self.cost_basis


@dataclass
class CostBasis:
    shares: Decimal = ZERO
    total_basis: Decimal = ZERO
    sales: list[RealizedSale] = field(default_factory=list)
    # True if more shares were sold than were held at the time.
    oversold: bool = False

    @property
    def realized_gain_loss(self) -> Decimal:
        return sum((sale.gain_loss for sale in self.sales), ZERO)


def transaction_amount(transaction: Transaction) -> Decimal:
    """Cash amount, or shares x price when no cash amount was recorded."""
    if transaction.cash_amount is not None:
        return transaction.cash_amount

    return (transaction.shares or ZERO) * (transaction.price or ZERO)


def calculate_cost_basis(transactions: Iterable[Transaction]) -> CostBasis:
    """Replay one security's transactions, which must be in date order."""
    result = CostBasis()

    for transaction in transactions:
        transaction_type = transaction.type.upper()
        shares = transaction.shares or ZERO
        amount = transaction_amount(transaction)

        if transaction_type in BUY_TYPES:
            result.shares += shares
            result.total_basis += amount

        elif transaction_type == "SELL":
            held = max(result.shares, ZERO)

            # Without a known cost, shares sold beyond those held can't have
            # a gain, so only the covered part of the sale is realized.
            covered = min(shares, held)

            if shares > held:
                result.oversold = True

            if covered > ZERO:
                cost = (
                    result.total_basis
                    if covered == held
                    else result.total_basis * covered / held
                )

                result.sales.append(
                    RealizedSale(
                        sale_date=transaction.transaction_date,
                        shares=covered,
                        proceeds=amount * covered / shares,
                        cost_basis=cost,
                    )
                )
                result.total_basis -= cost

            result.shares -= shares

    return result
