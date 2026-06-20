"""Market metadata and candle data routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_active_token, get_current_user
from app.db.session import get_db
from app.deriv.markets import SUPPORTED_MARKETS, resolve_symbol
from app.models.enums import TIMEFRAME_SECONDS, Timeframe
from app.models.user import User
from app.services.market_data import fetch_timeframes

router = APIRouter(prefix="/api/markets", tags=["markets"])


@router.get("")
def list_markets() -> list[dict]:
    return [
        {
            "key": m.key,
            "symbol": m.symbol,
            "display_name": m.display_name,
            "category": m.category,
        }
        for m in SUPPORTED_MARKETS
    ]


@router.get("/candles")
async def candles(
    symbol: str = Query(...),
    timeframe: Timeframe = Query(Timeframe.M5),
    count: int = Query(200, ge=10, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    resolved = resolve_symbol(symbol)
    token = get_active_token(db, current_user.id)
    data = await fetch_timeframes(resolved, [timeframe], api_token=token, count=count)
    series = data.get(timeframe, [])
    if not series:
        raise HTTPException(status_code=404, detail="No candle data")
    return {
        "symbol": resolved,
        "timeframe": timeframe.value,
        "granularity": TIMEFRAME_SECONDS[timeframe],
        "candles": [
            {
                "time": c.epoch,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
            }
            for c in series
        ],
    }
