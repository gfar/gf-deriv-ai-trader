"""Account summary aggregation from the Deriv API and stored analytics."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.deriv.client import DerivAPIError, DerivClient
from app.services.analytics import period_pnl

logger = get_logger(__name__)


async def account_summary(
    db: Session,
    user_id: int,
    api_token: str | None,
    starting_balance: float = 0.0,
) -> dict:
    """Combine live Deriv balance/portfolio with locally tracked P/L periods."""
    balance: float | None = None
    currency: str | None = None
    open_positions: list[dict] = []
    margin_used = 0.0
    connected = False

    if api_token:
        try:
            async with DerivClient(api_token=api_token) as client:
                bal = await client.balance()
                balance = float(bal.get("balance", 0.0))
                currency = bal.get("currency")
                contracts = await client.portfolio()
                open_positions = contracts
                margin_used = sum(
                    float(c.get("buy_price", 0.0)) for c in contracts
                )
                connected = True
        except (DerivAPIError, OSError) as exc:
            logger.warning("Account summary live fetch failed: %s", exc)

    equity = (balance or 0.0) + sum(
        float(c.get("profit", 0.0)) for c in open_positions
    )
    pnl = period_pnl(db, user_id)

    return {
        "connected": connected,
        "balance": balance,
        "currency": currency,
        "equity": round(equity, 2) if balance is not None else None,
        "margin_used": round(margin_used, 2),
        "open_positions": len(open_positions),
        "positions": open_positions,
        **pnl,
    }
