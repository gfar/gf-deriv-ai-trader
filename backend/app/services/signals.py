"""Generate, persist and retrieve trade signals."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.analyzer import SignalResult, analyze_symbol
from app.models.enums import SignalStatus, Timeframe
from app.models.signal import Signal
from app.services.learning import confidence_adjustment
from app.services.market_data import fetch_timeframes

DEFAULT_TIMEFRAMES = [
    Timeframe.M1,
    Timeframe.M5,
    Timeframe.M15,
    Timeframe.H1,
    Timeframe.H4,
]


async def generate_signal(
    symbol: str,
    *,
    api_token: str | None = None,
    min_confidence: float = 70.0,
    db: Session | None = None,
    user_id: int | None = None,
) -> SignalResult:
    """Analyze a symbol and (optionally) persist the resulting signal."""
    candles = await fetch_timeframes(symbol, DEFAULT_TIMEFRAMES, api_token=api_token)
    result = analyze_symbol(symbol, candles, min_confidence=min_confidence)

    # AI learning: nudge confidence based on the historical edge of this setup.
    if db is not None:
        adj = confidence_adjustment(db, result.setup_key)
        result.confidence = max(0.0, min(100.0, result.confidence + adj))
        if adj:
            result.reasons.append(
                f"AI learning adjustment: {adj:+.1f} (setup {result.setup_key})"
            )

    if db is not None and result.confidence >= min_confidence:
        persist_signal(db, result, user_id=user_id)
    return result


def persist_signal(
    db: Session, result: SignalResult, user_id: int | None = None
) -> Signal:
    signal = Signal(
        user_id=user_id,
        symbol=result.symbol,
        direction=result.direction,
        bias=result.bias,
        confidence=result.confidence,
        risk_rating=result.risk_rating,
        entry_price=result.entry_price,
        stop_loss=result.stop_loss,
        take_profit=result.take_profit,
        reasons=json.dumps(result.reasons),
        timeframe_breakdown=json.dumps(result.timeframe_breakdown),
        status=SignalStatus.GENERATED,
    )
    db.add(signal)
    db.commit()
    db.refresh(signal)
    return signal


def list_signals(db: Session, user_id: int | None = None, limit: int = 50) -> list[Signal]:
    stmt = select(Signal).order_by(Signal.created_at.desc()).limit(limit)
    if user_id is not None:
        stmt = stmt.where(Signal.user_id == user_id)
    return list(db.scalars(stmt).all())
