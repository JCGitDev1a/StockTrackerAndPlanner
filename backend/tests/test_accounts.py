from datetime import date, timedelta
from decimal import Decimal
from typing import get_args

import pytest

from app.core.account_types import (
    TAX_TREATMENT_BY_TYPE,
    AccountType,
    tax_treatment,
    types_in_category,
)


def log_in(client, email):
    token = client.post(
        "/auth/register", json={"email": email, "password": "password"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user(client):
    client.headers.update(log_in(client, "test@example.com"))
    return client


def create(client, name, account_type="taxable", **fields):
    response = client.post(
        "/accounts", json={"name": name, "account_type": account_type, **fields}
    )
    assert response.status_code == 201
    return response.json()["id"]


def buy(client, account_id, security_id, shares):
    response = client.post(
        f"/accounts/{account_id}/transactions",
        json={
            "security_id": security_id,
            "type": "BUY",
            "shares": shares,
            "price": 10,
            "cash_amount": shares * 10,
            "transaction_date": "2026-01-01",
        },
    )
    assert response.status_code == 201


@pytest.fixture
def three_accounts(user):
    security_id = user.post(
        "/securities", json={"symbol": "ABC", "company": "Example"}
    ).json()["id"]
    user.post(
        "/market-data/bulk-prices",
        json=[{"symbol": "ABC", "price_date": "2026-01-02", "price": 12}],
    )
    accounts = {
        "Brokerage": create(user, "Brokerage"),
        "Pension": create(user, "Pension", "pension"),
        "Shared": create(user, "Shared", owner_name="Sam Lee"),
    }
    for shares, account_id in zip((1, 10, 100), accounts.values()):
        buy(user, account_id, security_id, shares)
    return accounts


def test_owner_is_stored_and_optional(user):
    create(user, "Mine")
    create(user, "Theirs", owner_name="  Sam Lee ")

    assert [a["owner_name"] for a in user.get("/accounts").json()] == [None, "Sam Lee"]


@pytest.mark.parametrize(
    "fields",
    [{"account_type": "banana"}, {"account_type": "retirement"}, {"name": " "}, {"owner_name": ""}],
)
def test_invalid_account_is_rejected(user, fields):
    payload = {"name": "Test", "account_type": "taxable", **fields}

    assert user.post("/accounts", json=payload).status_code == 422


def test_update_changes_only_the_fields_sent(user):
    account_id = create(user, "Old name", owner_name="Sam Lee")

    updated = user.patch(f"/accounts/{account_id}", json={"name": "New name"}).json()

    assert updated["name"] == "New name"
    assert updated["owner_name"] == "Sam Lee"
    assert updated["account_type"] == "taxable"


def test_required_fields_cannot_be_cleared(user):
    account_id = create(user, "Test")

    for field in ("name", "account_type"):
        response = user.patch(f"/accounts/{account_id}", json={field: None})
        assert response.status_code == 422


def test_close_and_reopen(user):
    first = create(user, "First")
    create(user, "Second")

    def names():
        return [account["name"] for account in user.get("/accounts").json()]

    user.patch(f"/accounts/{first}", json={"closed_on": "2026-02-01"})
    assert names() == ["Second", "First"]
    assert user.get(f"/accounts/{first}").json()["closed_on"] == "2026-02-01"

    user.patch(f"/accounts/{first}", json={"closed_on": None})
    assert names() == ["First", "Second"]


def test_combined_summary_adds_accounts(user, three_accounts):
    combined = user.get("/portfolio/summary").json()

    assert Decimal(combined["total_cost_basis"]) == 1110
    assert Decimal(combined["total_market_value"]) == 1332
    assert Decimal(combined["total_unrealized_gain_loss"]) == 222
    assert [item["account"]["name"] for item in combined["accounts"]] == [
        "Brokerage",
        "Pension",
        "Shared",
    ]


@pytest.mark.parametrize(
    "query, basis",
    [
        ("owner_name=sam lee", 1000),
        ("owner_name=", 110),
        ("account_type=pension", 100),
        ("account_type=ira", 0),
        ("category=retirement", 100),
        ("category=taxable", 1010),
        ("tax_treatment=tax_deferred", 100),
        ("tax_treatment=roth", 0),
        ("account_type=taxable", 1010),
        ("account_type=taxable&owner_name=Sam Lee", 1000),
        ("owner_name=nobody", 0),
    ],
)
def test_combined_summary_filters(user, three_accounts, query, basis):
    combined = user.get(f"/portfolio/summary?{query}").json()

    assert Decimal(combined["total_cost_basis"]) == basis


def test_closed_accounts_are_left_out_unless_asked_for(user, three_accounts):
    user.patch(
        f"/accounts/{three_accounts['Shared']}", json={"closed_on": "2026-02-01"}
    )

    def basis(query=""):
        return Decimal(user.get(f"/portfolio/summary{query}").json()["total_cost_basis"])

    assert basis() == 110
    assert basis("?include_closed=true") == 1110


def test_other_users_accounts_are_out_of_reach(user, three_accounts):
    other = log_in(user, "other@example.com")
    account_id = three_accounts["Shared"]

    response = user.patch(
        f"/accounts/{account_id}", json={"name": "Taken"}, headers=other
    )
    assert response.status_code == 404
    assert user.get("/portfolio/summary", headers=other).json()["accounts"] == []


@pytest.mark.parametrize(
    "account_type, expected",
    [
        ("taxable", "taxable"),
        ("ira", "tax_deferred"),
        ("sep_ira", "tax_deferred"),
        ("401k", "tax_deferred"),
        ("pension", "tax_deferred"),
        ("roth_ira", "roth"),
        ("roth_401k", "roth"),
    ],
)
def test_tax_treatment_follows_the_type(user, account_type, expected):
    account_id = create(user, "Test", account_type)

    assert user.get(f"/accounts/{account_id}").json()["tax_treatment"] == expected


def test_plain_retirement_counts_as_retirement_with_unknown_tax():
    assert "retirement" in types_in_category("retirement")
    assert tax_treatment("retirement") is None


def test_every_account_type_has_a_tax_treatment():
    assert set(get_args(AccountType)) == set(TAX_TREATMENT_BY_TYPE)


def test_pension_can_have_a_monthly_amount_and_holdings(user, three_accounts):
    before = user.get("/portfolio/summary").json()

    response = user.patch(
        f"/accounts/{three_accounts['Pension']}",
        json={"pension_monthly_amount": 1200.50},
    )
    assert response.status_code == 200

    after = user.get("/portfolio/summary").json()
    assert Decimal(after["monthly_pension_income"]) == Decimal("1200.50")
    assert Decimal(after["annual_pension_income"]) == 14406

    # The pension is separate from the holdings and their dividends.
    for field in before:
        if field.startswith("total_") or "dividend" in field:
            assert after[field] == before[field]


@pytest.mark.parametrize(
    "days_from_today, expected", [(-1, 100), (0, 100), (1, 0)]
)
def test_pension_counts_once_it_has_started(user, days_from_today, expected):
    starts_on = date.today() + timedelta(days=days_from_today)
    create(
        user,
        "Pension",
        "pension",
        pension_monthly_amount=100,
        pension_starts_on=starts_on.isoformat(),
    )

    combined = user.get("/portfolio/summary").json()
    assert Decimal(combined["monthly_pension_income"]) == expected


def test_closed_pension_pays_nothing(user):
    account_id = create(user, "Pension", "pension", pension_monthly_amount=100)
    user.patch(f"/accounts/{account_id}", json={"closed_on": "2026-02-01"})

    combined = user.get("/portfolio/summary?include_closed=true").json()
    assert Decimal(combined["monthly_pension_income"]) == 0


def test_only_pensions_can_have_a_monthly_amount(user):
    payload = {"name": "Test", "account_type": "ira", "pension_monthly_amount": 100}
    assert user.post("/accounts", json=payload).status_code == 400

    account_id = create(user, "Pension", "pension", pension_monthly_amount=100)
    path = f"/accounts/{account_id}"
    assert user.patch(path, json={"account_type": "ira"}).status_code == 400
    assert user.get(path).json()["account_type"] == "pension"

    changes = {"account_type": "ira", "pension_monthly_amount": None}
    assert user.patch(path, json=changes).status_code == 200


@pytest.mark.parametrize("amount", [0, -5, 10.001])
def test_invalid_monthly_amount_is_rejected(user, amount):
    payload = {
        "name": "Test",
        "account_type": "pension",
        "pension_monthly_amount": amount,
    }

    assert user.post("/accounts", json=payload).status_code == 422
