from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.finance import quantize_money, quantize_price, quantize_shares
from app.models.price_history import PriceHistory
from app.models.security import Security
from app.models.transaction import Transaction
from app.services.cost_basis_service import calculate_cost_basis


def load_transactions_by_security(
    db: Session,
    account_id: UUID,
) -> list[tuple[Security, list[Transaction]]]:
    """Group an account's transactions by security, oldest first."""
    rows = (
        db.query(Transaction, Security)
        .join(Security, Security.id == Transaction.security_id)
        .filter(
            Transaction.account_id == account_id,
            Transaction.deleted_at.is_(None),
        )
        .order_by(
            Transaction.transaction_date.asc(),
            Transaction.created_at.asc(),
        )
        .all()
    )

    grouped: dict[UUID, tuple[Security, list[Transaction]]] = {}

    for transaction, security in rows:
        grouped.setdefault(security.id, (security, []))[1].append(transaction)

    return list(grouped.values())


def build_realized_sales(
    db: Session,
    account_id: UUID,
) -> list[dict]:
    """Every sale in the account with its realized gain, newest first."""
    results = []

    for security, transactions in load_transactions_by_security(db, account_id):
        for sale in calculate_cost_basis(transactions).sales:
            results.append(
                {
                    "symbol": security.symbol,
                    "company": security.company,
                    "sale_date": sale.sale_date,
                    "shares": quantize_shares(sale.shares),
                    "proceeds": quantize_money(sale.proceeds),
                    "cost_basis": quantize_money(sale.cost_basis),
                    "realized_gain_loss": quantize_money(sale.gain_loss),
                }
            )

    results.sort(key=lambda sale: sale["sale_date"], reverse=True)

    return results


def build_holdings_snapshot(
    db: Session,
    account_id: UUID,
) -> list[dict]:
    results = []

    for security, transactions in load_transactions_by_security(db, account_id):
        cost_basis = calculate_cost_basis(transactions)

        if cost_basis.shares == Decimal("0"):
            continue

        holding = {
            "security_id": security.id,
            "symbol": security.symbol,
            "company": security.company,
            "dividend_frequency": security.dividend_frequency,
            "shares": cost_basis.shares,
            "total_basis": cost_basis.total_basis,
            "average_cost": None,
            "current_price": None,
            "market_value": None,
            "unrealized_gain_loss": None,
        }

        holding["average_cost"] = (
            holding["total_basis"] / holding["shares"]
        )

        latest_price = (
            db.query(PriceHistory)
            .filter(PriceHistory.security_id == holding["security_id"])
            .order_by(PriceHistory.price_date.desc())
            .first()
        )

        if latest_price is not None:
            holding["current_price"] = latest_price.price
            holding["market_value"] = holding["shares"] * latest_price.price
            holding["unrealized_gain_loss"] = (
                holding["market_value"] - holding["total_basis"]
            )

        holding["shares"] = quantize_shares(holding["shares"])
        holding["total_basis"] = quantize_money(holding["total_basis"])
        holding["average_cost"] = quantize_price(holding["average_cost"])
        holding["current_price"] = quantize_price(holding["current_price"])
        holding["market_value"] = quantize_money(holding["market_value"])
        holding["unrealized_gain_loss"] = quantize_money(
            holding["unrealized_gain_loss"]
        )

        results.append(holding)

    return results
