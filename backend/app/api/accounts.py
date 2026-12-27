from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.account import Account
from app.models.user import User
from app.schemas.account import (
    AccountCreateRequest,
    AccountResponse,
    AccountUpdateRequest,
)

router = APIRouter(prefix="/accounts", tags=["accounts"])


def check_pension_fields(account: Account) -> None:
    has_pension_fields = (
        account.pension_monthly_amount is not None
        or account.pension_starts_on is not None
    )

    if has_pension_fields and account.account_type != "pension":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only a pension account can have a monthly amount or start date",
        )


@router.post("", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def create_account(
    payload: AccountCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = Account(
        user_id=current_user.id,
        name=payload.name,
        account_type=payload.account_type,
        owner_name=payload.owner_name,
        pension_monthly_amount=payload.pension_monthly_amount,
        pension_starts_on=payload.pension_starts_on,
    )
    check_pension_fields(account)

    db.add(account)
    db.commit()
    db.refresh(account)

    return account


@router.get("", response_model=list[AccountResponse])
def list_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Open accounts come first, since the pages show the first account.
    return (
        db.query(Account)
        .filter(Account.user_id == current_user.id)
        .order_by(
            Account.closed_on.is_not(None),
            Account.created_at,
            Account.name,
            Account.id,
        )
        .all()
    )


@router.get("/{account_id}", response_model=AccountResponse)
def get_account(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = (
        db.query(Account)
        .filter(Account.id == account_id, Account.user_id == current_user.id)
        .first()
    )

    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found",
        )

    return account


@router.patch("/{account_id}", response_model=AccountResponse)
def update_account(
    account_id: UUID,
    payload: AccountUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = (
        db.query(Account)
        .filter(Account.id == account_id, Account.user_id == current_user.id)
        .first()
    )

    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found",
        )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(account, field, value)

    check_pension_fields(account)

    db.commit()
    db.refresh(account)

    return account
