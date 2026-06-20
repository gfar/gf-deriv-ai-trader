"""Shared FastAPI dependencies: authentication and current-user resolution."""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, decrypt_secret
from app.db.session import get_db
from app.models.user import DerivAccount, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exc
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise credentials_exc
    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise credentials_exc
    return user


def get_active_account(db: Session, user_id: int) -> DerivAccount | None:
    stmt = (
        select(DerivAccount)
        .where(DerivAccount.user_id == user_id, DerivAccount.is_active.is_(True))
        .order_by(DerivAccount.created_at.desc())
    )
    return db.scalars(stmt).first()


def get_active_token(db: Session, user_id: int) -> str | None:
    account = get_active_account(db, user_id)
    if account is None:
        return None
    try:
        return decrypt_secret(account.encrypted_api_token)
    except ValueError:
        return None
