import { useState, useCallback, useRef } from 'react';
import type { BreadthState, EMAState, RegimeState } from '../types/breadth';
import type { IndexPrice, DiagnosticsState, SessionState, ChartBar, LogEvent } from '../types/market';
import type { PerformanceSummary, ActiveTrade } from '../types/trade';
import type { SymbolEvent } from '../types/market';

export interface DashboardState {
  breadth: BreadthState | null;
  ema: EMAState | null;
  regime: RegimeState | null;
  index_prices: IndexPrice[];
  top_highs: SymbolEvent[];
  top_lows: SymbolEvent[];
  log_events: LogEvent[];
  performance: PerformanceSummary | null;
  active_trade: ActiveTrade | null;
  diagnostics: DiagnosticsState | null;
  session_state: SessionState | null;
  chart_index: ChartBar[];
  chart_breadth: ChartBar[];
  lastUpdateTs: number;
}

const INITIAL_STATE: DashboardState = {
  breadth: null,
  ema: null,
  regime: null,
  index_prices: [],
  top_highs: [],
  top_lows: [],
  log_events: [],
  performance: null,
  active_trade: null,
  diagnostics: null,
  session_state: null,
  chart_index: [],
  chart_breadth: [],
  lastUpdateTs: 0,
};

export function useDashboardState() {
  const [state, setState] = useState<DashboardState>(INITIAL_STATE);
  const stateRef = useRef(state);

  const onMessage = useCallback((data: unknown) => {
    if (!data || typeof data !== 'object') return;
    const msg = data as Record<string, unknown>;

    if (msg.type === 'snapshot') {
      const next: DashboardState = {
        breadth: (msg.breadth as BreadthState) ?? stateRef.current.breadth,
        ema: (msg.ema as EMAState) ?? stateRef.current.ema,
        regime: (msg.regime as RegimeState) ?? stateRef.current.regime,
        index_prices: (msg.index_prices as IndexPrice[]) ?? stateRef.current.index_prices,
        top_highs: (msg.top_highs as SymbolEvent[]) ?? stateRef.current.top_highs,
        top_lows: (msg.top_lows as SymbolEvent[]) ?? stateRef.current.top_lows,
        log_events: (msg.log_events as LogEvent[]) ?? stateRef.current.log_events,
        performance: (msg.performance as PerformanceSummary) ?? stateRef.current.performance,
        active_trade: (msg.active_trade as ActiveTrade | null) ?? null,
        diagnostics: (msg.diagnostics as DiagnosticsState) ?? stateRef.current.diagnostics,
        session_state: (msg.session_state as SessionState) ?? stateRef.current.session_state,
        chart_index: (msg.chart_index as ChartBar[]) ?? stateRef.current.chart_index,
        chart_breadth: (msg.chart_breadth as ChartBar[]) ?? stateRef.current.chart_breadth,
        lastUpdateTs: Date.now(),
      };
      stateRef.current = next;
      setState(next);
    } else if (msg.type === 'export_trades') {
      // Trigger CSV download
      const trades = msg.trades as object[];
      if (!trades?.length) return;
      const headers = Object.keys(trades[0]).join(',');
      const rows = trades.map(t => Object.values(t).join(',')).join('\n');
      const blob = new Blob([headers + '\n' + rows], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `breadthflow_trades_${Date.now()}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } else if (msg.type === 'export_logs') {
      const logs = msg.logs as Array<{ message: string; timestamp: number; event_type: string }>;
      if (!logs?.length) return;
      const text = logs.map(l => `[${new Date(l.timestamp * 1000).toISOString()}] [${l.event_type}] ${l.message}`).join('\n');
      const blob = new Blob([text], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `breadthflow_log_${Date.now()}.txt`;
      a.click();
      URL.revokeObjectURL(url);
    }
  }, []);

  return { state, onMessage };
}
