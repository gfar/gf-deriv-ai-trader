# Deriv AI Trading Assistant & Auto Trader

An AI-powered trading platform for **Deriv synthetic indices** (Boom, Crash,
Volatility). It connects to a Deriv account via the official API, analyses
markets with technical + Smart Money Concepts (SMC) across multiple timeframes,
generates high-probability signals with a confidence score, sizes positions by
risk, and can execute trades automatically — with hard safety switches.

> ⚠️ **Risk & safety notice.** Trading leveraged synthetic indices carries a high
> risk of loss. This software is provided for educational and research purposes.
> Auto-execution is **disabled by default** (`AUTO_TRADING_ENABLED=false`) and
> the client is locked to **demo/virtual accounts** by default
> (`DERIV_DEMO_ONLY=true`). Enable live trading only after you fully understand
> the code and the risks. Nothing here is financial advice.

---

## Features

| Area | What's included |
| --- | --- |
| **Deriv API** | WebSocket client: authorize (API token), balance, portfolio, profit table, statement, candles/ticks, proposal, buy/sell, contract monitoring |
| **Markets** | Boom 300/500/1000, Crash 300/500/1000, Volatility 10/25/50/75/100 |
| **AI engine** | RSI, MACD, ATR, Bollinger Bands, EMA50/EMA200 + SMC: BOS, CHOCH, order blocks, fair value gaps, liquidity sweeps, supply/demand & support/resistance |
| **Multi-timeframe** | M1, M5, M15, H1, H4 weighted confluence; signals require alignment |
| **Confidence engine** | Confidence score, trade direction, market bias, risk rating, human-readable reasons |
| **Lot sizing** | Risk-based position size, max risk amount, recommended SL/TP (Conservative 1% / Moderate 2% / Aggressive 3%) |
| **Execution modes** | Signal-only, Semi-automatic (confirm), Fully-automated |
| **Risk management** | Daily drawdown limit, consecutive-loss cutoff, min-confidence gate, max open positions |
| **Smart exits** | Trailing stop, break-even protection, partial close, dynamic TP |
| **AI learning** | Tracks per-setup outcomes and nudges future confidence by realized edge |
| **Notifications** | Telegram + email (WhatsApp/push scaffolded) |
| **Dashboard** | Live charts (lightweight-charts + TradingView widget), trade journal, signal history, win-rate / drawdown / equity-curve analytics |
| **Security** | Encrypted API tokens (Fernet), JWT auth, TOTP 2FA, audit logs |

---

## Tech stack

- **Frontend:** React + TypeScript + Vite + Tailwind CSS + TradingView/lightweight-charts + Recharts
- **Backend:** Python FastAPI + SQLAlchemy 2 + Alembic
- **Database:** PostgreSQL
- **Real-time:** WebSockets (Deriv API + dashboard signal stream)
- **Deployment:** Docker / docker-compose (AWS guide in `docs/DEPLOYMENT.md`)

---

## Quick start (Docker)

```bash
cp .env.example .env
# Generate an encryption key and paste it into ENCRYPTION_KEY:
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

docker compose up --build
```

- Frontend: http://localhost:5173
- API docs (Swagger): http://localhost:8000/docs
- Health: http://localhost:8000/health

## Local development

**Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL="sqlite+pysqlite:///./dev.db"   # or point at Postgres
uvicorn app.main:app --reload
# tests / lint / types
pytest -q && ruff check app && mypy app
```

**Frontend**
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run lint && npm run typecheck && npm run build
```

> Without a linked Deriv token the platform runs on **synthetic candle data** so
> you can explore the full engine and UI offline.

---

## How a signal is produced

```
candles[M1..H4]  ──►  indicators (RSI/MACD/ATR/BB/EMA)  ┐
                 ──►  SMC (BOS/CHOCH/OB/FVG/sweeps/S&D)  ┼─► per-TF score [-1,1]
                                                          │
        weighted by timeframe (H4 > H1 > M15 > M5 > M1) ──┘
                              │
                              ▼
        blended score ─► direction + bias + confidence(0-100) + risk rating
                              │
            AI-learning edge adjustment (per setup_key)
                              ▼
                  SignalResult (entry, SL=1.5·ATR, TP=3·ATR, reasons)
```

See `docs/ARCHITECTURE.md` for the full design and `docs/DATABASE_SCHEMA.md` for
the data model.

## Project layout

```
backend/   FastAPI app, engine, Deriv client, services, Alembic migrations
frontend/  React + Vite dashboard
docs/      Architecture, database schema, deployment guide
docker-compose.yml
```

## License

Provided as-is for educational use. Review all code before trading real funds.
