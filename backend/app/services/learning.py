"""AI learning module: track setup outcomes and adjust trade scoring.

A "setup key" fingerprints which confluences were present (e.g. ``BOS|OB|RSI``).
As realized outcomes accumulate, the win-rate edge of each setup nudges the
confidence of future signals up or down. Intentionally simple and explainable.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit import SetupOutcome

MAX_ADJUSTMENT = 10.0  # cap the confidence delta at +/- 10 points
MIN_SAMPLES = 5  # require a minimum sample before trusting the edge


def record_outcome(
    db: Session,
    *,
    setup_key: str,
    symbol: str,
    confidence: float,
    profit_loss: float,
    user_id: int | None = None,
    signal_id: int | None = None,
) -> SetupOutcome:
    result = 1 if profit_loss > 0 else (-1 if profit_loss < 0 else 0)
    outcome = SetupOutcome(
        user_id=user_id,
        signal_id=signal_id,
        symbol=symbol,
        setup_key=setup_key,
        confidence=confidence,
        result=result,
        profit_loss=profit_loss,
    )
    db.add(outcome)
    db.commit()
    db.refresh(outcome)
    return outcome


def confidence_adjustment(db: Session, setup_key: str) -> float:
    """Return a confidence delta in [-MAX_ADJUSTMENT, +MAX_ADJUSTMENT]."""
    if not setup_key or setup_key == "NONE":
        return 0.0
    rows = db.execute(
        select(
            func.count(SetupOutcome.id),
            func.sum(SetupOutcome.result),
        ).where(SetupOutcome.setup_key == setup_key)
    ).one()
    total = rows[0] or 0
    net = rows[1] or 0
    if total < MIN_SAMPLES:
        return 0.0
    # Net win rate edge in [-1, 1] scaled to the adjustment cap.
    edge = net / total
    return round(edge * MAX_ADJUSTMENT, 1)


def setup_leaderboard(db: Session, limit: int = 20) -> list[dict]:
    rows = db.execute(
        select(
            SetupOutcome.setup_key,
            func.count(SetupOutcome.id).label("n"),
            func.sum(SetupOutcome.result).label("net"),
            func.sum(SetupOutcome.profit_loss).label("pnl"),
        )
        .group_by(SetupOutcome.setup_key)
        .order_by(func.sum(SetupOutcome.profit_loss).desc())
        .limit(limit)
    ).all()
    out = []
    for setup_key, n, net, pnl in rows:
        wins = (n + (net or 0)) / 2 if n else 0
        out.append(
            {
                "setup_key": setup_key,
                "samples": int(n),
                "win_rate": round((wins / n) * 100, 1) if n else 0.0,
                "net_pnl": round(float(pnl or 0), 2),
            }
        )
    return out
