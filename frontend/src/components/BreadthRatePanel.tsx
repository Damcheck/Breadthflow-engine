import React from 'react';
import type { BreadthState } from '../types/breadth';

interface Props {
  breadth: BreadthState | null;
}

const WINDOWS = [
  { key: '1200', label: '20m' },
  { key: '300', label: '5m' },
  { key: '60', label: '1m' },
  { key: '30', label: '30s' },
];

export const BreadthRatePanel: React.FC<Props> = ({ breadth }) => {
  return (
    <div style={{
      background: '#000',
      padding: '4px',
      borderBottom: '1px solid #444',
      fontFamily: 'monospace',
      fontSize: '12px'
    }}>
      {/* Top Ticker Row (Mocked to match image) */}
      <div style={{ display: 'flex', gap: '8px', color: '#ccc', marginBottom: '8px', fontSize: '11px' }}>
        <span>30s: <span style={{ color: '#00cc77' }}>GWW</span> 14 <span style={{ color: '#00cc77' }}>VST</span> 14 <span style={{ color: '#ff3333' }}>SPOT</span> 12 <span style={{ color: '#ff3333' }}>AMGN</span> 10</span>
        <span>1m: <span style={{ color: '#00cc77' }}>ASML</span> 18 <span style={{ color: '#00cc77' }}>VST</span> 15 <span style={{ color: '#ff3333' }}>SYK</span> 15 <span style={{ color: '#ff3333' }}>VRT</span> 15</span>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: '2px' }}>
        <span style={{ fontSize: '13px', fontWeight: 'bold' }}>rate</span>
        <div style={{ display: 'flex', width: '60%', justifyContent: 'center', gap: '20px' }}>
          <span style={{ color: '#ccc' }}>Lows</span>
          <span style={{ color: '#ccc' }}>Highs</span>
        </div>
        <span style={{ width: '40px' }}></span> {/* spacer */}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        {WINDOWS.map(({ key, label }) => {
          const w = breadth?.windows?.[key];
          const highs = w?.highs_count ?? 0;
          const lows = w?.lows_count ?? 0;
          const maxVal = Math.max(2500, highs + lows); // scale arbitrarily for visual matching

          const highPct = Math.min((highs / maxVal) * 100, 50);
          const lowPct = Math.min((lows / maxVal) * 100, 50);

          return (
            <div key={key} style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}>
              {/* Left Number (Lows) */}
              <span style={{ color: '#ccc', width: '40px', textAlign: 'left' }}>{lows > 0 ? lows : ''}</span>

              {/* Center Bars Container */}
              <div style={{ display: 'flex', flex: 1, alignItems: 'center', justifyContent: 'center' }}>
                {/* Lows Bar (Red, growing left) */}
                <div style={{ flex: 1, display: 'flex', justifyContent: 'flex-end' }}>
                  <div style={{
                    width: `${lowPct * 2}%`,
                    height: '14px',
                    background: '#cc2222',
                  }} />
                </div>

                {/* Center Label */}
                <span style={{ width: '30px', textAlign: 'center', color: '#ccc', fontSize: '11px' }}>{label}</span>

                {/* Highs Bar (Green, growing right) */}
                <div style={{ flex: 1, display: 'flex', justifyContent: 'flex-start' }}>
                  <div style={{
                    width: `${highPct * 2}%`,
                    height: '14px',
                    background: '#00cc55',
                  }} />
                </div>
              </div>

              {/* Right Number (Highs) */}
              <span style={{ color: '#ccc', width: '40px', textAlign: 'right' }}>{highs > 0 ? highs : ''}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};
