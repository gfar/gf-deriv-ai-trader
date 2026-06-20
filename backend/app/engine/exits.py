"""Smart exit management: trailing stop, break-even, partial close, dynamic TP."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import TradeDirection


@dataclass(slots=True)
class ExitConfig:
    trailing_stop_enabled: bool = True
    break_even_enabled: bool = True
    partial_close_enabled: bool = False
    trail_atr_multiple: float = 1.0
    break_even_trigger_r: float = 1.0  # move SL to entry after +1R
    partial_close_trigger_r: float = 1.5
    partial_close_fraction: float = 0.5


@dataclass(slots=True)
class ExitAction:
    new_stop_loss: float | None = None
    move_to_break_even: bool = False
    partial_close_fraction: float | None = None
    reasons: list[str] | None = None

    def as_dict(self) -> dict:
        return {
            "new_stop_loss": self.new_stop_loss,
            "move_to_break_even": self.move_to_break_even,
            "partial_close_fraction": self.partial_close_fraction,
            "reasons": self.reasons or [],
        }


def manage_exit(
    *,
    direction: TradeDirection,
    entry_price: float,
    current_price: float,
    current_stop_loss: float,
    atr: float,
    config: ExitConfig,
) -> ExitAction:
    """Compute exit adjustments for an open position given the latest price."""
    reasons: list[str] = []
    action = ExitAction(reasons=reasons)

    risk = abs(entry_price - current_stop_loss)
    if risk <= 0:
        return action

    if direction is TradeDirection.BUY:
        profit = current_price - entry_price
    else:
        profit = entry_price - current_price
    r_multiple = profit / risk if risk else 0.0

    # Break-even protection
    if config.break_even_enabled and r_multiple >= config.break_even_trigger_r:
        action.move_to_break_even = True
        action.new_stop_loss = entry_price
        reasons.append(f"Moved SL to break-even at +{r_multiple:.1f}R")

    # Trailing stop
    if config.trailing_stop_enabled and r_multiple > config.break_even_trigger_r:
        trail = config.trail_atr_multiple * atr
        if direction is TradeDirection.BUY:
            candidate = current_price - trail
            if action.new_stop_loss is None or candidate > action.new_stop_loss:
                action.new_stop_loss = candidate
                reasons.append("Trailing stop tightened")
        else:
            candidate = current_price + trail
            if action.new_stop_loss is None or candidate < action.new_stop_loss:
                action.new_stop_loss = candidate
                reasons.append("Trailing stop tightened")

    # Partial close
    if config.partial_close_enabled and r_multiple >= config.partial_close_trigger_r:
        action.partial_close_fraction = config.partial_close_fraction
        reasons.append(
            f"Partial close {config.partial_close_fraction:.0%} at +{r_multiple:.1f}R"
        )

    return action
