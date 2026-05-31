// Breadth state TypeScript types
export interface BreadthWindow {
  window_seconds: number;
  highs_count: number;
  lows_count: number;
  hl_ratio: number;
  net_breadth: number;
  pressure_score: number;
  acceleration: number;
  burst_detected: boolean;
  event_rate: number;
}

export interface BreadthState {
  windows: Record<string, BreadthWindow>;
  total_highs_session: number;
  total_lows_session: number;
  last_burst_ts: number;
  last_update_ts: number;
}

export interface EMAState {
  symbol: string;
  ema_value: number;
  current_price: number;
  bias: 'ABOVE' | 'BELOW' | 'NEUTRAL' | 'INSUFFICIENT_DATA';
  tick_count: number;
  is_valid: boolean;
}

export interface RegimeState {
  regime: string;
  confidence: number;
  timestamp: number;
  reason: string;
  prev_regime: string;
}
