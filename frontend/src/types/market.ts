// TypeScript types for market data
export interface IndexPrice {
  symbol: string;
  price: number;
  pct_change: number;
}

export interface SymbolEvent {
  symbol: string;
  count: number;
  price: number;
  pct_change: number;
  last_ts: number;
}

export interface DiagnosticsState {
  tick_count: number;
  updates_per_second: number;
  dropped_ticks: number;
  dq_stats: {
    total_received: number;
    total_rejected: number;
    total_accepted: number;
    rejection_rate: number;
  };
  burst_active: boolean;
  pressure_1m: number;
  regime: string;
  paper_trading: boolean;
  ws_clients: number;
}

export interface SessionState {
  running: boolean;
  paper_trading: boolean;
  mode: string;
  speed: number;
  session_start_ts: number;
  tick_count: number;
  updates_per_second: number;
  tick_rate_hz: number;
  symbol_count: number;
  universe_name?: string;
  last_tick_ts: number;
  dropped_ticks: number;
}

export interface ChartBar {
  time: number;
  value: number;
}

export interface LogEvent {
  event_type: string;
  message: string;
  timestamp: number;
  data: Record<string, unknown>;
  level: string;
  count: number;
}
