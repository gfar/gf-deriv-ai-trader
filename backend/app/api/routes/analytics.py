"""Analytics routes: win rate, equity curve, drawdown, monthly report, learning."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_active_token, get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.account import account_summary
from app.services.analytics import (
    drawdown_stats,
    equity_curve,
    monthly_report,
    win_rate_stats,
)
from app.services.learning import setup_leaderboard

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
async def overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    token = get_active_token(db, current_user.id)
    summary = await account_summary(db, current_user.id, token)
    starting = summary.get("balance") or 0.0
    return {
        "account": summary,
        "win_rate": win_rate_stats(db, current_user.id),
        "drawdown": drawdown_stats(db, current_user.id, starting),
    }


@router.get("/equity-curve")
def equity(
    starting_balance: float = Query(0.0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return equity_curve(db, current_user.id, starting_balance)


@router.get("/monthly")
def monthly(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return monthly_report(db, current_user.id)


@router.get("/learning")
def learning(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return setup_leaderboard(db)
