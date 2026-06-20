"""Signal generation and history routes."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_active_token, get_current_user
from app.db.session import get_db
from app.deriv.markets import ALL_SYMBOLS, resolve_symbol
from app.models.user import User
from app.services.signals import generate_signal, list_signals

router = APIRouter(prefix="/api/signals", tags=["signals"])


@router.post("/scan")
async def scan(
    symbol: str | None = Query(None, description="Single symbol; omit to scan all"),
    min_confidence: float = Query(70.0, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    token = get_active_token(db, current_user.id)
    symbols = [resolve_symbol(symbol)] if symbol else ALL_SYMBOLS
    results = []
    for sym in symbols:
        result = await generate_signal(
            sym,
            api_token=token,
            min_confidence=min_confidence,
            db=db,
            user_id=current_user.id,
        )
        results.append(result.as_dict())
    results.sort(key=lambda r: r["confidence"], reverse=True)
    return results


@router.get("/history")
def history(
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    signals = list_signals(db, user_id=current_user.id, limit=limit)
    out = []
    for s in signals:
        out.append(
            {
                "id": s.id,
                "symbol": s.symbol,
                "direction": s.direction.value,
                "bias": s.bias.value,
                "confidence": s.confidence,
                "risk_rating": s.risk_rating.value,
                "entry_price": s.entry_price,
                "stop_loss": s.stop_loss,
                "take_profit": s.take_profit,
                "status": s.status.value,
                "reasons": json.loads(s.reasons) if s.reasons else [],
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
        )
    return out
