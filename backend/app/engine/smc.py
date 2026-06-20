"""Smart Money Concepts (SMC) structure detection.

These are pragmatic, well-documented heuristics — not a claim of institutional
order flow. They detect swing structure (BOS/CHOCH), order blocks, fair value
gaps, liquidity sweeps and supply/demand / support/resistance proximity from raw
OHLC data. Each is intentionally simple and unit-testable.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.engine.types import SmcSnapshot


def _swing_points(df: pd.DataFrame, lookback: int = 2) -> tuple[list[int], list[int]]:
    """Return indices of swing highs and swing lows using a fractal window."""
    highs, lows = [], []
    high, low = df["high"].to_numpy(), df["low"].to_numpy()
    n = len(df)
    for i in range(lookback, n - lookback):
        window_high = high[i - lookback : i + lookback + 1]
        window_low = low[i - lookback : i + lookback + 1]
        if high[i] == window_high.max() and (window_high == high[i]).sum() == 1:
            highs.append(i)
        if low[i] == window_low.min() and (window_low == low[i]).sum() == 1:
            lows.append(i)
    return highs, lows


def _detect_bos_choch(
    df: pd.DataFrame, highs: list[int], lows: list[int]
) -> tuple[str | None, str | None]:
    """Detect Break of Structure and Change of Character on the latest close."""
    if df.empty or (not highs and not lows):
        return None, None

    close = float(df["close"].iloc[-1])
    last_swing_high = df["high"].iloc[highs[-1]] if highs else None
    last_swing_low = df["low"].iloc[lows[-1]] if lows else None

    bos: str | None = None
    if last_swing_high is not None and close > float(last_swing_high):
        bos = "BULLISH"
    elif last_swing_low is not None and close < float(last_swing_low):
        bos = "BEARISH"

    # CHOCH: a break opposite to the prevailing swing trend.
    choch: str | None = None
    if len(highs) >= 2 and len(lows) >= 2:
        rising = df["high"].iloc[highs[-1]] > df["high"].iloc[highs[-2]]
        falling = df["low"].iloc[lows[-1]] < df["low"].iloc[lows[-2]]
        if rising and bos == "BEARISH":
            choch = "BEARISH"
        elif falling and bos == "BULLISH":
            choch = "BULLISH"
    return bos, choch


def _order_blocks(df: pd.DataFrame, atr_value: float) -> tuple[bool, bool]:
    """Detect if price is retesting the last bullish/bearish order block.

    An order block is the last opposite candle before a strong impulsive move.
    """
    if len(df) < 5:
        return False, False
    close = float(df["close"].iloc[-1])
    body = (df["close"] - df["open"]).abs()
    impulse = body > (1.5 * body.rolling(10, min_periods=1).mean())

    in_bull_ob = in_bear_ob = False
    tol = atr_value if atr_value else (df["close"].iloc[-1] * 0.001)
    for i in range(len(df) - 2, 1, -1):
        if not bool(impulse.iloc[i]):
            continue
        # Bullish impulse up -> last down candle before it is bullish OB.
        if df["close"].iloc[i] > df["open"].iloc[i]:
            for j in range(i - 1, max(i - 4, 0), -1):
                if df["close"].iloc[j] < df["open"].iloc[j]:
                    lo, hi = df["low"].iloc[j], df["high"].iloc[j]
                    if lo - tol <= close <= hi + tol:
                        in_bull_ob = True
                    break
        else:  # bearish impulse down -> last up candle before it is bearish OB.
            for j in range(i - 1, max(i - 4, 0), -1):
                if df["close"].iloc[j] > df["open"].iloc[j]:
                    lo, hi = df["low"].iloc[j], df["high"].iloc[j]
                    if lo - tol <= close <= hi + tol:
                        in_bear_ob = True
                    break
        if in_bull_ob or in_bear_ob:
            break
    return in_bull_ob, in_bear_ob


def _fair_value_gaps(df: pd.DataFrame) -> tuple[bool, bool]:
    """Detect a fresh 3-candle fair value gap near the current price."""
    if len(df) < 3:
        return False, False
    high = df["high"].to_numpy()
    low = df["low"].to_numpy()
    bull_fvg = bear_fvg = False
    # Inspect the most recent few 3-candle windows.
    for i in range(len(df) - 1, 1, -1):
        # Bullish FVG: gap between candle i-2 high and candle i low.
        if low[i] > high[i - 2]:
            bull_fvg = True
            break
        if high[i] < low[i - 2]:
            bear_fvg = True
            break
        if i < len(df) - 4:
            break
    return bull_fvg, bear_fvg


def _liquidity_sweep(df: pd.DataFrame, highs: list[int], lows: list[int]) -> str | None:
    """Detect a wick that swept a prior swing then closed back inside it."""
    if len(df) < 3:
        return None
    last = df.iloc[-1]
    if highs:
        swept_high = float(df["high"].iloc[highs[-1]])
        if float(last["high"]) > swept_high and float(last["close"]) < swept_high:
            return "BEARISH"
    if lows:
        swept_low = float(df["low"].iloc[lows[-1]])
        if float(last["low"]) < swept_low and float(last["close"]) > swept_low:
            return "BULLISH"
    return None


def _sr_zones(df: pd.DataFrame, atr_value: float) -> tuple[bool, bool, bool, bool]:
    """Proximity to recent support/resistance and supply/demand extremes."""
    if df.empty:
        return False, False, False, False
    window = df.tail(50)
    close = float(df["close"].iloc[-1])
    resistance = float(window["high"].max())
    support = float(window["low"].min())
    tol = atr_value if atr_value else close * 0.002

    near_res = abs(close - resistance) <= tol
    near_sup = abs(close - support) <= tol
    # Supply/demand reuse extremes with a slightly wider band.
    supply = abs(close - resistance) <= tol * 2
    demand = abs(close - support) <= tol * 2
    return near_sup, near_res, supply, demand


def analyze_smc(df: pd.DataFrame, atr_value: float | None = None) -> SmcSnapshot:
    """Run all SMC detectors and return a structured snapshot."""
    if df.empty or len(df) < 5:
        return SmcSnapshot()

    atr_val = float(atr_value) if atr_value and not np.isnan(atr_value) else 0.0
    highs, lows = _swing_points(df)
    bos, choch = _detect_bos_choch(df, highs, lows)
    bull_ob, bear_ob = _order_blocks(df, atr_val)
    bull_fvg, bear_fvg = _fair_value_gaps(df)
    sweep = _liquidity_sweep(df, highs, lows)
    near_sup, near_res, supply, demand = _sr_zones(df, atr_val)

    return SmcSnapshot(
        bos=bos,
        choch=choch,
        in_bullish_order_block=bull_ob,
        in_bearish_order_block=bear_ob,
        bullish_fvg=bull_fvg,
        bearish_fvg=bear_fvg,
        liquidity_sweep=sweep,
        near_support=near_sup,
        near_resistance=near_res,
        supply_zone=supply,
        demand_zone=demand,
    )
