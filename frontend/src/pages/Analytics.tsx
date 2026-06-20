import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchEquityCurve, fetchOverview } from "../api/client";
import { Card, Stat } from "../components/ui";
import type { WinRateStats } from "../types";

export default function Analytics() {
  const [win, setWin] = useState<WinRateStats | null>(null);
  const [dd, setDd] = useState<{ max_drawdown: number; max_drawdown_percent: number } | null>(
    null,
  );
  const [curve, setCurve] = useState<{ timestamp: string; equity: number }[]>([]);

  useEffect(() => {
    fetchOverview().then((o) => {
      setWin(o.win_rate);
      setDd(o.drawdown);
    });
    fetchEquityCurve().then(setCurve);
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold">Analytics</h1>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Win Rate" value={`${win?.win_rate ?? 0}%`} />
        <Stat label="Total Trades" value={win?.total_trades ?? 0} />
        <Stat
          label="Net P/L"
          value={(win?.net_pnl ?? 0).toFixed(2)}
          tone={(win?.net_pnl ?? 0) >= 0 ? "up" : "down"}
        />
        <Stat label="Profit Factor" value={win?.profit_factor ?? "—"} />
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Wins" value={win?.wins ?? 0} tone="up" />
        <Stat label="Losses" value={win?.losses ?? 0} tone="down" />
        <Stat label="Max Drawdown" value={(dd?.max_drawdown ?? 0).toFixed(2)} tone="down" />
        <Stat label="Max DD %" value={`${dd?.max_drawdown_percent ?? 0}%`} tone="down" />
      </div>

      <Card title="Equity Curve">
        {curve.length === 0 ? (
          <div className="grid h-[300px] place-items-center text-slate-500">
            No closed trades yet — equity curve will appear here.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={curve}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
              <XAxis dataKey="timestamp" hide />
              <YAxis stroke="#64748b" fontSize={12} />
              <Tooltip
                contentStyle={{
                  background: "#0f172a",
                  border: "1px solid #1e293b",
                  borderRadius: 8,
                  color: "#e2e8f0",
                }}
              />
              <Line type="monotone" dataKey="equity" stroke="#22d3ee" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </Card>
    </div>
  );
}
