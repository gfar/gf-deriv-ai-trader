"""User and per-user trading settings models."""

from __future__ import annotations

from sqlalchemy import Boolean, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ExecutionMode, RiskMode


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Two-factor authentication (TOTP)
    totp_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    accounts: Mapped[list[DerivAccount]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    settings: Mapped[TradingSettings | None] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False
    )


class DerivAccount(Base, TimestampMixin):
    """A linked Deriv account. The API token is stored encrypted at rest."""

    __tablename__ = "deriv_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)

    loginid: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    currency: Mapped[str | None] = mapped_column(String(16), nullable=True)
    is_virtual: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    encrypted_api_token: Mapped[str] = mapped_column(String(1024), nullable=False)
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped[User] = relationship(back_populates="accounts")


class TradingSettings(Base, TimestampMixin):
    __tablename__ = "trading_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), unique=True, index=True, nullable=False
    )

    execution_mode: Mapped[ExecutionMode] = mapped_column(
        Enum(ExecutionMode), default=ExecutionMode.SIGNAL_ONLY, nullable=False
    )
    risk_mode: Mapped[RiskMode] = mapped_column(
        Enum(RiskMode), default=RiskMode.CONSERVATIVE, nullable=False
    )
    risk_percent_override: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Risk management thresholds
    max_daily_loss_percent: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    max_consecutive_losses: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    min_confidence: Mapped[float] = mapped_column(Float, default=70.0, nullable=False)

    # Smart exit toggles
    trailing_stop_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    break_even_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    partial_close_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Notification toggles
    notify_telegram: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notify_email: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[User] = relationship(back_populates="settings")
