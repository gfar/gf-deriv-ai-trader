"""Trade execution, journal and contract-close routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_active_account, get_active_token, get_current_user
from app.db.session import get_db
from app.deriv.markets import resolve_symbol
from app.models.enums import TradeStatus
from app.models.trade import Trade
from app.models.user import TradingSettings, User
from app.schemas import ExecuteRequest
from app.services.account import account_summary
from app.services.analytics import period_pnl
from app.services.audit import log_action
from app.services.executor import plan_and_execute
from app.services.learning import record_outcome
from app.services.signals import generate_signal

router = APIRouter(prefix="/api/trades", tags=["trades"])


def _recent_consecutive_losses(db: Session, user_id: int) -> int:
    stmt = (
        select(Trade)
        .where(Trade.user_id == user_id, Trade.status == TradeStatus.CLOSED)
        .order_by(Trade.created_at.desc())
        .limit(20)
    )
    streak = 0
    for trade in db.scalars(stmt).all():
        if trade.profit_loss < 0:
            streak += 1
        else:
            break
    return streak


@router.post("/execute")
async def execute(
    payload: ExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    token = get_active_token(db, current_user.id)
    account = get_active_account(db, current_user.id)
    user_settings = db.query(TradingSettings).filter_by(user_id=current_user.id).first()
    if user_settings is None:
        user_settings = TradingSettings(user_id=current_user.id)
        db.add(user_settings)
        db.commit()
        db.refresh(user_settings)

    symbol = resolve_symbol(payload.symbol)
    signal = await generate_signal(
        symbol,
        api_token=token,
        min_confidence=user_settings.min_confidence,
        db=db,
        user_id=current_user.id,
    )

    summary = await account_summary(db, current_user.id, token)
    balance = summary.get("balance") or 1000.0
    pnl = period_pnl(db, current_user.id)

    plan = await plan_and_execute(
        db,
        signal=signal,
        user_id=current_user.id,
        user_settings=user_settings,
        account_balance=balance,
        api_token=token,
        consecutive_losses=_recent_consecutive_losses(db, current_user.id),
        realized_daily_pnl=pnl["daily_pnl"],
        open_positions=summary.get("open_positions", 0),
        account_db_id=account.id if account else None,
        confirm=payload.confirm,
    )
    log_action(
        db,
        user_id=current_user.id,
        action="trade.execute",
        resource=symbol,
        detail={"action": plan.action},
    )
    return plan.as_dict()


@router.get("/journal")
def journal(
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(Trade)
        .where(Trade.user_id == current_user.id)
        .order_by(Trade.created_at.desc())
        .limit(limit)
    )
    return [
        {
            "id": t.id,
            "symbol": t.symbol,
            "direction": t.direction.value,
            "status": t.status.value,
            "lot_size": t.lot_size,
            "stake": t.stake,
            "entry_price": t.entry_price,
            "exit_price": t.exit_price,
            "stop_loss": t.stop_loss,
            "take_profit": t.take_profit,
            "profit_loss": t.profit_loss,
            "is_paper": t.is_paper,
            "contract_id": t.contract_id,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in db.scalars(stmt).all()
    ]


@router.post("/{trade_id}/close")
async def close_trade(
    trade_id: int,
    exit_price: float = Query(..., description="Realized exit price"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    trade = db.get(Trade, trade_id)
    if trade is None or trade.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Trade not found")
    if trade.status == TradeStatus.CLOSED:
        raise HTTPException(status_code=400, detail="Trade already closed")

    token = get_active_token(db, current_user.id)
    if not trade.is_paper and trade.contract_id and token:
        from app.deriv.client import DerivAPIError, DerivClient

        try:
            async with DerivClient(api_token=token) as client:
                sold = await client.sell(trade.contract_id)
                trade.profit_loss = float(sold.get("sold_for", 0.0)) - trade.stake
        except (DerivAPIError, OSError) as exc:
            raise HTTPException(status_code=400, detail=f"Close failed: {exc}") from exc
    else:
        direction = 1 if trade.direction.value == "BUY" else -1
        move = (exit_price - (trade.entry_price or exit_price)) * direction
        trade.profit_loss = round(move * trade.lot_size, 2)

    trade.exit_price = exit_price
    trade.status = TradeStatus.CLOSED
    db.commit()
    db.refresh(trade)

    # Feed the AI learning module with the realized outcome.
    if trade.signal_id:
        sig = trade.signal
        if sig:
            from app.engine.analyzer import SignalResult  # noqa: F401

            record_outcome(
                db,
                setup_key="|".join(sorted({trade.symbol})),
                symbol=trade.symbol,
                confidence=sig.confidence,
                profit_loss=trade.profit_loss,
                user_id=current_user.id,
                signal_id=sig.id,
            )
    log_action(db, user_id=current_user.id, action="trade.close", resource=trade.symbol)
    return {"id": trade.id, "profit_loss": trade.profit_loss, "status": trade.status.value}
