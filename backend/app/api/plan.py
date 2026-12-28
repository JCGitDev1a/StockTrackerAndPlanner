from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.account import Account
from app.models.goal import Goal
from app.models.security import Security
from app.models.user import User
from app.schemas.plan import GoalCreateRequest, GoalUpdateRequest, PlanResponse
from app.services.plan_service import build_plan

router = APIRouter(prefix="/accounts/{account_id}", tags=["plan"])


def get_owned_account(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Account:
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


def get_goal(
    goal_id: UUID,
    account: Account = Depends(get_owned_account),
    db: Session = Depends(get_db),
) -> Goal:
    goal = (
        db.query(Goal)
        .filter(Goal.id == goal_id, Goal.account_id == account.id)
        .first()
    )

    if goal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found",
        )

    return goal


@router.get("/plan", response_model=PlanResponse)
def get_plan(
    account: Account = Depends(get_owned_account),
    db: Session = Depends(get_db),
):
    """The account's goals, and its holdings once those goals are met."""
    return build_plan(db, account.id)


@router.post(
    "/goals", response_model=PlanResponse, status_code=status.HTTP_201_CREATED
)
def create_goal(
    payload: GoalCreateRequest,
    account: Account = Depends(get_owned_account),
    db: Session = Depends(get_db),
):
    if payload.security_id and db.get(Security, payload.security_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security not found",
        )

    db.add(Goal(account_id=account.id, **payload.model_dump()))
    db.commit()

    return build_plan(db, account.id)


@router.patch("/goals/{goal_id}", response_model=PlanResponse)
def update_goal(
    payload: GoalUpdateRequest,
    goal: Goal = Depends(get_goal),
    db: Session = Depends(get_db),
):
    goal.target = payload.target
    db.commit()

    return build_plan(db, goal.account_id)


@router.delete("/goals/{goal_id}", response_model=PlanResponse)
def delete_goal(
    goal: Goal = Depends(get_goal),
    db: Session = Depends(get_db),
):
    account_id = goal.account_id
    db.delete(goal)
    db.commit()

    return build_plan(db, account_id)
