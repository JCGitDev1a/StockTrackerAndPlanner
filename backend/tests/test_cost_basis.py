from datetime import date
from decimal import Decimal

from app.models.transaction import Transaction
from app.services.cost_basis_service import calculate_cost_basis


def tx(type_, shares, price, day, cash_amount=None):
    return Transaction(
        type=type_,
        shares=Decimal(shares),
        price=Decimal(price),
        cash_amount=None if cash_amount is None else Decimal(cash_amount),
        transaction_date=date(2026, 1, day),
    )


def test_partial_sale_removes_cost_not_proceeds():
    result = calculate_cost_basis(
        [tx("BUY", "10", "100", 1), tx("SELL", "5", "200", 2)]
    )

    assert result.shares == 5
    assert result.total_basis == 500
    assert result.realized_gain_loss == 500


def test_sale_uses_average_cost_of_all_earlier_purchases():
    result = calculate_cost_basis(
        [
            tx("BUY", "10", "10", 1),
            tx("DRIP_BUY", "10", "20", 2),
            tx("SELL", "5", "12", 3),
        ]
    )

    # Average cost is 15, so 5 shares cost 75 and sold for 60.
    assert result.total_basis == 225
    assert result.realized_gain_loss == -15


def test_later_purchase_does_not_change_an_earlier_gain():
    result = calculate_cost_basis(
        [
            tx("BUY", "10", "10", 1),
            tx("SELL", "5", "20", 2),
            tx("BUY", "5", "30", 3),
        ]
    )

    assert result.realized_gain_loss == 50
    assert result.total_basis == 200


def test_selling_everything_leaves_no_cost_behind():
    result = calculate_cost_basis(
        [tx("BUY", "3", "10", 1, "10"), tx("SELL", "1", "4", 2), tx("SELL", "2", "4", 3)]
    )

    assert result.shares == 0
    assert result.total_basis == 0
    assert round(result.realized_gain_loss, 10) == 2


def test_cash_amount_wins_over_shares_times_price():
    result = calculate_cost_basis(
        [tx("BUY", "10", "10", 1, "105"), tx("SELL", "10", "12", 2, "115")]
    )

    assert result.realized_gain_loss == 10


def test_overselling_is_flagged_and_only_held_shares_are_realized():
    result = calculate_cost_basis(
        [tx("BUY", "10", "10", 1), tx("SELL", "20", "15", 2)]
    )

    assert result.oversold
    assert result.shares == -10
    assert result.total_basis == 0
    assert result.realized_gain_loss == 50
