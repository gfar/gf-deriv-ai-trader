"""API smoke tests using an in-memory database and synthetic market data."""

from __future__ import annotations


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_login_me(client):
    r = client.post(
        "/api/auth/register",
        json={"email": "a@b.com", "password": "password123"},
    )
    assert r.status_code == 201
    r = client.post(
        "/api/auth/login", json={"email": "a@b.com", "password": "password123"}
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.json()["email"] == "a@b.com"


def test_markets_list(auth_client):
    r = auth_client.get("/api/markets")
    assert r.status_code == 200
    assert len(r.json()) == 11


def test_signal_scan_single(auth_client):
    r = auth_client.post("/api/signals/scan?symbol=R_100&min_confidence=0")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert 0 <= data[0]["confidence"] <= 100


def test_lot_size_endpoint(auth_client):
    r = auth_client.post(
        "/api/engine/lot-size",
        json={"account_balance": 1000, "entry_price": 100, "stop_loss": 98},
    )
    assert r.status_code == 200
    assert r.json()["suggested_lot_size"] == 5.0


def test_settings_update(auth_client):
    r = auth_client.put("/api/settings", json={"risk_mode": "MODERATE"})
    assert r.status_code == 200
    assert r.json()["risk_mode"] == "MODERATE"


def test_execute_signal_only_default(auth_client):
    # Default execution mode is SIGNAL_ONLY -> never places an order.
    r = auth_client.post("/api/trades/execute", json={"symbol": "R_100"})
    assert r.status_code == 200
    assert r.json()["action"] in {"report", "blocked"}
