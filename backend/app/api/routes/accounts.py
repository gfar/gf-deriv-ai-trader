"""Deriv account linking and account summary routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_active_token, get_current_user
from app.core.config import settings
from app.core.security import encrypt_secret
from app.db.session import get_db
from app.deriv.client import DerivAPIError, DerivClient
from app.models.user import DerivAccount, User
from app.schemas import AccountLink, AccountOut
from app.services.account import account_summary
from app.services.audit import log_action

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


@router.post("", response_model=AccountOut)
async def link_account(
    payload: AccountLink,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DerivAccount:
    loginid = currency = None
    is_virtual = payload.is_virtual
    try:
        async with DerivClient(api_token=payload.api_token) as client:
            info = await client.authorize(payload.api_token)
            loginid = info.get("loginid")
            currency = info.get("currency")
            is_virtual = bool(info.get("is_virtual", payload.is_virtual))
    except (DerivAPIError, OSError) as exc:
        raise HTTPException(
            status_code=400, detail=f"Token validation failed: {exc}"
        ) from exc

    if settings.deriv_demo_only and not is_virtual:
        raise HTTPException(
            status_code=400,
            detail="DERIV_DEMO_ONLY is enabled; only virtual accounts may be linked.",
        )

    account = DerivAccount(
        user_id=current_user.id,
        loginid=loginid,
        currency=currency,
        is_virtual=is_virtual,
        encrypted_api_token=encrypt_secret(payload.api_token),
        label=payload.label,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    log_action(db, user_id=current_user.id, action="account.link", resource=loginid)
    return account


@router.get("", response_model=list[AccountOut])
def list_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DerivAccount]:
    stmt = select(DerivAccount).where(DerivAccount.user_id == current_user.id)
    return list(db.scalars(stmt).all())


@router.delete("/{account_id}")
def unlink_account(
    account_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    account = db.get(DerivAccount, account_id)
    if account is None or account.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    db.delete(account)
    db.commit()
    log_action(db, user_id=current_user.id, action="account.unlink")
    return {"deleted": account_id}


@router.get("/summary")
async def summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    token = get_active_token(db, current_user.id)
    return await account_summary(db, current_user.id, token)
