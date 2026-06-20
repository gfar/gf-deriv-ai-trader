"""FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    accounts,
    analytics,
    auth,
    engine,
    markets,
    signals,
    trades,
    twofa,
    ws,
)
from app.api.routes import (
    settings as settings_routes,
)
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.base import Base
from app.db.session import engine as db_engine

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    # Create tables on startup for dev / first-run. Production uses Alembic.
    import app.models as _models  # noqa: F401  (register models on metadata)

    Base.metadata.create_all(bind=db_engine)
    logger.info(
        "Deriv AI Trader API starting (env=%s, auto_trading=%s, demo_only=%s)",
        settings.environment,
        settings.auto_trading_enabled,
        settings.deriv_demo_only,
    )
    yield


app = FastAPI(
    title="Deriv AI Trading Assistant & Auto Trader",
    description="AI-powered analysis and automated trading for Deriv synthetic indices.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(twofa.router)
app.include_router(accounts.router)
app.include_router(markets.router)
app.include_router(signals.router)
app.include_router(engine.router)
app.include_router(settings_routes.router)
app.include_router(trades.router)
app.include_router(analytics.router)
app.include_router(ws.router)


@app.get("/health", tags=["system"])
def health() -> dict:
    return {
        "status": "ok",
        "version": app.version,
        "auto_trading_enabled": settings.auto_trading_enabled,
        "demo_only": settings.deriv_demo_only,
    }


@app.get("/", tags=["system"])
def root() -> dict:
    return {"name": app.title, "docs": "/docs", "health": "/health"}
