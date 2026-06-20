"""Trade execution orchestration across the three execution modes.

Mode 1 (SIGNAL_ONLY): never executes, only reports.
Mode 2 (SEMI_AUTO): prepares an order and waits for explicit confirmation.
Mode 3 (FULLY_AUTO): executes automatically if risk checks pass and the global
                     kill-switch (AUTO_TRADING_ENABLED) is on.

All live execution is additionally gated by ``settings.auto_trading_enabled`` in
``DerivClient.buy`` so there is no path to a real order while the switch is off.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.deriv.client import DerivAPIError, DerivClient
from app.deriv.markets import MARKET_BY_SYMBOL
from app.engine.analyzer import SignalResult
from app.engine.lot_size import calculate_lot_size
from app.engine.risk import RiskDecision, RiskLimits, RiskState, evaluate_risk
from app.models.enums import ExecutionMode, RiskMode, TradeDirection, TradeStatus
from app.models.trade import Trade
from app.models.user import TradingSettings

logger = get_logger(__name__)


@dataclass(slots=True)
class ExecutionPlan:
    signal: SignalResult
    risk: RiskDecision
    lot_size: float
    stake: float
    mode: ExecutionMode
    action: str  # "report" | "await_confirmation" | "executed" | "blocked" | "paper"
    trade_id: int | None = None
    detail: str = ""

    def as_dict(self) -> dict:
        return {
            "signal": self.signal.as_dict(),
            "risk": self.risk.as_dict(),
            "lot_size": round(self.lot_size, 4),
            "stake": round(self.stake, 2),
            "mode": self.mode.value,
            "action": self.action,
            "trade_id": self.trade_id,
            "detail": self.detail,
        }


def _direction_to_contract_type(direction: TradeDirection) -> str:
    # Rise/Fall contracts on synthetic indices.
    return "CALL" if direction is TradeDirection.BUY else "PUT"


async def plan_and_execute(
    db: Session,
    *,
    signal: SignalResult,
    user_id: int,
    user_settings: TradingSettings,
    account_balance: float,
    api_token: str | None,
    consecutive_losses: int = 0,
    realized_daily_pnl: float = 0.0,
    open_positions: int = 0,
    account_db_id: int | None = None,
    confirm: bool = False,
) -> ExecutionPlan:
    """Build an execution plan for a signal and act on it per the user's mode."""
    limits = RiskLimits(
        max_daily_loss_percent=user_settings.max_daily_loss_percent,
        max_consecutive_losses=user_settings.max_consecutive_losses,
        min_confidence=user_settings.min_confidence,
    )
    risk = evaluate_risk(
        RiskState(
            starting_balance=account_balance,
            current_equity=account_balance,
            realized_daily_pnl=realized_daily_pnl,
            consecutive_losses=consecutive_losses,
            open_positions=open_positions,
        ),
        limits,
        signal_confidence=signal.confidence,
    )

    lot = calculate_lot_size(
        account_balance=account_balance or 1000.0,
        entry_price=signal.entry_price or 0.0,
        stop_loss=signal.stop_loss or 0.0,
        take_profit=signal.take_profit,
        risk_mode=RiskMode(user_settings.risk_mode),
        risk_percent_override=user_settings.risk_percent_override,
    )
    stake = round(lot.max_risk_amount, 2)
    mode = ExecutionMode(user_settings.execution_mode)

    plan = ExecutionPlan(
        signal=signal,
        risk=risk,
        lot_size=lot.suggested_lot_size,
        stake=stake,
        mode=mode,
        action="report",
    )

    if mode is ExecutionMode.SIGNAL_ONLY:
        plan.action = "report"
        plan.detail = "Signal-only mode: no order placed."
        return plan

    if not risk.allowed:
        plan.action = "blocked"
        plan.detail = "; ".join(risk.reasons)
        return plan

    if mode is ExecutionMode.SEMI_AUTO and not confirm:
        plan.action = "await_confirmation"
        plan.detail = "Awaiting user confirmation before execution."
        return plan

    # FULLY_AUTO, or SEMI_AUTO with confirm=True.
    if not settings.auto_trading_enabled:
        # Record as a paper trade so analytics still work.
        trade = _record_trade(db, signal, user_id, account_db_id, lot.suggested_lot_size,
                              stake, is_paper=True)
        plan.action = "paper"
        plan.trade_id = trade.id
        plan.detail = "Kill-switch off: recorded as paper trade (no live order)."
        return plan

    try:
        trade = await _execute_live(
            db, signal, user_id, account_db_id, lot.suggested_lot_size, stake, api_token
        )
        plan.action = "executed"
        plan.trade_id = trade.id
        plan.detail = f"Live order placed (contract {trade.contract_id})."
    except DerivAPIError as exc:
        plan.action = "blocked"
        plan.detail = f"Execution failed: {exc}"
    return plan


def _record_trade(
    db: Session,
    signal: SignalResult,
    user_id: int,
    account_db_id: int | None,
    lot_size: float,
    stake: float,
    *,
    is_paper: bool,
    contract_id: str | None = None,
) -> Trade:
    trade = Trade(
        user_id=user_id,
        account_id=account_db_id,
        symbol=signal.symbol,
        direction=signal.direction,
        status=TradeStatus.OPEN,
        lot_size=lot_size,
        stake=stake,
        entry_price=signal.entry_price,
        stop_loss=signal.stop_loss,
        take_profit=signal.take_profit,
        is_paper=is_paper,
        contract_id=contract_id,
    )
    db.add(trade)
    db.commit()
    db.refresh(trade)
    return trade


async def _execute_live(
    db: Session,
    signal: SignalResult,
    user_id: int,
    account_db_id: int | None,
    lot_size: float,
    stake: float,
    api_token: str | None,
) -> Trade:
    if not api_token:
        raise DerivAPIError("NoToken", "No Deriv API token linked for live execution.")

    market = MARKET_BY_SYMBOL.get(signal.symbol)
    symbol = market.symbol if market else signal.symbol
    contract_type = _direction_to_contract_type(signal.direction)

    async with DerivClient(api_token=api_token) as client:
        proposal = await client.proposal(
            symbol=symbol,
            contract_type=contract_type,
            amount=stake,
            duration=5,
            duration_unit="m",
        )
        bought = await client.buy(proposal["id"], proposal["ask_price"])
    return _record_trade(
        db,
        signal,
        user_id,
        account_db_id,
        lot_size,
        stake,
        is_paper=False,
        contract_id=str(bought.get("contract_id")),
    )
