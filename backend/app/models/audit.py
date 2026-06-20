"""Audit log and AI-learning outcome models."""

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=True
    )
    action: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    resource: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # JSON-encoded metadata about the event.
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)


class SetupOutcome(Base, TimestampMixin):
    """Records the realized outcome of a trade setup for the AI learning module."""

    __tablename__ = "setup_outcomes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=True
    )
    signal_id: Mapped[int | None] = mapped_column(
        ForeignKey("signals.id"), index=True, nullable=True
    )
    symbol: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    # Fingerprint of which confluences were present (e.g. "BOS|OB|RSI").
    setup_key: Mapped[str] = mapped_column(String(256), index=True, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    # +1 for a win, -1 for a loss, 0 for breakeven.
    result: Mapped[int] = mapped_column(Integer, nullable=False)
    profit_loss: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
