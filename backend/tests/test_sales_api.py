from decimal import Decimal

import pytest


@pytest.fixture
def account(client):
    token = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password"},
    ).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"

    account_id = client.post(
        "/accounts", json={"name": "Test", "account_type": "taxable"}
    ).json()["id"]
    security_id = client.post(
        "/securities", json={"symbol": "ABC", "company": "Example"}
    ).json()["id"]

    def record(type_, shares, price, day):
        return client.post(
            f"/accounts/{account_id}/transactions",
            json={
                "security_id": security_id,
                "type": type_,
                "shares": shares,
                "price": price,
                "transaction_date": day,
            },
        )

    def get(path):
        response = client.get(f"/accounts/{account_id}/{path}")
        assert response.status_code == 200
        return response.json()

    return record, get


def test_partial_sale(client, account):
    record, get = account
    record("BUY", 10, 100, "2026-01-01")
    assert record("SELL", 5, 200, "2026-02-01").status_code == 201
    client.post(
        "/market-data/bulk-prices",
        json=[{"symbol": "ABC", "price_date": "2026-02-01", "price": 200}],
    )

    holding = get("holdings")[0]
    assert Decimal(holding["total_basis"]) == 500
    assert Decimal(holding["average_cost"]) == 100
    assert Decimal(holding["unrealized_gain_loss"]) == 500

    summary = get("performance/summary")
    assert Decimal(summary["current_gain_loss"]) == 500
    assert Decimal(summary["realized_gain_loss"]) == 500


def test_fully_sold_holding_still_reports_its_gain(account):
    record, get = account
    record("BUY", 10, 100, "2026-01-01")
    record("SELL", 10, 90, "2026-02-01")

    assert get("holdings") == []
    assert Decimal(get("performance/summary")["realized_gain_loss"]) == -100

    [sale] = get("performance/realized-gains")
    assert sale["symbol"] == "ABC"
    assert sale["sale_date"] == "2026-02-01"
    assert Decimal(sale["proceeds"]) == 900
    assert Decimal(sale["cost_basis"]) == 1000
    assert Decimal(sale["realized_gain_loss"]) == -100


def test_purchase_entered_out_of_order_is_counted_by_date(account):
    record, get = account
    record("BUY", 10, 10, "2026-01-01")
    record("SELL", 5, 20, "2026-03-01")
    record("BUY", 10, 20, "2026-02-01")

    # The average cost on March 1 was 15.
    [sale] = get("performance/realized-gains")
    assert Decimal(sale["cost_basis"]) == 75


@pytest.mark.parametrize(
    "shares, price, day",
    [
        (11, 100, "2026-03-01"),
        (5, 100, "2025-12-31"),
        (-1, 100, "2026-03-01"),
        (None, 100, "2026-03-01"),
        (5, None, "2026-03-01"),
    ],
    ids=["too many", "before purchase", "negative", "no shares", "no amount"],
)
def test_invalid_sales_are_rejected(account, shares, price, day):
    record, get = account
    record("BUY", 10, 100, "2026-01-01")

    assert record("SELL", shares, price, day).status_code == 400
    assert Decimal(get("holdings")[0]["shares"]) == 10


def test_backdated_sale_cannot_leave_a_later_sale_short(account):
    record, _ = account
    record("BUY", 10, 100, "2026-01-01")
    record("SELL", 10, 100, "2026-03-01")

    assert record("SELL", 5, 100, "2026-02-01").status_code == 400
