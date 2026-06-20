import { useEffect, useState } from "react";
import { fetchAccountSummary, linkAccount } from "../api/client";
import { Card, Stat } from "../components/ui";
import type { AccountSummary } from "../types";

export default function Account() {
  const [summary, setSummary] = useState<AccountSummary | null>(null);
  const [token, setToken] = useState("");
  const [label, setLabel] = useState("");
  const [isVirtual, setIsVirtual] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function load() {
    fetchAccountSummary().then(setSummary);
  }
  useEffect(load, []);

  async function onLink(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      await linkAccount(token, label, isVirtual);
      setMessage("Account linked successfully.");
      setToken("");
      load();
    } catch (err: any) {
      setMessage(err.response?.data?.detail ?? "Failed to link account");
    } finally {
      setBusy(false);
    }
  }

  const ccy = summary?.currency ?? "USD";

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-xl font-bold">Deriv Account</h1>

      <div className="grid grid-cols-2 gap-4">
        <Stat
          label="Connection"
          value={summary?.connected ? "Connected" : "Not linked"}
          tone={summary?.connected ? "up" : "down"}
        />
        <Stat
          label="Balance"
          value={summary?.balance == null ? "—" : `${summary.balance} ${ccy}`}
        />
      </div>

      <Card title="Link Deriv API Token">
        <p className="mb-3 text-xs text-slate-400">
          Create a token at app.deriv.com → Settings → API token. Tokens are encrypted at
          rest. By default only virtual (demo) accounts may be linked.
        </p>
        <form onSubmit={onLink} className="space-y-3 text-sm">
          <input
            type="password"
            required
            placeholder="API token"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
          />
          <input
            type="text"
            placeholder="Label (optional)"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
          />
          <label className="flex items-center gap-2 text-slate-300">
            <input
              type="checkbox"
              checked={isVirtual}
              onChange={(e) => setIsVirtual(e.target.checked)}
            />
            Virtual (demo) account
          </label>
          <button
            type="submit"
            disabled={busy}
            className="rounded-lg bg-brand px-4 py-2 font-semibold text-slate-950 hover:bg-brand-dark disabled:opacity-50"
          >
            {busy ? "Linking…" : "Link account"}
          </button>
        </form>
        {message && <div className="mt-3 text-sm text-slate-300">{message}</div>}
      </Card>
    </div>
  );
}
