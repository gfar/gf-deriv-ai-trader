import { useEffect, useState } from "react";
import SignalCard from "../components/SignalCard";
import { executeTrade, scanSignals } from "../api/client";
import type { SignalResult } from "../types";

export default function Signals() {
  const [signals, setSignals] = useState<SignalResult[]>([]);
  const [minConfidence, setMinConfidence] = useState(0);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);

  function load() {
    setLoading(true);
    scanSignals(undefined, minConfidence)
      .then(setSignals)
      .finally(() => setLoading(false));
  }

  useEffect(load, [minConfidence]);

  async function onExecute(symbol: string) {
    setMessage(null);
    try {
      const res = await executeTrade(symbol, false);
      setMessage(`${symbol}: ${res.action} — ${res.detail}`);
    } catch (e: any) {
      setMessage(e.response?.data?.detail ?? "Execution failed");
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-bold">Signal Scanner</h1>
        <div className="flex items-center gap-3 text-sm">
          <label className="text-slate-400">Min confidence: {minConfidence}%</label>
          <input
            type="range"
            min={0}
            max={95}
            step={5}
            value={minConfidence}
            onChange={(e) => setMinConfidence(Number(e.target.value))}
          />
          <button
            onClick={load}
            className="rounded-lg border border-slate-700 px-3 py-1 text-slate-200 hover:bg-slate-800"
          >
            Rescan
          </button>
        </div>
      </div>

      {message && (
        <div className="rounded-lg border border-brand/30 bg-brand/10 px-4 py-2 text-sm text-brand">
          {message}
        </div>
      )}

      {loading ? (
        <div className="text-slate-500">Analyzing all markets across M1–H4…</div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {signals.map((s) => (
            <div key={s.symbol} className="space-y-2">
              <SignalCard signal={s} />
              <button
                onClick={() => onExecute(s.symbol)}
                className="w-full rounded-lg border border-slate-700 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-800"
              >
                Execute (per current mode)
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
