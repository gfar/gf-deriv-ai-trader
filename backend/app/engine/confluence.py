"""Per-timeframe confluence scoring.

Combines classic indicators and SMC structure into a single directional score in
[-1, 1] (positive = bullish) together with the list of contributing reasons.
"""

from __future__ import annotations

from app.engine.types import IndicatorSnapshot, SmcSnapshot


def _indicator_score(ind: IndicatorSnapshot) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []

    if ind.rsi is not None:
        if ind.rsi < 30:
            score += 0.25
            reasons.append(f"RSI oversold ({ind.rsi:.0f})")
        elif ind.rsi > 70:
            score -= 0.25
            reasons.append(f"RSI overbought ({ind.rsi:.0f})")
        elif 45 <= ind.rsi <= 55:
            pass
        elif ind.rsi >= 55:
            score += 0.1
            reasons.append("RSI bullish momentum")
        else:
            score -= 0.1
            reasons.append("RSI bearish momentum")

    if ind.macd is not None and ind.macd_signal is not None:
        if ind.macd > ind.macd_signal:
            score += 0.2
            reasons.append("MACD bullish cross")
        else:
            score -= 0.2
            reasons.append("MACD bearish cross")

    if ind.ema_50 is not None and ind.ema_200 is not None:
        if ind.ema_50 > ind.ema_200:
            score += 0.2
            reasons.append("EMA50 above EMA200 (uptrend)")
        else:
            score -= 0.2
            reasons.append("EMA50 below EMA200 (downtrend)")

    if ind.close is not None and ind.ema_50 is not None:
        if ind.close > ind.ema_50:
            score += 0.1
        else:
            score -= 0.1

    if (
        ind.close is not None
        and ind.bb_lower is not None
        and ind.bb_upper is not None
    ):
        if ind.close <= ind.bb_lower:
            score += 0.15
            reasons.append("Price at lower Bollinger Band")
        elif ind.close >= ind.bb_upper:
            score -= 0.15
            reasons.append("Price at upper Bollinger Band")

    return score, reasons


def _smc_score(smc: SmcSnapshot) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []

    if smc.bos == "BULLISH":
        score += 0.35
        reasons.append("Bullish BOS")
    elif smc.bos == "BEARISH":
        score -= 0.35
        reasons.append("Bearish BOS")

    if smc.choch == "BULLISH":
        score += 0.2
        reasons.append("Bullish CHOCH")
    elif smc.choch == "BEARISH":
        score -= 0.2
        reasons.append("Bearish CHOCH")

    if smc.in_bullish_order_block:
        score += 0.25
        reasons.append("Bullish order block retest")
    if smc.in_bearish_order_block:
        score -= 0.25
        reasons.append("Bearish order block retest")

    if smc.bullish_fvg:
        score += 0.15
        reasons.append("Bullish fair value gap")
    if smc.bearish_fvg:
        score -= 0.15
        reasons.append("Bearish fair value gap")

    if smc.liquidity_sweep == "BULLISH":
        score += 0.2
        reasons.append("Bullish liquidity sweep")
    elif smc.liquidity_sweep == "BEARISH":
        score -= 0.2
        reasons.append("Bearish liquidity sweep")

    if smc.demand_zone or smc.near_support:
        score += 0.15
        reasons.append("At demand/support")
    if smc.supply_zone or smc.near_resistance:
        score -= 0.15
        reasons.append("At supply/resistance")

    return score, reasons


def score_timeframe(
    ind: IndicatorSnapshot, smc: SmcSnapshot
) -> tuple[float, list[str]]:
    """Return a clamped directional score in [-1, 1] and the reasons list."""
    ind_score, ind_reasons = _indicator_score(ind)
    smc_score, smc_reasons = _smc_score(smc)
    raw = ind_score + smc_score
    clamped = max(-1.0, min(1.0, raw))
    return clamped, smc_reasons + ind_reasons
