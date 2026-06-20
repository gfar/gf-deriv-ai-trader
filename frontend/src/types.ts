export interface Market {
  key: string;
  symbol: string;
  display_name: string;
  category: string;
}

export interface SignalResult {
  symbol: string;
  direction: "BUY" | "SELL";
  bias: "BULLISH" | "BEARISH" | "NEUTRAL";
  confidence: number;
  risk_rating: "LOW" | "MEDIUM" | "HIGH";
  entry_price: number | null;
  stop_loss: number | null;
  take_profit: number | null;
  atr: number | null;
  reasons: string[];
  timeframe_breakdown: TimeframeBreakdown[];
  aligned_timeframes: number;
  setup_key: string;
}

export interface TimeframeBreakdown {
  timeframe: string;
  score: number;
  indicators: Record<string, number | null>;
  smc: string[];
}

export interface AccountSummary {
  connected: boolean;
  balance: number | null;
  currency: string | null;
  equity: number | null;
  margin_used: number;
  open_positions: number;
  positions: any[];
  daily_pnl: number;
  weekly_pnl: number;
  monthly_pnl: number;
}

export interface TradingSettings {
  execution_mode: "SIGNAL_ONLY" | "SEMI_AUTO" | "FULLY_AUTO";
  risk_mode: "CONSERVATIVE" | "MODERATE" | "AGGRESSIVE";
  risk_percent_override: number | null;
  max_daily_loss_percent: number;
  max_consecutive_losses: number;
  min_confidence: number;
  trailing_stop_enabled: boolean;
  break_even_enabled: boolean;
  partial_close_enabled: boolean;
  notify_telegram: boolean;
  notify_email: boolean;
}

export interface Trade {
  id: number;
  symbol: string;
  direction: string;
  status: string;
  lot_size: number;
  stake: number;
  entry_price: number | null;
  exit_price: number | null;
  stop_loss: number | null;
  take_profit: number | null;
  profit_loss: number;
  is_paper: boolean;
  contract_id: string | null;
  created_at: string | null;
}

export interface Candle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
}

export interface WinRateStats {
  total_trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  net_pnl: number;
  profit_factor: number | null;
  avg_win: number;
  avg_loss: number;
}
