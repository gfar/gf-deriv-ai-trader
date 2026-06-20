"""Async client for the Deriv WebSocket API.

Implements a request/response pattern over a single WebSocket connection using
the Deriv `req_id` correlation field. Only the calls needed by this platform are
wrapped, but the generic `send()` makes the full API reachable.

Reference: https://api.deriv.com/api-explorer
"""

from __future__ import annotations

import asyncio
import itertools
from typing import Any

import websockets
from tenacity import retry, stop_after_attempt, wait_exponential

try:  # websockets >= 13 exposes the connection type here
    from websockets.asyncio.client import ClientConnection as WSConn
except ImportError:  # pragma: no cover - fallback for older websockets
    from typing import Any as WSConn  # type: ignore[assignment]

from app.core.config import settings
from app.core.logging import get_logger
from app.engine.types import Candle

logger = get_logger(__name__)


class DerivAPIError(Exception):
    """Raised when the Deriv API returns an error payload."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


class DerivClient:
    """Single-connection async Deriv API client.

    Usage::

        async with DerivClient(api_token=token) as client:
            balance = await client.balance()
    """

    def __init__(
        self,
        api_token: str | None = None,
        app_id: str | None = None,
        url: str | None = None,
    ) -> None:
        self._api_token = api_token
        self._app_id = app_id or settings.deriv_app_id
        self._url = url or settings.deriv_api_url
        self._ws: WSConn | None = None
        self._req_ids = itertools.count(1)
        self._authorized = False

    @property
    def connect_url(self) -> str:
        return f"{self._url}?app_id={self._app_id}"

    async def __aenter__(self) -> DerivClient:
        await self.connect()
        if self._api_token:
            await self.authorize(self._api_token)
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, max=5))
    async def connect(self) -> None:
        if self._ws is not None:
            return
        logger.info("Connecting to Deriv WS at %s", self._url)
        self._ws = await websockets.connect(self.connect_url, ping_interval=30)

    async def close(self) -> None:
        if self._ws is not None:
            await self._ws.close()
            self._ws = None
            self._authorized = False

    async def send(self, payload: dict[str, Any], timeout: float = 20.0) -> dict[str, Any]:
        """Send a request and await the matching response by `req_id`."""
        if self._ws is None:
            await self.connect()
        assert self._ws is not None

        req_id = next(self._req_ids)
        payload = {**payload, "req_id": req_id}
        import json

        await self._ws.send(json.dumps(payload))

        async def _await_match() -> dict[str, Any]:
            while True:
                raw = await self._ws.recv()  # type: ignore[union-attr]
                data = json.loads(raw)
                if data.get("req_id") == req_id:
                    return data

        data = await asyncio.wait_for(_await_match(), timeout=timeout)
        if "error" in data and data["error"]:
            err = data["error"]
            raise DerivAPIError(err.get("code", "Error"), err.get("message", "Unknown"))
        return data

    # --- Account ---------------------------------------------------------
    async def authorize(self, api_token: str) -> dict[str, Any]:
        data = await self.send({"authorize": api_token})
        self._authorized = True
        return data["authorize"]

    async def balance(self) -> dict[str, Any]:
        data = await self.send({"balance": 1})
        return data["balance"]

    async def portfolio(self) -> list[dict[str, Any]]:
        data = await self.send({"portfolio": 1})
        return data.get("portfolio", {}).get("contracts", [])

    async def profit_table(self, limit: int = 50) -> list[dict[str, Any]]:
        data = await self.send(
            {"profit_table": 1, "description": 1, "limit": limit, "sort": "DESC"}
        )
        return data.get("profit_table", {}).get("transactions", [])

    async def statement(self, limit: int = 50) -> list[dict[str, Any]]:
        data = await self.send({"statement": 1, "description": 1, "limit": limit})
        return data.get("statement", {}).get("transactions", [])

    # --- Market data -----------------------------------------------------
    async def candles(
        self, symbol: str, granularity: int, count: int = 200
    ) -> list[Candle]:
        data = await self.send(
            {
                "ticks_history": symbol,
                "style": "candles",
                "granularity": granularity,
                "count": count,
                "end": "latest",
            }
        )
        out: list[Candle] = []
        for c in data.get("candles", []):
            out.append(
                Candle(
                    epoch=int(c["epoch"]),
                    open=float(c["open"]),
                    high=float(c["high"]),
                    low=float(c["low"]),
                    close=float(c["close"]),
                )
            )
        return out

    async def ticks_history(self, symbol: str, count: int = 100) -> list[float]:
        data = await self.send(
            {"ticks_history": symbol, "style": "ticks", "count": count, "end": "latest"}
        )
        return [float(p) for p in data.get("history", {}).get("prices", [])]

    # --- Trading ---------------------------------------------------------
    async def proposal(
        self,
        symbol: str,
        contract_type: str,
        amount: float,
        duration: int,
        duration_unit: str = "m",
        basis: str = "stake",
    ) -> dict[str, Any]:
        data = await self.send(
            {
                "proposal": 1,
                "symbol": symbol,
                "contract_type": contract_type,
                "amount": amount,
                "basis": basis,
                "currency": "USD",
                "duration": duration,
                "duration_unit": duration_unit,
            }
        )
        return data["proposal"]

    async def buy(self, proposal_id: str, price: float) -> dict[str, Any]:
        if not settings.auto_trading_enabled:
            raise DerivAPIError(
                "AutoTradingDisabled",
                "AUTO_TRADING_ENABLED is false; live buy blocked by kill-switch.",
            )
        data = await self.send({"buy": proposal_id, "price": price})
        return data["buy"]

    async def sell(self, contract_id: str, price: float = 0.0) -> dict[str, Any]:
        data = await self.send({"sell": contract_id, "price": price})
        return data["sell"]

    async def contract_info(self, contract_id: str) -> dict[str, Any]:
        data = await self.send(
            {"proposal_open_contract": 1, "contract_id": contract_id}
        )
        return data.get("proposal_open_contract", {})
