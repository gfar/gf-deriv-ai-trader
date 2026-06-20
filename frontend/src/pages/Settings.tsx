import { useEffect, useState } from "react";
import { fetchSettings, updateSettings } from "../api/client";
import { Card } from "../components/ui";
import type { TradingSettings } from "../types";

const EXEC_MODES = [
  { v: "SIGNAL_ONLY", label: "Signal Only (alerts)" },
  { v: "SEMI_AUTO", label: "Semi-Automatic (confirm)" },
  { v: "FULLY_AUTO", label: "Fully Automated" },
];
const RISK_MODES = [
  { v: "CONSERVATIVE", label: "Conservative (1%)" },
  { v: "MODERATE", label: "Moderate (2%)" },
  { v: "AGGRESSIVE", label: "Aggressive (3%)" },
];

export default function Settings() {
  const [s, setS] = useState<TradingSettings | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    fetchSettings().then(setS);
  }, []);

  async function patch(update: Partial<TradingSettings>) {
    const next = await updateSettings(update);
    setS(next);
    setSaved(true);
    setTimeout(() => setSaved(false), 1500);
  }

  if (!s) return <div className="text-slate-500">Loading…</div>;

  return (
    <div className="max-w-2xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Trading Settings</h1>
        {saved && <span className="text-xs text-emerald-400">Saved</span>}
      </div>

      <Card title="Execution Mode">
        <div className="space-y-2">
          {EXEC_MODES.map((m) => (
            <label key={m.v} className="flex items-center gap-2 text-sm text-slate-200">
              <input
                type="radio"
                checked={s.execution_mode === m.v}
                onChange={() => patch({ execution_mode: m.v as any })}
              />
              {m.label}
            </label>
          ))}
        </div>
      </Card>

      <Card title="Risk Mode">
        <div className="space-y-2">
          {RISK_MODES.map((m) => (
            <label key={m.v} className="flex items-center gap-2 text-sm text-slate-200">
              <input
                type="radio"
                checked={s.risk_mode === m.v}
                onChange={() => patch({ risk_mode: m.v as any })}
              />
              {m.label}
            </label>
          ))}
        </div>
      </Card>

      <Card title="Risk Management">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <label className="space-y-1">
            <span className="text-slate-400">Max daily loss %</span>
            <input
              type="number"
              value={s.max_daily_loss_percent}
              onChange={(e) => patch({ max_daily_loss_percent: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-slate-100"
            />
          </label>
          <label className="space-y-1">
            <span className="text-slate-400">Max consecutive losses</span>
            <input
              type="number"
              value={s.max_consecutive_losses}
              onChange={(e) => patch({ max_consecutive_losses: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-slate-100"
            />
          </label>
          <label className="space-y-1">
            <span className="text-slate-400">Min confidence %</span>
            <input
              type="number"
              value={s.min_confidence}
              onChange={(e) => patch({ min_confidence: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-slate-100"
            />
          </label>
        </div>
      </Card>

      <Card title="Smart Exit & Notifications">
        <div className="space-y-2 text-sm text-slate-200">
          {(
            [
              ["trailing_stop_enabled", "Trailing stop"],
              ["break_even_enabled", "Break-even protection"],
              ["partial_close_enabled", "Partial close"],
              ["notify_telegram", "Telegram notifications"],
              ["notify_email", "Email notifications"],
            ] as const
          ).map(([key, label]) => (
            <label key={key} className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={s[key] as boolean}
                onChange={(e) => patch({ [key]: e.target.checked } as any)}
              />
              {label}
            </label>
          ))}
        </div>
      </Card>
    </div>
  );
}
