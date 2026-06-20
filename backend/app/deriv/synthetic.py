"""Synthetic candle generator used as a fallback / for demo and tests.

When no Deriv API token is available, the platform can still showcase the
analysis engine end-to-end using deterministic-ish random walks that mimic the
behaviour of Boom/Crash (occasional spikes) and Volatility (smooth) indices.
"""

from __future__ import annotations

import math
import random
import time

from app.engine.types import Candle


def generate_candles(
    symbol: str, granularity: int, count: int = 200, seed: int | None = None
) -> list[Candle]:
    rng = random.Random(seed if seed is not None else hash(symbol) & 0xFFFF)
    now = int(time.time())
    start = now - granularity * count

    is_boom = symbol.upper().startswith("BOOM")
    is_crash = symbol.upper().startswith("CRASH")
    base = 1000.0 + (hash(symbol) % 500)
    vol = base * 0.0015

    candles: list[Candle] = []
    price = base
    for i in range(count):
        drift = math.sin(i / 18.0) * vol * 0.5
        step = rng.gauss(0, vol) + drift
        # Boom: rare strong up spikes; Crash: rare strong down spikes.
        if is_boom and rng.random() < 0.01:
            step += vol * 8
        if is_crash and rng.random() < 0.01:
            step -= vol * 8

        open_p = price
        close_p = max(0.01, price + step)
        high_p = max(open_p, close_p) + abs(rng.gauss(0, vol * 0.4))
        low_p = min(open_p, close_p) - abs(rng.gauss(0, vol * 0.4))
        candles.append(
            Candle(
                epoch=start + i * granularity,
                open=round(open_p, 4),
                high=round(high_p, 4),
                low=round(low_p, 4),
                close=round(close_p, 4),
            )
        )
        price = close_p
    return candles
