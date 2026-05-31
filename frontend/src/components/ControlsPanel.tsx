import React from 'react';

interface Props {
  running: boolean;
  speed: number;
  paperTrading: boolean;
  onSend: (cmd: object) => void;
}

const Btn: React.FC<{
  label: string;
  onClick: () => void;
  color?: string;
  active?: boolean;
}> = ({ label, onClick, color, active }) => (
  <button
    onClick={onClick}
    style={{
      padding: '3px 8px',
      fontSize: '9px',
      fontFamily: 'monospace',
      fontWeight: 700,
      letterSpacing: '0.06em',
      background: active ? `${color ?? '#00cc77'}22` : '#0a0a10',
      color: active ? (color ?? '#00cc77') : '#555',
      border: `1px solid ${active ? (color ?? '#00cc77') + '55' : '#1a1a22'}`,
      borderRadius: '2px',
      cursor: 'pointer',
      transition: 'all 0.15s ease',
    }}
    onMouseEnter={e => {
      (e.target as HTMLButtonElement).style.borderColor = (color ?? '#00cc77') + '88';
      (e.target as HTMLButtonElement).style.color = color ?? '#00cc77';
    }}
    onMouseLeave={e => {
      (e.target as HTMLButtonElement).style.borderColor = active ? (color ?? '#00cc77') + '55' : '#1a1a22';
      (e.target as HTMLButtonElement).style.color = active ? (color ?? '#00cc77') : '#555';
    }}
  >
    {label}
  </button>
);

const speeds = [0.5, 1, 2, 5, 10];

export const ControlsPanel: React.FC<Props> = ({ running, speed, paperTrading, onSend }) => {
  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      gap: '6px',
      padding: '4px 8px',
      background: '#050508',
      borderBottom: '1px solid #111',
      flexWrap: 'wrap',
      flexShrink: 0,
    }}>
      <span style={{ fontSize: '8px', color: '#333', fontFamily: 'monospace', letterSpacing: '0.06em' }}>
        CONTROLS:
      </span>

      <Btn
        label={running ? '⏸ PAUSE' : '▶ START'}
        color={running ? '#ffaa00' : '#00cc77'}
        active={running}
        onClick={() => onSend({ type: running ? 'stop' : 'start' })}
      />

      <Btn label="↺ RESET" color="#ff6600" onClick={() => onSend({ type: 'reset' })} />
      <Btn label="$ RESET P&L" color="#ff6600" onClick={() => onSend({ type: 'reset_pnl' })} />

      <Btn
        label={`PAPER: ${paperTrading ? 'ON' : 'OFF'}`}
        color={paperTrading ? '#00cc77' : '#666'}
        active={paperTrading}
        onClick={() => onSend({ type: 'toggle_paper_trading' })}
      />

      {/* Speed selector */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '3px', marginLeft: '4px' }}>
        <span style={{ fontSize: '8px', color: '#333', fontFamily: 'monospace' }}>SPEED:</span>
        {speeds.map(s => (
          <Btn
            key={s}
            label={`${s}x`}
            active={speed === s}
            color="#00ccff"
            onClick={() => onSend({ type: 'set_speed', payload: { speed: s } })}
          />
        ))}
      </div>

      <div style={{ marginLeft: 'auto', display: 'flex', gap: '6px' }}>
        <Btn label="⇩ TRADES CSV" color="#888" onClick={() => onSend({ type: 'export_trades' })} />
        <Btn label="⇩ LOGS TXT" color="#888" onClick={() => onSend({ type: 'export_logs' })} />
      </div>
    </div>
  );
};
