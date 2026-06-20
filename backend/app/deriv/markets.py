"""Supported synthetic-index markets and their Deriv symbol codes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Market:
    key: str  # internal key
    symbol: str  # Deriv API symbol
    display_name: str
    category: str


# Deriv synthetic index symbols. The "300" Boom/Crash use the "N" suffix codes.
SUPPORTED_MARKETS: list[Market] = [
    Market("boom_300", "BOOM300N", "Boom 300", "boom"),
    Market("boom_500", "BOOM500", "Boom 500", "boom"),
    Market("boom_1000", "BOOM1000", "Boom 1000", "boom"),
    Market("crash_300", "CRASH300N", "Crash 300", "crash"),
    Market("crash_500", "CRASH500", "Crash 500", "crash"),
    Market("crash_1000", "CRASH1000", "Crash 1000", "crash"),
    Market("volatility_10", "R_10", "Volatility 10", "volatility"),
    Market("volatility_25", "R_25", "Volatility 25", "volatility"),
    Market("volatility_50", "R_50", "Volatility 50", "volatility"),
    Market("volatility_75", "R_75", "Volatility 75", "volatility"),
    Market("volatility_100", "R_100", "Volatility 100", "volatility"),
]

SYMBOL_BY_KEY: dict[str, Market] = {m.key: m for m in SUPPORTED_MARKETS}
MARKET_BY_SYMBOL: dict[str, Market] = {m.symbol: m for m in SUPPORTED_MARKETS}
ALL_SYMBOLS: list[str] = [m.symbol for m in SUPPORTED_MARKETS]


def resolve_symbol(value: str) -> str:
    """Accept either an internal key or a raw Deriv symbol and return the symbol."""
    if value in SYMBOL_BY_KEY:
        return SYMBOL_BY_KEY[value].symbol
    return value
