// Trade TypeScript types
export interface ActiveTrade {
  order_id: string;
  direction: 'LONG' | 'SHORT';
  entry_price: number;
  entry_ts: number;
  stop_loss: number;
  take_profit: number;
  shares: number;
  status: string;
}

export interface PerformanceSummary {
  starting_cash: number;
  current_equity: number;
  realized_pnl: number;
  unrealized_pnl: number;
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  avg_win: number;
  avg_loss: number;
  expectancy: number;
  profit_factor: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  avg_hold_seconds: number;
  avg_commission: number;
  avg_slippage: number;
  long_win_rate: number;
  short_win_rate: number;
  return_pct: number;
  gross_profit: number;
  gross_loss: number;
  peak_equity: number;
  equity_curve: Array<{ timestamp: number; equity: number; trade_count: number }>;
}
