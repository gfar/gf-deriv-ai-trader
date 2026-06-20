"""Classic technical indicators implemented on pandas/numpy.

Pure functions so they are trivial to unit test and reuse. Every public helper
accepts an OHLC DataFrame and returns either a pandas Series or a scalar.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.engine.types import IndicatorSnapshot, safe_last


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - (100.0 / (1.0 + rs))
    return out.fillna(50.0)


def macd(
    close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[pd.Series, pd.Series, pd.Series]:
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high, low, close = df["high"], df["low"], df["close"]
    prev_close = close.shift(1)
    true_range = pd.concat(
        [
            (high - low).abs(),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False).mean()


def bollinger_bands(
    close: pd.Series, period: int = 20, num_std: float = 2.0
) -> tuple[pd.Series, pd.Series, pd.Series]:
    middle = close.rolling(window=period, min_periods=1).mean()
    std = close.rolling(window=period, min_periods=1).std(ddof=0)
    upper = middle + num_std * std
    lower = middle - num_std * std
    return upper, middle, lower


def compute_snapshot(df: pd.DataFrame) -> IndicatorSnapshot:
    """Compute the latest value of every indicator from an OHLC frame."""
    if df.empty:
        return IndicatorSnapshot()

    close = df["close"]
    macd_line, signal_line, hist = macd(close)
    bb_u, bb_m, bb_l = bollinger_bands(close)

    return IndicatorSnapshot(
        rsi=safe_last(rsi(close)),
        macd=safe_last(macd_line),
        macd_signal=safe_last(signal_line),
        macd_hist=safe_last(hist),
        atr=safe_last(atr(df)),
        bb_upper=safe_last(bb_u),
        bb_middle=safe_last(bb_m),
        bb_lower=safe_last(bb_l),
        ema_50=safe_last(ema(close, 50)),
        ema_200=safe_last(ema(close, 200)),
        close=safe_last(close),
    )
