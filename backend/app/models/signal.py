"""Trade signal model produced by the AI analysis engine."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import (
    MarketBias,
    RiskRating,
    SignalStatus,
    TradeDirection,
)

if TYPE_CHECKING:
    from app.models.trade import Trade


class Signal(Base, TimestampMixin):
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=True
    )

    symbol: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    direction: Mapped[TradeDirection] = mapped_column(Enum(TradeDirection), nullable=False)
    bias: Mapped[MarketBias] = mapped_column(Enum(MarketBias), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    risk_rating: Mapped[RiskRating] = mapped_column(Enum(RiskRating), nullable=False)

    entry_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    stop_loss: Mapped[float | None] = mapped_column(Float, nullable=True)
    take_profit: Mapped[float | None] = mapped_column(Float, nullable=True)
    suggested_lot_size: Mapped[float | None] = mapped_column(Float, nullable=True)

    # JSON-encoded list of human-readable reasons / confluences.
    reasons: Mapped[str | None] = mapped_column(Text, nullable=True)
    # JSON-encoded per-timeframe breakdown.
    timeframe_breakdown: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[SignalStatus] = mapped_column(
        Enum(SignalStatus), default=SignalStatus.GENERATED, nullable=False
    )

    trades: Mapped[list[Trade]] = relationship(back_populates="signal")
