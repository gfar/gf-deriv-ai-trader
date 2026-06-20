import axios from "axios";
import type {
  AccountSummary,
  Candle,
  Market,
  SignalResult,
  Trade,
  TradingSettings,
  WinRateStats,
} from "../types";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({ baseURL });

const TOKEN_KEY = "deriv_ai_token";

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (error) => {
    if (error.response?.status === 401 && !location.pathname.startsWith("/login")) {
      setToken(null);
      location.href = "/login";
    }
    return Promise.reject(error);
  },
);

// --- Auth ---
export async function register(email: string, password: string, fullName?: string) {
  return api.post("/api/auth/register", { email, password, full_name: fullName });
}

export async function login(email: string, password: string, totpCode?: string) {
  const res = await api.post<{ access_token: string }>("/api/auth/login", {
    email,
    password,
    totp_code: totpCode,
  });
  return res.data.access_token;
}

export async function fetchMe() {
  const res = await api.get("/api/auth/me");
  return res.data;
}

// --- Markets ---
export async function fetchMarkets(): Promise<Market[]> {
  return (await api.get<Market[]>("/api/markets")).data;
}

export async function fetchCandles(symbol: string, timeframe: string): Promise<Candle[]> {
  const res = await api.get<{ candles: Candle[] }>("/api/markets/candles", {
    params: { symbol, timeframe, count: 200 },
  });
  return res.data.candles;
}

// --- Signals ---
export async function scanSignals(
  symbol?: string,
  minConfidence = 0,
): Promise<SignalResult[]> {
  const res = await api.post<SignalResult[]>("/api/signals/scan", null, {
    params: { symbol, min_confidence: minConfidence },
  });
  return res.data;
}

// --- Account ---
export async function fetchAccountSummary(): Promise<AccountSummary> {
  return (await api.get<AccountSummary>("/api/accounts/summary")).data;
}

export async function linkAccount(apiToken: string, label: string, isVirtual: boolean) {
  return api.post("/api/accounts", {
    api_token: apiToken,
    label,
    is_virtual: isVirtual,
  });
}

// --- Settings ---
export async function fetchSettings(): Promise<TradingSettings> {
  return (await api.get<TradingSettings>("/api/settings")).data;
}

export async function updateSettings(patch: Partial<TradingSettings>) {
  return (await api.put<TradingSettings>("/api/settings", patch)).data;
}

// --- Trades ---
export async function fetchJournal(): Promise<Trade[]> {
  return (await api.get<Trade[]>("/api/trades/journal")).data;
}

export async function executeTrade(symbol: string, confirm: boolean) {
  return (await api.post("/api/trades/execute", { symbol, confirm })).data;
}

// --- Analytics ---
export async function fetchOverview(): Promise<{
  account: AccountSummary;
  win_rate: WinRateStats;
  drawdown: { max_drawdown: number; max_drawdown_percent: number };
}> {
  return (await api.get("/api/analytics/overview")).data;
}

export async function fetchEquityCurve(): Promise<
  { timestamp: string; equity: number; pnl: number }[]
> {
  return (await api.get("/api/analytics/equity-curve")).data;
}

export async function calcLotSize(payload: {
  account_balance: number;
  entry_price: number;
  stop_loss: number;
  take_profit?: number;
  risk_mode: string;
}) {
  return (await api.post("/api/engine/lot-size", payload)).data;
}
