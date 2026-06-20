"""Performance analytics computed from stored trades."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import TradeStatus
from app.models.trade import Trade


def _closed_trades(db: Session, user_id: int) -> list[Trade]:
    stmt = (
        select(Trade)
        .where(Trade.user_id == user_id, Trade.status == TradeStatus.CLOSED)
        .order_by(Trade.created_at.asc())
    )
    return list(db.scalars(stmt).all())


def win_rate_stats(db: Session, user_id: int) -> dict:
    trades = _closed_trades(db, user_id)
    total = len(trades)
    wins = sum(1 for t in trades if t.profit_loss > 0)
    losses = sum(1 for t in trades if t.profit_loss < 0)
    gross_profit = sum(t.profit_loss for t in trades if t.profit_loss > 0)
    gross_loss = abs(sum(t.profit_loss for t in trades if t.profit_loss < 0))
    return {
        "total_trades": total,
        "wins": wins,
        "losses": losses,
        "win_rate": round((wins / total) * 100, 1) if total else 0.0,
        "net_pnl": round(sum(t.profit_loss for t in trades), 2),
        "profit_factor": round(gross_profit / gross_loss, 2) if gross_loss else None,
        "avg_win": round(gross_profit / wins, 2) if wins else 0.0,
        "avg_loss": round(gross_loss / losses, 2) if losses else 0.0,
    }


def equity_curve(db: Session, user_id: int, starting_balance: float = 0.0) -> list[dict]:
    trades = _closed_trades(db, user_id)
    equity = starting_balance
    curve: list[dict] = []
    for t in trades:
        equity += t.profit_loss
        curve.append(
            {
                "timestamp": t.created_at.isoformat() if t.created_at else None,
                "equity": round(equity, 2),
                "pnl": round(t.profit_loss, 2),
                "symbol": t.symbol,
            }
        )
    return curve


def drawdown_stats(db: Session, user_id: int, starting_balance: float = 0.0) -> dict:
    curve = equity_curve(db, user_id, starting_balance)
    peak = starting_balance
    max_dd = 0.0
    max_dd_pct = 0.0
    for point in curve:
        equity = point["equity"]
        peak = max(peak, equity)
        dd = peak - equity
        max_dd = max(max_dd, dd)
        if peak > 0:
            max_dd_pct = max(max_dd_pct, (dd / peak) * 100)
    return {
        "max_drawdown": round(max_dd, 2),
        "max_drawdown_percent": round(max_dd_pct, 2),
    }


def monthly_report(db: Session, user_id: int) -> list[dict]:
    trades = _closed_trades(db, user_id)
    buckets: dict[str, list[Trade]] = defaultdict(list)
    for t in trades:
        if t.created_at:
            buckets[t.created_at.strftime("%Y-%m")].append(t)
    report = []
    for month, items in sorted(buckets.items()):
        wins = sum(1 for t in items if t.profit_loss > 0)
        report.append(
            {
                "month": month,
                "trades": len(items),
                "win_rate": round((wins / len(items)) * 100, 1) if items else 0.0,
                "net_pnl": round(sum(t.profit_loss for t in items), 2),
            }
        )
    return report


def period_pnl(db: Session, user_id: int) -> dict:
    now = datetime.now(UTC)
    trades = _closed_trades(db, user_id)

    def total_since(delta: timedelta) -> float:
        cutoff = now - delta
        total = 0.0
        for t in trades:
            if t.created_at and t.created_at >= cutoff:
                total += t.profit_loss
        return round(total, 2)

    return {
        "daily_pnl": total_since(timedelta(days=1)),
        "weekly_pnl": total_since(timedelta(days=7)),
        "monthly_pnl": total_since(timedelta(days=30)),
    }
