from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.core.account_types import (
    AccountCategory,
    AccountType,
    TaxTreatment,
    types_in_category,
    types_with_tax_treatment,
)
from app.db.session import get_db
from app.models.account import Account
from app.models.user import User
from app.schemas.account import AccountResponse
from app.schemas.portfolio import (
    AccountSummaryResponse,
    CombinedPortfolioResponse,
)
from app.services.dashboard_service import calculate_portfolio_summary

router = APIRouter(prefix="/portfolio", tags=["portfolio"])

TOTAL_FIELDS = (
    "total_market_value",
    "total_cost_basis",
    "total_unrealized_gain_loss",
    "monthly_dividend_income",
    "quarterly_dividend_income",
    "annual_dividend_income",
)


@router.get("/summary", response_model=CombinedPortfolioResponse)
def combined_summary(
    owner_name: str | None = Query(
        default=None,
        description="Leave blank for accounts without an owner's name.",
    ),
    account_type: AccountType | None = Query(default=None),
    category: AccountCategory | None = Query(default=None),
    tax_treatment: TaxTreatment | None = Query(default=None),
    include_closed: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Totals across the user's accounts, with each account's own summary."""
    query = db.query(Account).filter(Account.user_id == current_user.id)

    if owner_name is not None:
        owner = owner_name.strip().lower()
        query = query.filter(
            func.lower(Account.owner_name) == owner
            if owner
            else Account.owner_name.is_(None)
        )

    if account_type is not None:
        query = query.filter(Account.account_type == account_type)

    if category is not None:
        query = query.filter(
            Account.account_type.in_(types_in_category(category))
        )

    if tax_treatment is not None:
        query = query.filter(
            Account.account_type.in_(types_with_tax_treatment(tax_treatment))
        )

    if not include_closed:
        query = query.filter(Account.closed_on.is_(None))

    matching = query.order_by(
        Account.created_at, Account.name, Account.id
    ).all()

    accounts = [
        AccountSummaryResponse(
            account=AccountResponse.model_validate(account),
            summary=calculate_portfolio_summary(db=db, account_id=account.id),
        )
        for account in matching
    ]

    today = date.today()
    monthly_pension_income = sum(
        (account.pension_income_on(today) for account in matching),
        Decimal("0.00"),
    )

    totals = {
        field: sum(
            (getattr(item.summary, field) for item in accounts),
            Decimal("0.00"),
        )
        for field in TOTAL_FIELDS
    }

    return CombinedPortfolioResponse(
        **totals,
        monthly_pension_income=monthly_pension_income,
        annual_pension_income=monthly_pension_income * 12,
        accounts=accounts,
    )
