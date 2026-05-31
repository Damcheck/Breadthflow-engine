import React from 'react';

interface Props {
  send: (cmd: object) => void;
  running: boolean;
  paperTrading: boolean;
  speed: number;
  mode: string;
}

export const Footer: React.FC<Props> = ({ send, running, paperTrading, speed, mode }) => {
  return (
    <div style={{
      display: 'flex',
      justifyContent: 'space-between',
      padding: '4px 8px',
      background: '#0a0a0a',
      color: '#b3b3b3',
      fontSize: '11px',
      fontFamily: '"Consolas", "Courier New", monospace',
      borderTop: '1px solid #333',
      flexShrink: 0,
    }}>
      <div style={{ display: 'flex', gap: '16px' }}>
        <button onClick={() => send({ type: running ? 'stop' : 'start' })} style={{...btnStyle, color: running ? '#ffaa00' : '#00cc55'}}>
          {running ? 'p: Pause' : 's: Start'}
        </button>
        <button onClick={() => send({ type: 'reset' })} style={btnStyle}>r: Reset Session</button>
        <button onClick={() => send({ type: 'toggle_paper_trading' })} style={{...btnStyle, color: paperTrading ? '#00cc55' : '#888'}}>
          t: Paper [{paperTrading ? 'ON' : 'OFF'}]
        </button>
        <button onClick={() => send({ type: 'set_speed', payload: { speed: speed >= 10 ? 1 : speed === 1 ? 5 : 10 } })} style={{...btnStyle, color: '#3399ff'}}>
          v: Speed [{speed}x]
        </button>
        <button onClick={() => send({ type: 'set_mode', payload: { mode: mode === 'mock' ? 'replay' : 'mock' } })} style={{...btnStyle, color: '#ff6600'}}>
          m: Mode [{mode === 'replay' ? 'REPLAY' : 'MOCK'}]
        </button>
        <button onClick={() => send({ type: 'reset_pnl' })} style={btnStyle}>$: Reset P&L</button>
        <button onClick={() => send({ type: 'export_trades' })} style={btnStyle}>c: Export CSV</button>
        <button onClick={() => send({ type: 'export_logs' })} style={btnStyle}>l: Export Logs</button>
      </div>
      <div>
        Licensed (v1)
      </div>
    </div>
  );
};

const btnStyle: React.CSSProperties = {
  background: 'transparent',
  border: 'none',
  color: '#b3b3b3',
  fontFamily: 'inherit',
  fontSize: 'inherit',
  cursor: 'pointer',
  padding: 0,
};
