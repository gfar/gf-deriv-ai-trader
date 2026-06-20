"""Risk-management guardrails evaluated before any trade is executed."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class RiskState:
    """Snapshot of the user's recent trading performance for the day."""

    starting_balance: float
    current_equity: float
    realized_daily_pnl: float
    consecutive_losses: int
    open_positions: int


@dataclass(slots=True)
class RiskLimits:
    max_daily_loss_percent: float = 5.0
    max_consecutive_losses: int = 3
    max_open_positions: int = 5
    min_confidence: float = 70.0


@dataclass(slots=True)
class RiskDecision:
    allowed: bool
    reasons: list[str]

    def as_dict(self) -> dict:
        return {"allowed": self.allowed, "reasons": self.reasons}


def evaluate_risk(
    state: RiskState,
    limits: RiskLimits,
    *,
    signal_confidence: float,
) -> RiskDecision:
    """Return whether a new trade may proceed, with blocking reasons if not."""
    reasons: list[str] = []

    if state.starting_balance > 0:
        drawdown_pct = (-state.realized_daily_pnl / state.starting_balance) * 100.0
        if state.realized_daily_pnl < 0 and drawdown_pct >= limits.max_daily_loss_percent:
            reasons.append(
                f"Daily drawdown {drawdown_pct:.1f}% >= limit "
                f"{limits.max_daily_loss_percent:.1f}%"
            )

    if state.consecutive_losses >= limits.max_consecutive_losses:
        reasons.append(
            f"{state.consecutive_losses} consecutive losses "
            f">= limit {limits.max_consecutive_losses}"
        )

    if state.open_positions >= limits.max_open_positions:
        reasons.append(
            f"{state.open_positions} open positions >= limit {limits.max_open_positions}"
        )

    if signal_confidence < limits.min_confidence:
        reasons.append(
            f"Confidence {signal_confidence:.0f}% < minimum {limits.min_confidence:.0f}%"
        )

    return RiskDecision(allowed=len(reasons) == 0, reasons=reasons)
