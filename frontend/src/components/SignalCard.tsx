import type { SignalResult } from "../types";
import { Badge, ConfidenceBar } from "./ui";

const fmt = (n: number | null) => (n == null ? "—" : n.toFixed(4));

export default function SignalCard({
  signal,
  onSelect,
}: {
  signal: SignalResult;
  onSelect?: (symbol: string) => void;
}) {
  return (
    <div
      className="cursor-pointer rounded-xl border border-slate-800 bg-slate-900/50 p-4 transition hover:border-brand/50"
      onClick={() => onSelect?.(signal.symbol)}
    >
      <div className="flex items-center justify-between">
        <div className="font-semibold text-slate-100">{signal.symbol}</div>
        <Badge tone={signal.direction === "BUY" ? "buy" : "sell"}>{signal.direction}</Badge>
      </div>

      <div className="mt-3 flex items-center justify-between text-sm">
        <span className="text-slate-400">Confidence</span>
        <span className="font-semibold text-slate-100">{signal.confidence}%</span>
      </div>
      <div className="mt-1">
        <ConfidenceBar value={signal.confidence} />
      </div>

      <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
        <div>
          <div className="text-slate-500">Bias</div>
          <div className="font-medium text-slate-200">{signal.bias}</div>
        </div>
        <div>
          <div className="text-slate-500">Risk</div>
          <Badge tone={signal.risk_rating.toLowerCase() as any}>{signal.risk_rating}</Badge>
        </div>
        <div>
          <div className="text-slate-500">TFs aligned</div>
          <div className="font-medium text-slate-200">{signal.aligned_timeframes}/5</div>
        </div>
      </div>

      <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
        <div>
          <div className="text-slate-500">Entry</div>
          <div className="text-slate-200">{fmt(signal.entry_price)}</div>
        </div>
        <div>
          <div className="text-slate-500">SL</div>
          <div className="text-rose-400">{fmt(signal.stop_loss)}</div>
        </div>
        <div>
          <div className="text-slate-500">TP</div>
          <div className="text-emerald-400">{fmt(signal.take_profit)}</div>
        </div>
      </div>

      {signal.reasons.length > 0 && (
        <ul className="mt-3 space-y-1 text-xs text-slate-400">
          {signal.reasons.slice(0, 4).map((r, i) => (
            <li key={i}>• {r}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
