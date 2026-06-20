"""Auto lot-size calculator and SL/TP recommendation."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import RISK_MODE_PERCENT, RiskMode


@dataclass(slots=True)
class LotSizeResult:
    risk_percent: float
    max_risk_amount: float
    stop_loss_distance: float
    suggested_lot_size: float
    recommended_sl: float | None
    recommended_tp: float | None

    def as_dict(self) -> dict:
        return {
            "risk_percent": round(self.risk_percent, 2),
            "max_risk_amount": round(self.max_risk_amount, 2),
            "stop_loss_distance": round(self.stop_loss_distance, 5),
            "suggested_lot_size": round(self.suggested_lot_size, 4),
            "recommended_sl": self.recommended_sl,
            "recommended_tp": self.recommended_tp,
        }


def calculate_lot_size(
    *,
    account_balance: float,
    entry_price: float,
    stop_loss: float,
    take_profit: float | None = None,
    risk_mode: RiskMode = RiskMode.CONSERVATIVE,
    risk_percent_override: float | None = None,
    value_per_point: float = 1.0,
    min_lot: float = 0.01,
    max_lot: float = 100.0,
) -> LotSizeResult:
    """Position size so that a stop-out loses exactly `risk_percent` of balance.

    `value_per_point` is the money risked per 1.0 lot per 1.0 price unit move.
    For synthetic indices this depends on contract specs; the default of 1.0 is a
    safe placeholder that callers should override with live contract values.
    """
    risk_percent = (
        risk_percent_override
        if risk_percent_override is not None
        else RISK_MODE_PERCENT[risk_mode]
    )
    max_risk_amount = account_balance * (risk_percent / 100.0)
    sl_distance = abs(entry_price - stop_loss)

    if sl_distance <= 0 or value_per_point <= 0:
        suggested = min_lot
    else:
        suggested = max_risk_amount / (sl_distance * value_per_point)
        suggested = max(min_lot, min(max_lot, suggested))

    return LotSizeResult(
        risk_percent=risk_percent,
        max_risk_amount=max_risk_amount,
        stop_loss_distance=sl_distance,
        suggested_lot_size=suggested,
        recommended_sl=stop_loss,
        recommended_tp=take_profit,
    )
