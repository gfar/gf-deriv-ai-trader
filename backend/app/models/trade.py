"""Trade / contract model representing an executed or simulated position."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import TradeDirection, TradeStatus

if TYPE_CHECKING:
    from app.models.signal import Signal


class Trade(Base, TimestampMixin):
    __tablename__ = "trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    account_id: Mapped[int | None] = mapped_column(
        ForeignKey("deriv_accounts.id"), index=True, nullable=True
    )
    signal_id: Mapped[int | None] = mapped_column(
        ForeignKey("signals.id"), index=True, nullable=True
    )

    symbol: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    direction: Mapped[TradeDirection] = mapped_column(Enum(TradeDirection), nullable=False)
    status: Mapped[TradeStatus] = mapped_column(
        Enum(TradeStatus), default=TradeStatus.PENDING, nullable=False
    )

    # Deriv contract identifiers
    contract_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    buy_transaction_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    lot_size: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    stake: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    entry_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    exit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    stop_loss: Mapped[float | None] = mapped_column(Float, nullable=True)
    take_profit: Mapped[float | None] = mapped_column(Float, nullable=True)

    profit_loss: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_paper: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(512), nullable=True)

    signal: Mapped[Signal | None] = relationship(back_populates="trades")
