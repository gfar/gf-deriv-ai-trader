import { useEffect, useState } from "react";
import CandleChart from "../components/CandleChart";
import SignalCard from "../components/SignalCard";
import TradingViewWidget from "../components/TradingViewWidget";
import { Card, Stat } from "../components/ui";
import {
  fetchAccountSummary,
  fetchCandles,
  fetchMarkets,
  scanSignals,
} from "../api/client";
import type { AccountSummary, Candle, Market, SignalResult } from "../types";

const money = (n: number | null, ccy = "USD") =>
  n == null ? "—" : `${n.toLocaleString(undefined, { maximumFractionDigits: 2 })} ${ccy}`;

export default function Dashboard() {
  const [summary, setSummary] = useState<AccountSummary | null>(null);
  const [signals, setSignals] = useState<SignalResult[]>([]);
  const [markets, setMarkets] = useState<Market[]>([]);
  const [selected, setSelected] = useState<string>("R_100");
  const [candles, setCandles] = useState<Candle[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([fetchAccountSummary(), scanSignals(undefined, 0), fetchMarkets()])
      .then(([s, sig, m]) => {
        setSummary(s);
        setSignals(sig.slice(0, 6));
        setMarkets(m);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    fetchCandles(selected, "M5").then(setCandles).catch(() => setCandles([]));
  }, [selected]);

  const ccy = summary?.currency ?? "USD";

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold">Dashboard</h1>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Balance" value={money(summary?.balance ?? null, ccy)} />
        <Stat label="Equity" value={money(summary?.equity ?? null, ccy)} />
        <Stat label="Margin Used" value={money(summary?.margin_used ?? 0, ccy)} />
        <Stat
          label="Open Positions"
          value={summary?.open_positions ?? 0}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Stat
          label="Daily P/L"
          value={money(summary?.daily_pnl ?? 0, ccy)}
          tone={(summary?.daily_pnl ?? 0) >= 0 ? "up" : "down"}
        />
        <Stat
          label="Weekly P/L"
          value={money(summary?.weekly_pnl ?? 0, ccy)}
          tone={(summary?.weekly_pnl ?? 0) >= 0 ? "up" : "down"}
        />
        <Stat
          label="Monthly P/L"
          value={money(summary?.monthly_pnl ?? 0, ccy)}
          tone={(summary?.monthly_pnl ?? 0) >= 0 ? "up" : "down"}
        />
      </div>

      {!summary?.connected && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-300">
          No live Deriv account linked — showing synthetic demo data. Link a token on the
          Account page to see real balances.
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card
          title="Live Chart"
          className="lg:col-span-2"
          action={
            <select
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-200"
            >
              {markets.map((m) => (
                <option key={m.symbol} value={m.symbol}>
                  {m.display_name}
                </option>
              ))}
            </select>
          }
        >
          {candles.length ? (
            <CandleChart candles={candles} />
          ) : (
            <div className="grid h-[360px] place-items-center text-slate-500">
              No candle data
            </div>
          )}
        </Card>

        <Card title="TradingView">
          <TradingViewWidget />
        </Card>
      </div>

      <div>
        <h2 className="mb-3 text-sm font-semibold text-slate-300">Top Signals</h2>
        {loading ? (
          <div className="text-slate-500">Scanning markets…</div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {signals.map((s) => (
              <SignalCard key={s.symbol} signal={s} onSelect={setSelected} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
