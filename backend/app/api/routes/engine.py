"""Engine utility routes: lot-size calculator."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.engine.lot_size import calculate_lot_size
from app.models.user import User
from app.schemas import LotSizeRequest

router = APIRouter(prefix="/api/engine", tags=["engine"])


@router.post("/lot-size")
def lot_size(
    payload: LotSizeRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    result = calculate_lot_size(
        account_balance=payload.account_balance,
        entry_price=payload.entry_price,
        stop_loss=payload.stop_loss,
        take_profit=payload.take_profit,
        risk_mode=payload.risk_mode,
        risk_percent_override=payload.risk_percent_override,
        value_per_point=payload.value_per_point,
    )
    return result.as_dict()
