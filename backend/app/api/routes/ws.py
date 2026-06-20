"""WebSocket endpoint streaming live signal scans to the dashboard."""

from __future__ import annotations

import asyncio
import contextlib

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.logging import get_logger
from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.deriv.markets import ALL_SYMBOLS
from app.services.signals import generate_signal

logger = get_logger(__name__)
router = APIRouter()


@router.websocket("/ws/signals")
async def signals_stream(websocket: WebSocket) -> None:
    """Stream periodic signal scans. Auth via `?token=` query parameter."""
    await websocket.accept()
    token = websocket.query_params.get("token")
    payload = decode_access_token(token) if token else None
    if not payload:
        await websocket.send_json({"error": "unauthorized"})
        await websocket.close()
        return
    user_id = int(payload["sub"])

    interval = int(websocket.query_params.get("interval", "30"))
    try:
        while True:
            db = SessionLocal()
            try:
                for symbol in ALL_SYMBOLS:
                    result = await generate_signal(
                        symbol, db=db, user_id=user_id, min_confidence=0.0
                    )
                    await websocket.send_json({"type": "signal", "data": result.as_dict()})
            finally:
                db.close()
            await asyncio.sleep(max(5, interval))
    except WebSocketDisconnect:
        logger.info("Signal stream disconnected for user %s", user_id)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Signal stream error: %s", exc)
        with contextlib.suppress(Exception):
            await websocket.close()
