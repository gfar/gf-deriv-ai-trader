"""Core data structures shared across the engine."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass(slots=True)
class Candle:
    epoch: int
    open: float
    high: float
    low: float
    close: float

    @property
    def is_bullish(self) -> bool:
        return self.close >= self.open


def candles_to_frame(candles: list[Candle]) -> pd.DataFrame:
    """Convert a list of candles into an OHLC DataFrame indexed by epoch."""
    if not candles:
        return pd.DataFrame(columns=["epoch", "open", "high", "low", "close"])
    frame = pd.DataFrame(
        {
            "epoch": [c.epoch for c in candles],
            "open": [c.open for c in candles],
            "high": [c.high for c in candles],
            "low": [c.low for c in candles],
            "close": [c.close for c in candles],
        }
    )
    return frame


@dataclass(slots=True)
class IndicatorSnapshot:
    """Latest values of classic technical indicators for one timeframe."""

    rsi: float | None = None
    macd: float | None = None
    macd_signal: float | None = None
    macd_hist: float | None = None
    atr: float | None = None
    bb_upper: float | None = None
    bb_middle: float | None = None
    bb_lower: float | None = None
    ema_50: float | None = None
    ema_200: float | None = None
    close: float | None = None

    def as_dict(self) -> dict[str, float | None]:
        return {
            "rsi": self.rsi,
            "macd": self.macd,
            "macd_signal": self.macd_signal,
            "macd_hist": self.macd_hist,
            "atr": self.atr,
            "bb_upper": self.bb_upper,
            "bb_middle": self.bb_middle,
            "bb_lower": self.bb_lower,
            "ema_50": self.ema_50,
            "ema_200": self.ema_200,
            "close": self.close,
        }


@dataclass(slots=True)
class SmcSnapshot:
    """Smart Money Concepts structure read for one timeframe."""

    bos: str | None = None  # "BULLISH" | "BEARISH" | None
    choch: str | None = None
    in_bullish_order_block: bool = False
    in_bearish_order_block: bool = False
    bullish_fvg: bool = False
    bearish_fvg: bool = False
    liquidity_sweep: str | None = None  # "BULLISH" | "BEARISH" | None
    near_support: bool = False
    near_resistance: bool = False
    supply_zone: bool = False
    demand_zone: bool = False

    def active_concepts(self) -> list[str]:
        out: list[str] = []
        if self.bos:
            out.append(f"{self.bos.title()} BOS")
        if self.choch:
            out.append(f"{self.choch.title()} CHOCH")
        if self.in_bullish_order_block:
            out.append("Bullish Order Block retest")
        if self.in_bearish_order_block:
            out.append("Bearish Order Block retest")
        if self.bullish_fvg:
            out.append("Bullish Fair Value Gap")
        if self.bearish_fvg:
            out.append("Bearish Fair Value Gap")
        if self.liquidity_sweep:
            out.append(f"{self.liquidity_sweep.title()} liquidity sweep")
        if self.demand_zone:
            out.append("Demand zone")
        if self.supply_zone:
            out.append("Supply zone")
        if self.near_support:
            out.append("At support")
        if self.near_resistance:
            out.append("At resistance")
        return out


@dataclass(slots=True)
class TimeframeAnalysis:
    timeframe: str
    indicators: IndicatorSnapshot = field(default_factory=IndicatorSnapshot)
    smc: SmcSnapshot = field(default_factory=SmcSnapshot)
    # Per-timeframe directional score in [-1, 1]; positive = bullish.
    score: float = 0.0

    def as_dict(self) -> dict[str, object]:
        return {
            "timeframe": self.timeframe,
            "score": round(self.score, 3),
            "indicators": self.indicators.as_dict(),
            "smc": self.smc.active_concepts(),
        }


def safe_last(series: pd.Series | np.ndarray) -> float | None:
    """Return the last finite value of a series, or None."""
    if series is None or len(series) == 0:
        return None
    value = float(series[-1]) if isinstance(series, np.ndarray) else float(series.iloc[-1])
    if np.isnan(value) or np.isinf(value):
        return None
    return value
