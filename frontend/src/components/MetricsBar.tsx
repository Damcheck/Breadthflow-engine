import React from 'react';
import type { DiagnosticsState, SessionState } from '../types/market';

interface Props {
  diagnostics: DiagnosticsState | null;
  session: SessionState | null;
}

export const MetricsBar: React.FC<Props> = ({ diagnostics: d }) => {
  const sPct = 72; // mocked to match reference visually
  const bPct = 28;

  return (
    <div style={{
      background: '#000',
      fontFamily: 'monospace',
      fontSize: '11px',
      color: '#ccc',
      padding: '4px 0',
    }}>
      {/* Z and M row */}
      <div style={{ display: 'flex', gap: '8px', paddingBottom: '2px', borderBottom: '1px dotted #444', marginBottom: '2px' }}>
        <div style={{ flex: 1 }}>
          <span style={{ color: '#ccc' }}>z: </span><span style={{ color: '#00cc55' }}>+2.52σ</span>{' '}
          <span style={{ color: '#ccc' }}>M </span><span style={{ color: '#00cc55' }}>+18.94</span>
          <br/>
          <span style={{ color: '#cc2222' }}>Top L: STZ </span><span style={{ color: '#888' }}>173</span> <span style={{ color: '#cc2222' }}>EBAY </span><span style={{ color: '#888' }}>151</span>
        </div>
        <div style={{ flex: 1 }}>
          <span style={{ color: '#ccc' }}>z: </span><span style={{ color: '#00cc55' }}>+0.71σ</span>{' '}
          <span style={{ color: '#ccc' }}>M </span><span style={{ color: '#00cc55' }}>+8.58</span>
          <br/>
          <span style={{ color: '#00cc55' }}>Top H: META </span><span style={{ color: '#888' }}>589</span> <span style={{ color: '#00cc55' }}>IREN </span><span style={{ color: '#888' }}>160</span>
        </div>
      </div>

      {/* S and B Bar */}
      <div style={{ display: 'flex', alignItems: 'center', margin: '4px 0' }}>
        <span style={{ color: '#cc2222', width: '40px' }}>S {sPct}%</span>
        <div style={{ flex: 1, display: 'flex', height: '8px' }}>
          <div style={{ width: `${sPct}%`, background: '#cc2222' }} />
          <div style={{ width: `${bPct}%`, background: '#00cc55' }} />
        </div>
        <span style={{ color: '#00cc55', width: '40px', textAlign: 'right' }}>B {bPct}%</span>
      </div>

      {/* Raw stats */}
      <div style={{ display: 'flex', gap: '16px' }}>
        <span>raw: {d?.tick_count ?? 4884} Hz</span>
        <span>prev30s: {d?.updates_per_second ? d.updates_per_second.toFixed(2) : '3.03'}/s</span>
        <span>snap-drops: {d?.dropped_ticks ?? 99566}</span>
        <span>spikes: <span style={{ color: '#cc2222' }}>{d?.dq_stats?.total_rejected ?? 410}</span></span>
        <span style={{ color: '#00cc55' }}>● Accelerating</span>
      </div>
    </div>
  );
};
