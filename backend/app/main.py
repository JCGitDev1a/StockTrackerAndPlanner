from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.auth import router as auth_router
from app.db.session import get_db
from fastapi.middleware.cors import CORSMiddleware

from app.api.accounts import router as accounts_router
from app.api.portfolio import router as portfolio_router
from app.api.plan import router as plan_router
from app.api.securities import router as securities_router
from app.api.positions import router as positions_router
from app.api.transactions import router as transactions_router
from app.api.holdings import router as holdings_router
from app.api.market_data import router as market_data_router
from app.api.dividends import router as dividends_router
from app.api.dividend_events import router as dividend_events_router
from app.api.dashboard import router as dashboard_router
from app.api.allocation import router as allocation_router
from app.api.market_data_admin import router as market_data_admin_router
from app.api.market_data_bulk import router as market_data_bulk_router
from app.api.market_data_stale import router as market_data_stale_router
from app.api.market_data_quality import router as market_data_quality_router
from app.api.dashboard_status import router as dashboard_status_router
from app.api.performance import router as performance_router
from app.api.transaction_summary import (
    router as transaction_summary_router,
)
from app.api.portfolio_snapshots import (
    router as portfolio_snapshots_router,
)
from app.api.price_history import router as price_history_router

app = FastAPI(title="Stock Tracker and Planner API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://10.250.250.225:3000",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(portfolio_router)
app.include_router(plan_router)
app.include_router(securities_router)
app.include_router(positions_router)
app.include_router(transactions_router)
app.include_router(holdings_router)
app.include_router(market_data_router)
app.include_router(dividends_router)
app.include_router(dividend_events_router)
app.include_router(dashboard_router)
app.include_router(allocation_router)
app.include_router(market_data_admin_router)
app.include_router(market_data_bulk_router)
app.include_router(market_data_stale_router)
app.include_router(market_data_quality_router)
app.include_router(dashboard_status_router)
app.include_router(performance_router)
app.include_router(transaction_summary_router)
app.include_router(portfolio_snapshots_router)
app.include_router(price_history_router)

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/health/db")
def database_health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"database": "ok"}
