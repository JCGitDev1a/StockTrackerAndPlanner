import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

from app.services.imports.models import (
    ImportColumnMapping,
    ImportedHolding,
    ImportValidationError,
)


SUPPORTED_EXTENSIONS = {".ods", ".xlsx", ".xls", ".csv"}

def detect_file_type(file_path: str) -> str:
    suffix = Path(file_path).suffix.lower()

    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension: {suffix}")

    return suffix

def _detect_engine(path: Path) -> str:
    suffix = detect_file_type(str(path))

    if suffix == ".ods":
        return "odf"

    if suffix == ".xlsx":
        return "openpyxl"

    if suffix == ".xls":
        return "xlrd"

    raise ValueError(f"Unsupported file extension: {suffix}")


def load_spreadsheet(
    file_path: str,
    sheet_name: str | None = None,
) -> pd.DataFrame:
    path = Path(file_path)

    suffix = detect_file_type(file_path)

    if suffix == ".csv":
        return pd.read_csv(path)

    with pd.ExcelFile(path, engine=_detect_engine(path)) as workbook:
        if sheet_name is None:
            if len(workbook.sheet_names) > 1:
                raise ValueError(
                    "Choose a sheet to import: "
                    + ", ".join(str(name) for name in workbook.sheet_names)
                )

            sheet_name = workbook.sheet_names[0]

        return pd.read_excel(workbook, sheet_name=sheet_name)


def parse_dividend_frequency(value: object) -> str | None:
    """Read a payment schedule such as "Monthly 12" or "3/6/9/12, 20"."""
    if value is None or pd.isna(value):
        return None

    text = str(value).strip().lower()

    if text.startswith("monthly"):
        return "monthly"

    # The months come first, separated by slashes, then the day of the month.
    months = re.match(r"\d+(?:\s*/\s*\d+)+", text)

    if months is None:
        return None

    return {
        12: "monthly",
        4: "quarterly",
        2: "semiannual",
    }.get(len(months.group().split("/")))


def parse_number(value: object, name: str) -> Decimal:
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        number = Decimal("NaN")

    if not number.is_finite():
        raise ValueError(f"{name} is not a number")

    if number < 0:
        raise ValueError(f"{name} cannot be negative")

    return number


def parse_holdings_dataframe(
    dataframe: pd.DataFrame,
    mapping: ImportColumnMapping,
) -> tuple[list[ImportedHolding], list[ImportValidationError]]:
    holdings: list[ImportedHolding] = []
    errors: list[ImportValidationError] = []

    for index, row in dataframe.iterrows():
        row_number = index + 2

        mapped_values = [
            row.get(mapping.symbol),
            row.get(mapping.company),
            row.get(mapping.quantity),
            row.get(mapping.price),
        ]

        if all(pd.isna(value) for value in mapped_values):
            continue

        symbol_raw = row.get(mapping.symbol)
        company_raw = row.get(mapping.company)

        symbol_text = "" if pd.isna(symbol_raw) else str(symbol_raw).strip().upper()
        company_text = "" if pd.isna(company_raw) else str(company_raw).strip().upper()

        if not symbol_text:
            # Rows below the totals are notes, not current holdings.
            if company_text.split()[:1] == ["TTL"]:
                break

            continue

        if symbol_text == "CASH":
            continue

        try:
            symbol = str(row[mapping.symbol]).strip().upper()
            company = str(row[mapping.company]).strip() if company_text else symbol

            quantity = parse_number(row[mapping.quantity], "Quantity")
            price = parse_number(row[mapping.price], "Price")

            holdings.append(
                ImportedHolding(
                    row_number=row_number,
                    symbol=symbol,
                    company=company,
                    quantity=quantity,
                    price=price,
                    dividend_frequency=(
                        parse_dividend_frequency(row.get(mapping.dividend_months))
                        if mapping.dividend_months
                        else None
                    ),
                )
            )

        except (ValueError, KeyError) as exc:
            errors.append(
                ImportValidationError(
                    row_number=row_number,
                    field="row",
                    message=str(exc),
                    raw_value=dict(row),
                )
            )

    return holdings, errors
