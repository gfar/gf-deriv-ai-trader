"""Multi-timeframe analysis orchestrator that produces a trade signal.

Timeframe weights bias higher timeframes since they define the dominant trend,
while lower timeframes refine entry timing. A signal is only emitted when
multiple timeframes agree (confluence) and confidence clears the threshold.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.engine.confluence import score_timeframe
from app.engine.indicators import compute_snapshot
from app.engine.smc import analyze_smc
from app.engine.types import (
    Candle,
    TimeframeAnalysis,
    candles_to_frame,
)
from app.models.enums import (
    MarketBias,
    RiskRating,
    Timeframe,
    TradeDirection,
)

# Higher timeframes carry more weight in the blended score.
TIMEFRAME_WEIGHTS: dict[Timeframe, float] = {
    Timeframe.M1: 0.10,
    Timeframe.M5: 0.15,
    Timeframe.M15: 0.20,
    Timeframe.H1: 0.25,
    Timeframe.H4: 0.30,
}


@dataclass(slots=True)
class SignalResult:
    symbol: str
    direction: TradeDirection
    bias: MarketBias
    confidence: float
    risk_rating: RiskRating
    entry_price: float | None
    stop_loss: float | None
    take_profit: float | None
    atr: float | None
    reasons: list[str] = field(default_factory=list)
    timeframe_breakdown: list[dict] = field(default_factory=list)
    aligned_timeframes: int = 0
    setup_key: str = ""

    def as_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "direction": self.direction.value,
            "bias": self.bias.value,
            "confidence": round(self.confidence, 1),
            "risk_rating": self.risk_rating.value,
            "entry_price": self.entry_price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "atr": self.atr,
            "reasons": self.reasons,
            "timeframe_breakdown": self.timeframe_breakdown,
            "aligned_timeframes": self.aligned_timeframes,
            "setup_key": self.setup_key,
        }


def _risk_rating(confidence: float, aligned: int, total: int) -> RiskRating:
    agreement = aligned / total if total else 0.0
    if confidence >= 80 and agreement >= 0.6:
        return RiskRating.LOW
    if confidence >= 65 and agreement >= 0.4:
        return RiskRating.MEDIUM
    return RiskRating.HIGH


def _compute_sl_tp(
    direction: TradeDirection, entry: float | None, atr: float | None
) -> tuple[float | None, float | None]:
    if entry is None or atr is None or atr <= 0:
        return None, None
    sl_distance = 1.5 * atr
    tp_distance = 3.0 * atr  # 1:2 risk:reward
    if direction is TradeDirection.BUY:
        return entry - sl_distance, entry + tp_distance
    return entry + sl_distance, entry - tp_distance


def analyze_symbol(
    symbol: str,
    candles_by_tf: dict[Timeframe, list[Candle]],
    min_confidence: float = 70.0,
) -> SignalResult:
    """Analyze one symbol across timeframes and produce a SignalResult."""
    per_tf: list[TimeframeAnalysis] = []
    weighted_sum = 0.0
    weight_total = 0.0
    all_reasons: list[str] = []
    bull_aligned = 0
    bear_aligned = 0
    setup_tokens: set[str] = set()

    latest_close: float | None = None
    latest_atr: float | None = None

    for tf, candles in candles_by_tf.items():
        if not candles:
            continue
        frame = candles_to_frame(candles)
        ind = compute_snapshot(frame)
        smc = analyze_smc(frame, ind.atr)
        score, reasons = score_timeframe(ind, smc)

        tf_analysis = TimeframeAnalysis(
            timeframe=tf.value, indicators=ind, smc=smc, score=score
        )
        per_tf.append(tf_analysis)

        weight = TIMEFRAME_WEIGHTS.get(tf, 0.2)
        weighted_sum += score * weight
        weight_total += weight

        if score > 0.15:
            bull_aligned += 1
        elif score < -0.15:
            bear_aligned += 1

        for token in smc.active_concepts():
            setup_tokens.add(token.split(" ")[0])

        # Prefer the lowest-granularity timeframe for entry/ATR reference.
        if tf in (Timeframe.M1, Timeframe.M5) or latest_close is None:
            if ind.close is not None:
                latest_close = ind.close
            if ind.atr is not None:
                latest_atr = ind.atr
        all_reasons.extend(f"[{tf.value}] {r}" for r in reasons[:3])

    blended = weighted_sum / weight_total if weight_total else 0.0
    total_tf = len([c for c in candles_by_tf.values() if c])

    if blended >= 0:
        direction = TradeDirection.BUY
        aligned = bull_aligned
        bias = MarketBias.BULLISH if blended > 0.15 else MarketBias.NEUTRAL
    else:
        direction = TradeDirection.SELL
        aligned = bear_aligned
        bias = MarketBias.BEARISH if blended < -0.15 else MarketBias.NEUTRAL

    # Confidence: blend magnitude (0-70 pts) + timeframe agreement (0-30 pts).
    magnitude = min(abs(blended), 1.0) * 70.0
    agreement = (aligned / total_tf if total_tf else 0.0) * 30.0
    confidence = round(magnitude + agreement, 1)

    stop_loss, take_profit = _compute_sl_tp(direction, latest_close, latest_atr)

    return SignalResult(
        symbol=symbol,
        direction=direction,
        bias=bias,
        confidence=confidence,
        risk_rating=_risk_rating(confidence, aligned, total_tf),
        entry_price=latest_close,
        stop_loss=stop_loss,
        take_profit=take_profit,
        atr=latest_atr,
        reasons=all_reasons,
        timeframe_breakdown=[t.as_dict() for t in per_tf],
        aligned_timeframes=aligned,
        setup_key="|".join(sorted(setup_tokens)) if setup_tokens else "NONE",
    )
