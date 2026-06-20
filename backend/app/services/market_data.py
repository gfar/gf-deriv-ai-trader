"""Fetch multi-timeframe candle data, falling back to synthetic data offline."""

from __future__ import annotations

from app.core.logging import get_logger
from app.deriv.client import DerivAPIError, DerivClient
from app.deriv.synthetic import generate_candles
from app.engine.types import Candle
from app.models.enums import TIMEFRAME_SECONDS, Timeframe

logger = get_logger(__name__)


async def fetch_timeframes(
    symbol: str,
    timeframes: list[Timeframe],
    api_token: str | None = None,
    count: int = 200,
) -> dict[Timeframe, list[Candle]]:
    """Return candles per timeframe.

    Uses the live Deriv API when a token is supplied; otherwise (or on error)
    returns synthetic candles so the engine remains demonstrable.
    """
    result: dict[Timeframe, list[Candle]] = {}

    if api_token:
        try:
            async with DerivClient(api_token=api_token) as client:
                for tf in timeframes:
                    granularity = TIMEFRAME_SECONDS[tf]
                    result[tf] = await client.candles(symbol, granularity, count)
            return result
        except (DerivAPIError, OSError) as exc:
            logger.warning("Live candle fetch failed (%s); using synthetic data.", exc)

    for tf in timeframes:
        granularity = TIMEFRAME_SECONDS[tf]
        result[tf] = generate_candles(symbol, granularity, count, seed=granularity)
    return result
