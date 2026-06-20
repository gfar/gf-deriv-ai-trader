"""Unit tests for the analysis engine."""

from __future__ import annotations

import pandas as pd

from app.deriv.synthetic import generate_candles
from app.engine.analyzer import analyze_symbol
from app.engine.indicators import atr, bollinger_bands, compute_snapshot, ema, macd, rsi
from app.engine.lot_size import calculate_lot_size
from app.engine.risk import RiskLimits, RiskState, evaluate_risk
from app.engine.smc import analyze_smc
from app.engine.types import candles_to_frame
from app.models.enums import RiskMode, Timeframe


def _frame(n: int = 250):
    candles = generate_candles("R_100", 60, n, seed=7)
    return candles_to_frame(candles)


def test_rsi_bounds():
    series = _frame()["close"]
    values = rsi(series)
    assert values.between(0, 100).all()


def test_ema_macd_atr_bollinger_shapes():
    df = _frame()
    assert len(ema(df["close"], 50)) == len(df)
    macd_line, signal_line, hist = macd(df["close"])
    assert len(macd_line) == len(signal_line) == len(hist)
    assert (atr(df) >= 0).all()
    upper, middle, lower = bollinger_bands(df["close"])
    assert (upper >= lower).all()


def test_compute_snapshot_populated():
    snap = compute_snapshot(_frame())
    assert snap.rsi is not None
    assert snap.ema_50 is not None
    assert snap.close is not None


def test_smc_handles_short_frame():
    snap = analyze_smc(pd.DataFrame(columns=["open", "high", "low", "close"]))
    assert snap.bos is None


def test_analyze_symbol_produces_signal():
    candles = {
        tf: generate_candles("BOOM1000", 60 * (i + 1), 200, seed=i)
        for i, tf in enumerate(
            [Timeframe.M1, Timeframe.M5, Timeframe.M15, Timeframe.H1, Timeframe.H4]
        )
    }
    result = analyze_symbol("BOOM1000", candles)
    assert 0 <= result.confidence <= 100
    assert result.direction.value in {"BUY", "SELL"}
    assert len(result.timeframe_breakdown) == 5


def test_lot_size_risk_cap():
    res = calculate_lot_size(
        account_balance=1000,
        entry_price=100,
        stop_loss=98,
        risk_mode=RiskMode.CONSERVATIVE,
        value_per_point=1.0,
    )
    # 1% of 1000 = 10 risk, SL distance 2 -> lot 5
    assert res.max_risk_amount == 10.0
    assert res.suggested_lot_size == 5.0


def test_risk_blocks_on_drawdown():
    decision = evaluate_risk(
        RiskState(
            starting_balance=1000,
            current_equity=940,
            realized_daily_pnl=-60,
            consecutive_losses=0,
            open_positions=0,
        ),
        RiskLimits(max_daily_loss_percent=5.0),
        signal_confidence=90,
    )
    assert decision.allowed is False
    assert any("drawdown" in r.lower() for r in decision.reasons)


def test_risk_blocks_on_consecutive_losses():
    decision = evaluate_risk(
        RiskState(
            starting_balance=1000,
            current_equity=1000,
            realized_daily_pnl=0,
            consecutive_losses=3,
            open_positions=0,
        ),
        RiskLimits(max_consecutive_losses=3),
        signal_confidence=90,
    )
    assert decision.allowed is False
