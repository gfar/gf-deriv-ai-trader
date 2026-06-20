"""Shared enumerations used across models, schemas, and the engine."""

import enum


class TradeDirection(str, enum.Enum):
    BUY = "BUY"
    SELL = "SELL"


class MarketBias(str, enum.Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


class RiskRating(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class RiskMode(str, enum.Enum):
    CONSERVATIVE = "CONSERVATIVE"  # 1%
    MODERATE = "MODERATE"  # 2%
    AGGRESSIVE = "AGGRESSIVE"  # 3%


class ExecutionMode(str, enum.Enum):
    SIGNAL_ONLY = "SIGNAL_ONLY"
    SEMI_AUTO = "SEMI_AUTO"
    FULLY_AUTO = "FULLY_AUTO"


class SignalStatus(str, enum.Enum):
    GENERATED = "GENERATED"
    NOTIFIED = "NOTIFIED"
    CONFIRMED = "CONFIRMED"
    EXECUTED = "EXECUTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class TradeStatus(str, enum.Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"
    ERROR = "ERROR"


class Timeframe(str, enum.Enum):
    M1 = "M1"
    M5 = "M5"
    M15 = "M15"
    H1 = "H1"
    H4 = "H4"


# Granularity in seconds for each timeframe (matches Deriv candle granularity).
TIMEFRAME_SECONDS: dict[Timeframe, int] = {
    Timeframe.M1: 60,
    Timeframe.M5: 300,
    Timeframe.M15: 900,
    Timeframe.H1: 3600,
    Timeframe.H4: 14400,
}

RISK_MODE_PERCENT: dict[RiskMode, float] = {
    RiskMode.CONSERVATIVE: 1.0,
    RiskMode.MODERATE: 2.0,
    RiskMode.AGGRESSIVE: 3.0,
}
