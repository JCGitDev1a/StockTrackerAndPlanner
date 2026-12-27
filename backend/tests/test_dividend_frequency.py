from decimal import Decimal


def test_correcting_the_frequency_corrects_the_income(client):
    token = client.post(
        "/auth/register", json={"email": "test@example.com", "password": "password"}
    ).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    account_id = client.post(
        "/accounts", json={"name": "Test", "account_type": "taxable"}
    ).json()["id"]
    security_id = client.post(
        "/securities", json={"symbol": "ABC", "company": "Example"}
    ).json()["id"]
    client.post(
        f"/accounts/{account_id}/transactions",
        json={
            "security_id": security_id,
            "type": "BUY",
            "shares": 100,
            "price": 10,
            "cash_amount": 1000,
            "transaction_date": "2026-01-01",
        },
    )
    client.post(
        "/dividend-events",
        json={"security_id": security_id, "pay_date": "2026-01-15", "amount": 0.1},
    )

    def annual_income():
        summary = client.get(f"/accounts/{account_id}/dashboard/summary").json()
        return Decimal(summary["annual_dividend_income"])

    assert annual_income() == 40  # Unknown frequency counts as quarterly.

    response = client.patch(
        f"/securities/{security_id}", json={"dividend_frequency": "Monthly"}
    )
    assert response.json()["dividend_frequency"] == "monthly"
    assert annual_income() == 120

    response = client.patch(
        f"/securities/{security_id}", json={"dividend_frequency": "sometimes"}
    )
    assert response.status_code == 422
