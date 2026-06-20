"""Pydantic request/response schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import ExecutionMode, RiskMode


# --- Auth & user ---------------------------------------------------------
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    totp_code: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str | None = None
    is_active: bool
    totp_enabled: bool


# --- Deriv account -------------------------------------------------------
class AccountLink(BaseModel):
    api_token: str = Field(min_length=4)
    label: str | None = None
    is_virtual: bool = True


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    loginid: str | None = None
    currency: str | None = None
    is_virtual: bool
    label: str | None = None
    is_active: bool


# --- Settings ------------------------------------------------------------
class SettingsUpdate(BaseModel):
    execution_mode: ExecutionMode | None = None
    risk_mode: RiskMode | None = None
    risk_percent_override: float | None = Field(default=None, ge=0, le=20)
    max_daily_loss_percent: float | None = Field(default=None, ge=0, le=100)
    max_consecutive_losses: int | None = Field(default=None, ge=0, le=50)
    min_confidence: float | None = Field(default=None, ge=0, le=100)
    trailing_stop_enabled: bool | None = None
    break_even_enabled: bool | None = None
    partial_close_enabled: bool | None = None
    notify_telegram: bool | None = None
    notify_email: bool | None = None


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    execution_mode: ExecutionMode
    risk_mode: RiskMode
    risk_percent_override: float | None
    max_daily_loss_percent: float
    max_consecutive_losses: int
    min_confidence: float
    trailing_stop_enabled: bool
    break_even_enabled: bool
    partial_close_enabled: bool
    notify_telegram: bool
    notify_email: bool


# --- Engine requests -----------------------------------------------------
class LotSizeRequest(BaseModel):
    account_balance: float = Field(gt=0)
    entry_price: float = Field(gt=0)
    stop_loss: float = Field(gt=0)
    take_profit: float | None = None
    risk_mode: RiskMode = RiskMode.CONSERVATIVE
    risk_percent_override: float | None = Field(default=None, ge=0, le=20)
    value_per_point: float = Field(default=1.0, gt=0)


class ExecuteRequest(BaseModel):
    symbol: str
    confirm: bool = False
