"""Two-factor authentication setup routes (TOTP)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.audit import log_action
from app.services.twofa import generate_secret, provisioning_uri, verify_totp

router = APIRouter(prefix="/api/2fa", tags=["2fa"])


class TotpVerify(BaseModel):
    code: str


@router.post("/setup")
def setup(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    secret = generate_secret()
    current_user.totp_secret = secret
    current_user.totp_enabled = False
    db.commit()
    return {
        "secret": secret,
        "otpauth_uri": provisioning_uri(secret, current_user.email),
    }


@router.post("/enable")
def enable(
    payload: TotpVerify,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if not verify_totp(current_user.totp_secret, payload.code):
        raise HTTPException(status_code=400, detail="Invalid 2FA code")
    current_user.totp_enabled = True
    db.commit()
    log_action(db, user_id=current_user.id, action="2fa.enable")
    return {"enabled": True}


@router.post("/disable")
def disable(
    payload: TotpVerify,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if not verify_totp(current_user.totp_secret, payload.code):
        raise HTTPException(status_code=400, detail="Invalid 2FA code")
    current_user.totp_enabled = False
    current_user.totp_secret = None
    db.commit()
    log_action(db, user_id=current_user.id, action="2fa.disable")
    return {"enabled": False}
