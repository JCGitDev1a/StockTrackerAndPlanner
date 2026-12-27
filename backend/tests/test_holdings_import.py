from datetime import date
from decimal import Decimal

import pandas as pd
import pytest

from app.db.session import get_db
from app.main import app
from app.models import Account, AccountPosition, Security, Transaction, User
from app.services.holdings_service import build_holdings_snapshot
from app.services.imports.database_importer import import_holdings
from app.services.imports.models import ImportColumnMapping, ImportedHolding
from app.services.imports.parsers.spreadsheet_parser import (
    load_spreadsheet,
    parse_dividend_frequency,
    parse_holdings_dataframe,
)

MAPPING = ImportColumnMapping(
    symbol="Sym",
    company="Company",
    quantity="Qty",
    price="B P",
    dividend_months="Div Mnth",
)
START = date(2026, 1, 1)


def parse(*rows):
    columns = ["Sym", "Company", "Qty", "B P", "Div Mnth"]
    return parse_holdings_dataframe(pd.DataFrame(rows, columns=columns), MAPPING)


def row(symbol, quantity, price="10", frequency=None):
    return ImportedHolding(
        row_number=2,
        symbol=symbol,
        company=symbol,
        quantity=Decimal(quantity),
        price=Decimal(price),
        dividend_frequency=frequency,
    )


@pytest.fixture
def db(client):
    yield from app.dependency_overrides[get_db]()


@pytest.fixture
def account_id(db):
    user = User(email="test@example.com", password_hash="x")
    db.add(user)
    db.flush()
    account = Account(user_id=user.id, name="Test", account_type="taxable")
    db.add(account)
    db.commit()
    return account.id


def shares(db, account_id):
    return {
        holding["symbol"]: holding["shares"]
        for holding in build_holdings_snapshot(db, account_id)
    }


def test_rows_below_the_totals_are_ignored():
    holdings, errors = parse(
        ["AAA", "Example", 10, 5, "Monthly 12"],
        [None, None, None, None, None],
        [None, "TTL Shares", 10, None, None],
        ["CASH", "Cash", 100, None, None],
        ["OLD", "Old holding", 50, 12.5, None],
        ["OLD", "Old holding without a price", 50, None, None],
    )

    assert [holding.symbol for holding in holdings] == ["AAA"]
    assert errors == []


def test_blank_company_falls_back_to_the_symbol():
    holdings, _ = parse(["AAA", None, 10, 5, None])

    assert holdings[0].company == "AAA"


def test_missing_price_is_reported():
    holdings, errors = parse(["AAA", "Example", 10, None, None])

    assert holdings == []
    assert errors[0].message == "Price is not a number"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Monthly 12", "monthly"),
        ("3/6/9/12, 20", "quarterly"),
        ("2 / 5 / 8 / 11", "quarterly"),
        ("6/12 30", "semiannual"),
        ("n/a", None),
        (None, None),
        (float("nan"), None),
    ],
)
def test_dividend_frequency_from_months(text, expected):
    assert parse_dividend_frequency(text) == expected


def test_workbook_with_several_sheets_needs_a_sheet_name(tmp_path):
    path = tmp_path / "book.xlsx"
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"Sym": ["AAA"]}).to_excel(writer, sheet_name="one", index=False)
        pd.DataFrame({"Sym": ["BBB"]}).to_excel(writer, sheet_name="two", index=False)

    with pytest.raises(ValueError, match="one, two"):
        load_spreadsheet(str(path))

    assert load_spreadsheet(str(path), "two")["Sym"].tolist() == ["BBB"]


def test_importing_twice_changes_nothing(db, account_id):
    rows = [row("AAA", "10.5", "3.333333"), row("BBB", "2")]
    import_holdings(db, account_id, rows, START)

    # A different start date used to add every holding a second time.
    result = import_holdings(db, account_id, rows, date(2026, 6, 1))

    assert result["created_transactions"] == 0
    assert result["skipped_transactions"] == 2
    assert result["changed_holdings"] == []
    assert shares(db, account_id) == {"AAA": Decimal("10.5"), "BBB": 2}


@pytest.mark.parametrize(
    "updated", [row("AAA", "12"), row("AAA", "0"), row("AAA", "10", "11")]
)
def test_changed_holding_is_reported_not_added(db, account_id, updated):
    import_holdings(db, account_id, [row("AAA", "10")], START)

    result = import_holdings(db, account_id, [updated, row("NEW", "1")], START)

    [changed] = result["changed_holdings"]
    assert changed["symbol"] == "AAA"
    assert changed["recorded_shares"] == 10
    assert changed["spreadsheet_shares"] == updated.quantity
    assert shares(db, account_id) == {"AAA": 10, "NEW": 1}


def test_two_rows_for_one_symbol_are_separate_purchases(db, account_id):
    rows = [row("AAA", "10", "5"), row("AAA", "10", "7")]

    assert import_holdings(db, account_id, rows, START)["created_transactions"] == 2
    assert import_holdings(db, account_id, rows, START)["changed_holdings"] == []
    assert shares(db, account_id) == {"AAA": 20}


def test_watchlist_item_that_is_bought_leaves_the_watchlist(db, account_id):
    import_holdings(db, account_id, [row("AAA", "0")], START)
    assert db.query(AccountPosition).one().is_watchlist

    import_holdings(db, account_id, [row("AAA", "5")], START)
    assert not db.query(AccountPosition).one().is_watchlist
    assert db.query(Transaction).count() == 1


def test_import_fills_a_missing_frequency_but_keeps_an_existing_one(db, account_id):
    import_holdings(db, account_id, [row("AAA", "1"), row("BBB", "1", frequency="monthly")], START)
    import_holdings(
        db,
        account_id,
        [row("AAA", "1", frequency="monthly"), row("BBB", "1", frequency="quarterly")],
        START,
    )

    frequencies = {s.symbol: s.dividend_frequency for s in db.query(Security)}
    assert frequencies == {"AAA": "monthly", "BBB": "monthly"}
