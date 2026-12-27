from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.finance import (
    annualization_factor,
    quantize_money,
    quantize_price,
    quantize_shares,
)
from app.models.dividend_event import DividendEvent
from app.models.goal import Goal
from app.models.price_history import PriceHistory
from app.models.security import Security
from app.schemas.plan import (
    GoalResponse,
    PlannedHoldingResponse,
    PlanResponse,
    PlanTotalsResponse,
)
from app.services.holdings_service import build_holdings_snapshot

ZERO = Decimal("0")


class MissingData(Exception):
    """A goal can't be worked out without this price or dividend."""

    def __init__(self, item: str):
        super().__init__(item)
        self.item = item


@dataclass
class Stock:
    symbol: str
    company: str
    shares: Decimal
    price: Decimal | None
    # The latest dividend for one share.
    dividend: Decimal
    payments_per_year: Decimal

    @property
    def value(self) -> Decimal:
        return self.shares * (self.price or ZERO)

    @property
    def annual_income(self) -> Decimal:
        return self.shares * self.annual_dividend

    @property
    def annual_dividend(self) -> Decimal:
        return self.dividend * self.payments_per_year

    def known_price(self) -> Decimal:
        if not self.price:
            raise MissingData("price")
        return self.price

    def measured(self, measure: str) -> Decimal:
        if measure == "shares":
            return self.shares
        if measure == "value":
            return self.shares * self.known_price()
        if measure == "annual_income":
            return self.annual_income
        return self.shares * self.dividend / self.known_price()

    def shares_for(self, measure: str, target: Decimal) -> Decimal:
        """Total shares at which the goal is met."""
        if measure == "shares":
            return target
        if measure == "value":
            return target / self.known_price()
        if not self.dividend:
            raise MissingData("dividend")
        if measure == "annual_income":
            return target / self.annual_dividend
        return target * self.known_price() / self.dividend

    def shares_to_buy(self, goal: Goal) -> Decimal:
        return max(self.shares_for(goal.measure, goal.target) - self.shares, ZERO)


@dataclass
class Progress:
    current: Decimal
    cost: Decimal
    shares_to_buy: Decimal | None = None


def load_stocks(
    db: Session, account_id: UUID, goals: list[Goal]
) -> dict[UUID, Stock]:
    """The account's holdings, and any security that only has a goal."""
    held = {
        holding["security_id"]: holding["shares"]
        for holding in build_holdings_snapshot(db=db, account_id=account_id)
    }
    wanted = {goal.security_id for goal in goals if goal.security_id}

    securities = (
        db.query(Security)
        .filter(Security.id.in_(wanted | held.keys()))
        .order_by(Security.symbol)
        .all()
    )

    stocks = {}

    for security in securities:
        price = (
            db.query(PriceHistory.price)
            .filter(PriceHistory.security_id == security.id)
            .order_by(PriceHistory.price_date.desc())
            .limit(1)
            .scalar()
        )
        dividend = (
            db.query(DividendEvent.amount)
            .filter(DividendEvent.security_id == security.id)
            .order_by(DividendEvent.pay_date.desc())
            .limit(1)
            .scalar()
        )
        stocks[security.id] = Stock(
            symbol=security.symbol,
            company=security.company,
            shares=held.get(security.id, ZERO),
            price=price,
            dividend=dividend or ZERO,
            payments_per_year=annualization_factor(security.dividend_frequency),
        )

    return stocks


def held_dividend_payers(stocks: dict[UUID, Stock]) -> dict[UUID, Stock]:
    return {
        security_id: stock
        for security_id, stock in stocks.items()
        if stock.shares > 0 and stock.dividend
    }


def account_progress(goal: Goal, stocks: dict[UUID, Stock]) -> Progress:
    value = sum((stock.value for stock in stocks.values()), ZERO)
    income = sum((stock.annual_income for stock in stocks.values()), ZERO)

    if goal.measure == "value":
        return Progress(current=value, cost=max(goal.target - value, ZERO))

    if goal.measure == "annual_income":
        if not income:
            raise MissingData("dividend")
        if not value:
            raise MissingData("price")
        # Buying more of the same mix keeps today's yield.
        return Progress(
            current=income,
            cost=max(goal.target - income, ZERO) * value / income,
        )

    # Each holding that pays a dividend has to reach the target.
    payers = held_dividend_payers(stocks).values()

    if not payers:
        raise MissingData("dividend")

    return Progress(
        current=min(stock.measured(goal.measure) for stock in payers),
        cost=sum(
            (stock.shares_to_buy(goal) * stock.known_price() for stock in payers),
            ZERO,
        ),
    )


def security_progress(goal: Goal, stock: Stock) -> Progress:
    shares_to_buy = stock.shares_to_buy(goal)

    return Progress(
        current=stock.measured(goal.measure),
        cost=shares_to_buy * stock.known_price(),
        shares_to_buy=shares_to_buy,
    )


def describe_goal(goal: Goal, stocks: dict[UUID, Stock]) -> GoalResponse:
    described = {
        "id": goal.id,
        "symbol": goal.security.symbol if goal.security else None,
        "measure": goal.measure,
        "target": goal.target,
    }

    try:
        if goal.security_id:
            stock = stocks[goal.security_id]
            progress = security_progress(goal, stock)
            income = stock.annual_income
        else:
            progress = account_progress(goal, stocks)
            income = sum((item.annual_income for item in stocks.values()), ZERO)
    except MissingData as error:
        return GoalResponse(
            **described,
            current=None,
            percent=None,
            shares_to_buy=None,
            cost=None,
            years_by_reinvesting=None,
            missing=error.item,
        )

    return GoalResponse(
        **described,
        current=quantize_shares(progress.current),
        percent=quantize_money(min(progress.current / goal.target, Decimal("1")) * 100),
        shares_to_buy=quantize_shares(progress.shares_to_buy),
        cost=quantize_money(progress.cost),
        years_by_reinvesting=(
            quantize_money(progress.cost / income) if income else None
        ),
        missing=None,
    )


def planned_shares(
    security_id: UUID, stock: Stock, goals: list[Goal]
) -> Decimal:
    """Shares that meet every goal for this holding."""
    to_buy = ZERO

    for goal in goals:
        applies = goal.security_id == security_id or (
            goal.security_id is None
            and goal.measure == "reinvest_shares"
            and stock.shares > 0
        )

        if applies:
            try:
                to_buy = max(to_buy, stock.shares_to_buy(goal))
            except MissingData:
                continue

    return stock.shares + to_buy


def build_plan(db: Session, account_id: UUID) -> PlanResponse:
    goals = (
        db.query(Goal)
        .filter(Goal.account_id == account_id)
        .order_by(Goal.created_at, Goal.id)
        .all()
    )
    stocks = load_stocks(db, account_id, goals)

    holdings = []
    totals = dict.fromkeys(PlanTotalsResponse.model_fields, ZERO)

    for security_id, stock in stocks.items():
        planned = planned_shares(security_id, stock, goals)
        price = stock.price or ZERO
        amounts = {
            "value": stock.value,
            "planned_value": planned * price,
            "annual_income": stock.annual_income,
            "planned_annual_income": planned * stock.annual_dividend,
            "cost": (planned - stock.shares) * price,
        }

        for name, amount in amounts.items():
            totals[name] += amount

        if stock.price is None:
            amounts.update(value=None, planned_value=None, cost=None)

        holdings.append(
            PlannedHoldingResponse(
                symbol=stock.symbol,
                company=stock.company,
                price=quantize_price(stock.price),
                shares=quantize_shares(stock.shares),
                planned_shares=quantize_shares(planned),
                **{
                    name: quantize_money(amount)
                    for name, amount in amounts.items()
                },
            )
        )

    return PlanResponse(
        goals=[describe_goal(goal, stocks) for goal in goals],
        holdings=holdings,
        totals=PlanTotalsResponse(
            **{name: quantize_money(amount) for name, amount in totals.items()}
        ),
    )
