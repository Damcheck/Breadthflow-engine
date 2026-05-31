import React from 'react';
import type { SymbolEvent } from '../types/market';

interface Props {
  data: SymbolEvent[];
  type: 'HIGH' | 'LOW';
  burstActive?: boolean;
}

export const SessionHighsTable: React.FC<Props> = ({ data, type, burstActive }) => {
  const isHigh = type === 'HIGH';
  const borderColor = isHigh ? '#00cc55' : '#cc2222';
  const titleColor = isHigh ? '#00cc55' : '#cc2222';
  const title = isHigh ? 'Session new highs' : 'Session new lows';
  const burstLabel = burstActive && isHigh ? ' [BURST]' : '';

  return (
    <div style={{
      borderTop: `1px solid ${borderColor}`,
      borderLeft: `1px solid ${borderColor}`,
      borderRight: `1px solid ${borderColor}`,
      borderBottom: 'none',
      background: '#000',
      display: 'flex',
      flexDirection: 'column',
      height: '100%',
      fontFamily: 'monospace',
    }}>
      {/* Title */}
      <div style={{ padding: '2px 4px', color: titleColor, fontSize: '12px' }}>
        {title}
        {burstLabel && <span style={{ color: '#ffcc00' }}>{burstLabel}</span>}
      </div>

      {/* Header */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: '50px 40px 60px 1fr',
        color: '#ccc',
        fontSize: '11px',
        padding: '0 4px 4px 4px',
        borderBottom: '1px dotted #444',
      }}>
        <span>Symbol</span>
        <span style={{ textAlign: 'right' }}>Count</span>
        <span style={{ textAlign: 'right' }}>Price</span>
        <span style={{ textAlign: 'right' }}>% Chg</span>
      </div>

      {/* Rows */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '2px 4px' }}>
        {data.slice(0, 20).map((row, i) => {
          const isPos = row.pct_change >= 0;
          const rowColor = isPos ? '#00cc55' : '#cc2222';
          const isRecent = Date.now() / 1000 - row.last_ts < 2; // highlight if updated in last 2s
          
          const bg = isRecent ? '#ffcc00' : 'transparent';
          const fg = isRecent ? '#000' : rowColor;

          return (
            <div key={row.symbol} style={{
              display: 'grid',
              gridTemplateColumns: '50px 40px 60px 1fr',
              fontSize: '11px',
              background: bg,
              color: fg,
              padding: '1px 0'
            }}>
              <span>{isPos ? '▲' : '▼'}{row.symbol}</span>
              <span style={{ textAlign: 'right', color: isRecent ? '#000' : '#ccc' }}>{row.count}</span>
              <span style={{ textAlign: 'right', color: isRecent ? '#000' : '#ccc' }}>{row.price.toFixed(2)}</span>
              <span style={{ textAlign: 'right' }}>{isPos ? '+' : ''}{row.pct_change.toFixed(2)}%</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const SessionLowsTable: React.FC<Props> = (props) => (
  <SessionHighsTable {...props} type="LOW" />
);
