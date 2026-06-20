# Architecture

## Overview

```
                         ┌────────────────────────────┐
                         │        Frontend (SPA)       │
                         │  React + Vite + Tailwind    │
                         │  Charts / Signals / Journal │
                         └───────────────┬─────────────┘
                            REST + WS    │
                                         ▼
┌──────────────────────────────────────────────────────────────────┐
│                         Backend (FastAPI)                          │
│                                                                    │
│  api/routes ── auth, accounts, markets, signals, engine,          │
│                settings, trades, analytics, 2fa, ws               │
│      │                                                             │
│      ▼                                                             │
│  services ── market_data, signals, executor, account,             │
│              analytics, learning, audit, twofa                     │
│      │                 │                    │                      │
│      ▼                 ▼                    ▼                      │
│  engine            deriv client        notifications              │
│  (indicators,      (WebSocket)         (telegram/email)           │
│   smc, analyzer,        │                                          │
│   risk, lot_size,       │                                          │
│   exits)                │                                          │
└─────────┬───────────────┼─────────────────────────────┬──────────┘
          │               │                             │
          ▼               ▼                             ▼
    PostgreSQL      Deriv API (wss)               SMTP / Telegram
```

## Backend layers

- **`app/api`** — thin HTTP/WebSocket layer. Routers validate input with Pydantic
  schemas and delegate to services. Auth via `OAuth2PasswordBearer` + JWT.
- **`app/services`** — orchestration. Combine the engine, the Deriv client and the
  database. No HTTP concerns here, so they're easy to test and reuse.
- **`app/engine`** — pure, dependency-light analysis:
  - `indicators.py` — RSI, MACD, ATR, Bollinger, EMA (pandas/numpy).
  - `smc.py` — swing structure, BOS/CHOCH, order blocks, FVG, liquidity sweeps,
    supply/demand & support/resistance proximity.
  - `confluence.py` — turn indicator + SMC snapshots into a per-timeframe score.
  - `analyzer.py` — weight timeframes, blend scores, derive direction/bias/
    confidence/risk and SL/TP from ATR.
  - `lot_size.py`, `risk.py`, `exits.py` — position sizing, guardrails, smart exits.
- **`app/deriv`** — `client.py` (async WebSocket request/response by `req_id`),
  `markets.py` (symbol map), `synthetic.py` (offline fallback data).
- **`app/models`** — SQLAlchemy 2 ORM models; `app/db` — engine/session/base.
- **`app/core`** — config (pydantic-settings), security (JWT, bcrypt, Fernet),
  logging.

## Signal pipeline

1. `services.market_data.fetch_timeframes` pulls M1–H4 candles (live or synthetic).
2. `engine.analyzer.analyze_symbol` computes indicators + SMC per timeframe,
   scores each, and blends with timeframe weights
   (`M1 .10, M5 .15, M15 .20, H1 .25, H4 .30`).
3. Confidence = `min(|blended|,1)·70 + (aligned/total)·30`.
4. `services.learning.confidence_adjustment` nudges by the historical edge of the
   matching `setup_key` (capped ±10).
5. Signals at/above the user's `min_confidence` are persisted.

## Execution flow (`services.executor.plan_and_execute`)

```
signal ─► risk.evaluate_risk ─► lot_size.calculate_lot_size ─► by mode:
   SIGNAL_ONLY   → report
   SEMI_AUTO     → await_confirmation → (on confirm) execute
   FULLY_AUTO    → execute (if risk allows)

execute → if AUTO_TRADING_ENABLED:  Deriv proposal → buy  (live Trade)
          else:                      record paper Trade (no live order)
```

Two independent safety gates protect live execution:
`settings.auto_trading_enabled` (checked in the executor **and** in
`DerivClient.buy`) and `settings.deriv_demo_only` (enforced at account linking).

## Real-time

- The Deriv client holds one WebSocket per request batch and correlates
  responses by `req_id`.
- `/ws/signals` streams periodic scans to the dashboard (JWT via `?token=`).

## Security

- API tokens encrypted at rest with Fernet (`ENCRYPTION_KEY`).
- Passwords hashed with bcrypt; sessions are stateless JWTs.
- Optional TOTP 2FA (RFC 6238, no external dependency).
- Every sensitive action writes an `audit_logs` row.
