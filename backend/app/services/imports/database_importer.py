from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.finance import quantize_money, quantize_shares
from app.models.account_position import AccountPosition
from app.models.security import Security
from app.models.transaction import Transaction
from app.services.holdings_service import build_holdings_snapshot
from app.services.imports.models import ImportedHolding


def get_or_create_security(
    db: Session,
    symbol: str,
    company: str,
) -> Security:
    security = db.query(Security).filter(Security.symbol == symbol.upper()).first()

    if security:
        return security

    security = Security(
        symbol=symbol.upper(),
        company=company,
    )

    db.add(security)
    db.flush()

    return security


def get_or_create_position(
    db: Session,
    account_id,
    security_id,
    is_watchlist: bool,
) -> AccountPosition:
    position = (
        db.query(AccountPosition)
        .filter(
            AccountPosition.account_id == account_id,
            AccountPosition.security_id == security_id,
        )
        .first()
    )

    if position:
        return position

    position = AccountPosition(
        account_id=account_id,
        security_id=security_id,
        drip_enabled=True,
        recurring_buy_enabled=True,
        is_watchlist=is_watchlist,
    )

    db.add(position)
    db.flush()

    return position


def has_transactions(
    db: Session,
    account_id,
    security_id,
) -> bool:
    return (
        db.query(Transaction)
        .filter(
            Transaction.account_id == account_id,
            Transaction.security_id == security_id,
            Transaction.deleted_at.is_(None),
        )
        .first()
        is not None
    )


def matches_recorded_holding(
    recorded: dict | None,
    rows: list[ImportedHolding],
) -> bool:
    shares = quantize_shares(sum(row.quantity for row in rows))
    basis = quantize_money(sum(row.quantity * row.price for row in rows))

    if recorded is None:
        return shares == Decimal("0")

    return (
        recorded["shares"] == shares
        and abs(recorded["total_basis"] - basis) <= Decimal("0.01")
    )


def create_opening_buy_transaction(
    db: Session,
    account_id,
    security_id,
    holding: ImportedHolding,
    start_date: date,
) -> Transaction:
    transaction = Transaction(
        account_id=account_id,
        security_id=security_id,
        type="BUY",
        shares=holding.quantity,
        price=holding.price,
        cash_amount=holding.quantity * holding.price,
        transaction_date=start_date,
    )

    db.add(transaction)
    db.flush()

    return transaction


def import_holdings(
    db: Session,
    account_id,
    holdings: list[ImportedHolding],
    start_date: date,
) -> dict:
    """Record opening purchases for holdings the account doesn't have yet.

    A holding that already has transactions is never added to, because the
    spreadsheet can't say whether a new quantity came from a purchase, a sale
    or a split. Differences are returned in "changed_holdings" instead.
    """
    created_securities: list[str] = []
    reused_securities: list[str] = []
    created_positions: list[str] = []
    reused_positions: list[str] = []
    created_transactions: int = 0
    skipped_transactions: int = 0
    changed_holdings: list[dict] = []
    watchlist_items: list[str] = []

    rows_by_symbol: dict[str, list[ImportedHolding]] = {}

    for holding in holdings:
        rows_by_symbol.setdefault(holding.symbol.upper(), []).append(holding)

    recorded_holdings = {
        recorded["security_id"]: recorded
        for recorded in build_holdings_snapshot(db=db, account_id=account_id)
    }

    for symbol, rows in rows_by_symbol.items():
        security_exists = (
            db.query(Security)
            .filter(Security.symbol == symbol)
            .first()
        )

        security = get_or_create_security(
            db=db,
            symbol=symbol,
            company=rows[0].company,
        )

        if security_exists:
            reused_securities.append(symbol)
        else:
            created_securities.append(symbol)

        if security.dividend_frequency is None:
            security.dividend_frequency = next(
                (row.dividend_frequency for row in rows if row.dividend_frequency),
                None,
            )

        purchases = [row for row in rows if row.quantity > Decimal("0")]

        position_exists = (
            db.query(AccountPosition)
            .filter(
                AccountPosition.account_id == account_id,
                AccountPosition.security_id == security.id,
            )
            .first()
        )

        position = get_or_create_position(
            db=db,
            account_id=account_id,
            security_id=security.id,
            is_watchlist=not purchases,
        )

        if position_exists:
            reused_positions.append(symbol)
        else:
            created_positions.append(symbol)

        if has_transactions(db, account_id, security.id):
            recorded = recorded_holdings.get(security.id)

            if matches_recorded_holding(recorded, rows):
                skipped_transactions += len(purchases)
            else:
                changed_holdings.append(
                    {
                        "symbol": symbol,
                        "recorded_shares": (
                            recorded["shares"] if recorded else Decimal("0")
                        ),
                        "recorded_basis": (
                            recorded["total_basis"] if recorded else Decimal("0")
                        ),
                        "spreadsheet_shares": sum(row.quantity for row in rows),
                        "spreadsheet_basis": quantize_money(
                            sum(row.quantity * row.price for row in rows)
                        ),
                    }
                )

            continue

        if not purchases:
            watchlist_items.append(symbol)
            continue

        position.is_watchlist = False

        for holding in purchases:
            create_opening_buy_transaction(
                db=db,
                account_id=account_id,
                security_id=security.id,
                holding=holding,
                start_date=start_date,
            )
            created_transactions += 1

    db.commit()

    return {
        "created_securities": sorted(created_securities),
        "reused_securities": sorted(reused_securities),
        "created_positions": sorted(created_positions),
        "reused_positions": sorted(reused_positions),
        "created_transactions": created_transactions,
        "skipped_transactions": skipped_transactions,
        "changed_holdings": changed_holdings,
        "watchlist_items": sorted(watchlist_items),
    }
