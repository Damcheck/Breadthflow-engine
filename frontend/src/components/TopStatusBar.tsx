import React from 'react';
import type { IndexPrice } from '../types/market';
import type { RegimeState } from '../types/breadth';
import { pctChangeColor } from '../utils/colors';
import type { WSStatus } from '../hooks/useMarketSocket';

interface Props {
  indexPrices: IndexPrice[];
  regime: RegimeState | null;
  wsStatus: WSStatus;
}

const WS_STATUS_COLORS: Record<WSStatus, string> = {
  connected: '#00ff88',
  connecting: '#ffaa00',
  reconnecting: '#ff6600',
  disconnected: '#ff3333',
};

export const TopStatusBar: React.FC<Props> = ({
  indexPrices, regime, wsStatus
}) => {
  const now = new Date();
  const timeStr = now.toLocaleTimeString('en-US', { hour12: true, hour: 'numeric', minute: '2-digit', second: '2-digit' });

  // Get index data if available
  const spy = indexPrices.find(i => i.symbol === 'SPY');
  const qqq = indexPrices.find(i => i.symbol === 'QQQ');
  const iwm = indexPrices.find(i => i.symbol === 'IWM');

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      padding: '2px 8px',
      background: '#000',
      borderBottom: '1px solid #444',
      flexShrink: 0,
    }}>
      {/* Top Line */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: '12px', fontWeight: 'bold', color: '#ccc' }}>
          © 2026 BreadthFlowEngine
        </span>
        <span style={{ fontSize: '12px', color: '#aaa', marginLeft: 'auto', marginRight: 'auto' }}>
          {timeStr}
        </span>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <span style={{ color: '#555', fontSize: '11px' }}>tradier <span style={{ color: WS_STATUS_COLORS[wsStatus] }}>●</span></span>
          <span style={{ color: '#555', fontSize: '11px' }}>coinbase <span style={{ color: WS_STATUS_COLORS[wsStatus] }}>●</span></span>
        </div>
      </div>

      {/* Second Line: Tickers */}
      <div style={{ display: 'flex', justifyContent: 'center', gap: '24px', paddingTop: '2px', paddingBottom: '4px' }}>
        {[spy, qqq, iwm].map(idx => {
          if (!idx) return null;
          const isPos = idx.pct_change >= 0;
          const color = isPos ? '#00cc77' : '#ff3333';
          return (
            <div key={idx.symbol} style={{ fontSize: '13px', fontWeight: 'bold', color }}>
              {idx.symbol} ${idx.price.toFixed(2)} ({isPos ? '+' : ''}{idx.pct_change.toFixed(2)}%)
            </div>
          );
        })}
      </div>
    </div>
  );
};
