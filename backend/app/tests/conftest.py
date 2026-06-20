"""Pytest fixtures: in-memory SQLite app and authenticated client."""

from __future__ import annotations

import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("ENCRYPTION_KEY", "")
os.environ.setdefault("SECRET_KEY", "test-secret-key-please-change")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.db.session as db_session  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db_session.SessionLocal = TestingSession  # used by ws + services

    from app.main import app

    def _override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_client(client):
    client.post(
        "/api/auth/register",
        json={"email": "trader@example.com", "password": "supersecret1"},
    )
    resp = client.post(
        "/api/auth/login",
        json={"email": "trader@example.com", "password": "supersecret1"},
    )
    token = resp.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client
