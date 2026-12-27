import pytest

from tests.test_accounts import buy, create, log_in


@pytest.fixture
def user(client):
    client.headers.update(log_in(client, "test@example.com"))
    return client


def add_security(client, symbol, price=None, dividend=None, frequency=None):
    security_id = client.post(
        "/securities",
        json={
            "symbol": symbol,
            "company": f"{symbol} Example",
            "dividend_frequency": frequency,
        },
    ).json()["id"]

    if price is not None:
        client.post(
            "/market-data/bulk-prices",
            json=[{"symbol": symbol, "price_date": "2026-01-02", "price": price}],
        )

    if dividend is not None:
        response = client.post(
            "/dividend-events",
            json={
                "security_id": security_id,
                "pay_date": "2026-01-02",
                "amount": dividend,
            },
        )
        assert response.status_code == 201

    return security_id


@pytest.fixture
def account(user):
    """10 shares of ABC at $20 paying $0.50 a quarter, so $20 a year."""
    account_id = create(user, "Brokerage")
    security_id = add_security(user, "ABC", 20, "0.5", "quarterly")
    buy(user, account_id, security_id, 10)
    return {"id": account_id, "ABC": security_id}


def add_goal(client, account, measure, target, security_id=None):
    response = client.post(
        f"/accounts/{account['id']}/goals",
        json={"measure": measure, "target": target, "security_id": security_id},
    )
    assert response.status_code == 201, response.text
    return response.json()


def numbers(goal):
    names = ("current", "percent", "shares_to_buy", "cost", "years_by_reinvesting")
    return [None if goal[name] is None else float(goal[name]) for name in names]


@pytest.mark.parametrize(
    "measure, target, expected",
    [
        ("shares", 25, [10, 40, 15, 300, 15]),
        ("value", 500, [200, 40, 15, 300, 15]),
        ("annual_income", 50, [20, 40, 15, 300, 15]),
        # One $20 share needs 40 payments of $0.50.
        ("reinvest_shares", 1, [0.25, 25, 30, 600, 30]),
        ("shares", 4, [10, 100, 0, 0, 0]),
    ],
)
def test_goal_for_one_holding(user, account, measure, target, expected):
    plan = add_goal(user, account, measure, target, account["ABC"])

    assert plan["goals"][0]["symbol"] == "ABC"
    assert numbers(plan["goals"][0]) == expected


@pytest.mark.parametrize(
    "measure, target, expected",
    [
        ("value", 1000, [500, 50, None, 500, 5]),
        # $100 a year on $500 is 20%, so $100 more a year costs $500.
        ("annual_income", 200, [100, 50, None, 500, 5]),
        # ABC needs 30 more shares at $20, and XYZ needs 50 more at $3.
        ("reinvest_shares", 1, [0.25, 25, None, 600, 6]),
    ],
)
def test_goal_for_the_whole_account(user, account, measure, target, expected):
    # XYZ is worth $300 and pays $80 a year. A share needs 37.5 shares' dividends.
    buy(user, account["id"], add_security(user, "XYZ", 3, "0.2", "quarterly"), 100)
    buy(user, account["id"], add_security(user, "NODIV"), 5)

    plan = add_goal(user, account, measure, target)

    assert numbers(plan["goals"][0]) == expected


def test_monthly_dividends_count_twelve_times_a_year(user):
    account = {"id": create(user, "Monthly")}
    security_id = add_security(user, "MON", 10, "0.1", "monthly")
    buy(user, account["id"], security_id, 10)

    plan = add_goal(user, account, "annual_income", 24, security_id)

    assert numbers(plan["goals"][0]) == [12, 50, 10, 100, 8.33]


def test_planned_holdings_meet_every_goal(user, account):
    new_id = add_security(user, "NEW", 5, "0.1", "quarterly")
    add_goal(user, account, "shares", 25, account["ABC"])
    add_goal(user, account, "value", 300, account["ABC"])
    # Goals in dollars for the account don't say which holding to buy.
    add_goal(user, account, "value", 100000)
    plan = add_goal(user, account, "shares", 20, new_id)

    rows = {
        row["symbol"]: (float(row["shares"]), float(row["planned_shares"]))
        for row in plan["holdings"]
    }
    assert rows == {"ABC": (10, 25), "NEW": (0, 20)}
    assert {name: float(value) for name, value in plan["totals"].items()} == {
        "value": 200,
        "planned_value": 600,
        "annual_income": 20,
        "planned_annual_income": 58,
        "cost": 400,
    }


def test_reinvesting_goal_for_the_account_plans_each_holding(user, account):
    plan = add_goal(user, account, "reinvest_shares", 1)

    assert float(plan["holdings"][0]["planned_shares"]) == 40


@pytest.mark.parametrize(
    "price, dividend, measure, missing",
    [
        (None, None, "value", "price"),
        (None, None, "shares", "price"),
        (10, None, "annual_income", "dividend"),
        (None, "0.1", "reinvest_shares", "price"),
    ],
)
def test_missing_market_data_is_reported(
    user, account, price, dividend, measure, missing
):
    security_id = add_security(user, "GAP", price, dividend)

    goal = add_goal(user, account, measure, 5, security_id)["goals"][0]

    assert goal["missing"] == missing
    assert numbers(goal) == [None] * 5


@pytest.mark.parametrize("measure", ["value", "annual_income", "reinvest_shares"])
def test_goal_on_an_empty_account(user, measure):
    plan = add_goal(user, {"id": create(user, "Empty")}, measure, 100)

    expected = None if measure == "value" else "dividend"
    assert plan["goals"][0]["missing"] == expected


def test_goal_can_be_changed_and_deleted(user, account):
    goal = add_goal(user, account, "shares", 25, account["ABC"])["goals"][0]
    url = f"/accounts/{account['id']}/goals/{goal['id']}"

    changed = user.patch(url, json={"target": "40.5"}).json()["goals"][0]
    assert float(changed["target"]) == 40.5

    assert user.delete(url).json()["goals"] == []
    assert user.delete(url).status_code == 404


@pytest.mark.parametrize(
    "goal",
    [
        {"measure": "shares", "target": 5},
        {"measure": "value", "target": 0},
        {"measure": "banana", "target": 5},
    ],
)
def test_invalid_goal_is_rejected(user, account, goal):
    response = user.post(f"/accounts/{account['id']}/goals", json=goal)

    assert response.status_code == 422


def test_goals_are_private_to_the_user(user, account):
    goal = add_goal(user, account, "value", 500)["goals"][0]
    url = f"/accounts/{account['id']}"
    other = log_in(user, "other@example.com")

    assert user.get(f"{url}/plan", headers=other).status_code == 404
    assert (
        user.post(
            f"{url}/goals", json={"measure": "value", "target": 5}, headers=other
        ).status_code
        == 404
    )
    assert (
        user.patch(
            f"{url}/goals/{goal['id']}", json={"target": 5}, headers=other
        ).status_code
        == 404
    )
    assert user.delete(f"{url}/goals/{goal['id']}", headers=other).status_code == 404
