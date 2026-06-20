"""User trading-settings routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import TradingSettings, User
from app.schemas import SettingsOut, SettingsUpdate
from app.services.audit import log_action

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _get_or_create(db: Session, user_id: int) -> TradingSettings:
    settings_obj = db.query(TradingSettings).filter_by(user_id=user_id).first()
    if settings_obj is None:
        settings_obj = TradingSettings(user_id=user_id)
        db.add(settings_obj)
        db.commit()
        db.refresh(settings_obj)
    return settings_obj


@router.get("", response_model=SettingsOut)
def get_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradingSettings:
    return _get_or_create(db, current_user.id)


@router.put("", response_model=SettingsOut)
def update_settings(
    payload: SettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradingSettings:
    obj = _get_or_create(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    log_action(db, user_id=current_user.id, action="settings.update")
    return obj
