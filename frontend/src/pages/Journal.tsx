import { useEffect, useState } from "react";
import { fetchJournal } from "../api/client";
import { Badge } from "../components/ui";
import type { Trade } from "../types";

export default function Journal() {
  const [trades, setTrades] = useState<Trade[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchJournal()
      .then(setTrades)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-bold">Trade Journal</h1>
      {loading ? (
        <div className="text-slate-500">Loading…</div>
      ) : trades.length === 0 ? (
        <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-6 text-center text-slate-500">
          No trades yet. Execute a signal to populate the journal.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-900/70 text-left text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Symbol</th>
                <th className="px-3 py-2">Dir</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Lot</th>
                <th className="px-3 py-2">Stake</th>
                <th className="px-3 py-2">Entry</th>
                <th className="px-3 py-2">Exit</th>
                <th className="px-3 py-2">P/L</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {trades.map((t) => (
                <tr key={t.id} className="text-slate-200">
                  <td className="px-3 py-2 font-medium">{t.symbol}</td>
                  <td className="px-3 py-2">
                    <Badge tone={t.direction === "BUY" ? "buy" : "sell"}>{t.direction}</Badge>
                  </td>
                  <td className="px-3 py-2 text-slate-400">{t.status}</td>
                  <td className="px-3 py-2">{t.lot_size}</td>
                  <td className="px-3 py-2">{t.stake}</td>
                  <td className="px-3 py-2">{t.entry_price ?? "—"}</td>
                  <td className="px-3 py-2">{t.exit_price ?? "—"}</td>
                  <td
                    className={`px-3 py-2 font-semibold ${
                      t.profit_loss >= 0 ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    {t.profit_loss.toFixed(2)}
                  </td>
                  <td className="px-3 py-2 text-xs text-slate-500">
                    {t.is_paper ? "Paper" : "Live"}
                  </td>
                  <td className="px-3 py-2 text-xs text-slate-500">
                    {t.created_at ? new Date(t.created_at).toLocaleString() : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
