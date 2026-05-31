import React from 'react';
import type { PerformanceSummary, ActiveTrade } from '../types/trade';

interface Props {
  performance: PerformanceSummary | null;
  activeTrade: ActiveTrade | null;
  equity: number;
}

const Stat: React.FC<{ label: string; value: string; color?: string }> = ({ label, value, color }) => (
  <div style={{
    display: 'flex',
    justifyContent: 'space-between',
    padding: '1px 4px',
    borderBottom: '1px dotted #333',
  }}>
    <span style={{ color: '#888' }}>{label}</span>
    <span style={{ color: color ?? '#ccc', fontWeight: color ? 'bold' : 'normal' }}>{value}</span>
  </div>
);

export const PnlStatsPanel: React.FC<Props> = ({ performance: p, activeTrade }) => {
  if (!p) return <div style={{ padding: '8px', color: '#888' }}>No trades yet</div>;

  const fmtPnl = (v: number) => (v >= 0 ? '+' : '') + '$' + v.toFixed(2);
  const fmtPct = (v: number) => (v * 100).toFixed(1) + '%';
  const pColor = (v: number) => v > 0 ? '#00cc55' : v < 0 ? '#cc2222' : '#888';

  return (
    <div style={{ fontFamily: '"Consolas", monospace', fontSize: '11px', background: '#000', height: '100%' }}>
      <div style={{ padding: '2px 4px', background: '#111', color: '#fff', borderBottom: '1px solid #444' }}>
        PAPER TRADING STATS
      </div>

      <div style={{ padding: '4px' }}>
        {activeTrade && (
          <div style={{
            padding: '2px 4px',
            marginBottom: '4px',
            border: `1px solid ${activeTrade.direction === 'LONG' ? '#00cc55' : '#cc2222'}`,
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: activeTrade.direction === 'LONG' ? '#00cc55' : '#cc2222' }}>
                ● {activeTrade.direction} {activeTrade.shares}sh
              </span>
              <span style={{ color: '#ccc' }}>@ ${activeTrade.entry_price.toFixed(2)}</span>
            </div>
          </div>
        )}

        <Stat label="Equity" value={'$' + p.current_equity.toFixed(2)} color={pColor(p.return_pct)} />
        <Stat label="Unrealized" value={fmtPnl(p.unrealized_pnl)} color={pColor(p.unrealized_pnl)} />
        <Stat label="Realized" value={fmtPnl(p.realized_pnl)} color={pColor(p.realized_pnl)} />
        <Stat label="Trades" value={String(p.total_trades)} />
        <Stat label="Win Rate" value={fmtPct(p.win_rate)} color={p.win_rate >= 0.5 ? '#00cc55' : '#cc2222'} />
        <Stat label="Profit Factor" value={p.profit_factor.toFixed(2)} color={p.profit_factor >= 1 ? '#00cc55' : '#cc2222'} />
        <Stat label="Expectancy" value={fmtPnl(p.expectancy)} color={pColor(p.expectancy)} />
        <Stat label="Max Drawdown" value={fmtPnl(-p.max_drawdown)} color="#cc2222" />
        <Stat label="Avg Hold" value={(p.avg_hold_seconds / 60).toFixed(1) + 'm'} />
      </div>
    </div>
  );
};
