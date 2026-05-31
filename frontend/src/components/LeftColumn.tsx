import React, { useRef, useEffect, useState } from 'react';
import type { LogEvent } from '../types/market';

interface Props {
  events: LogEvent[];
}

export const LeftColumn: React.FC<Props> = ({ events }) => {
  const bottomRef = useRef<HTMLDivElement>(null);
  const [showDebug, setShowDebug] = useState(false);

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'instant' });
    }
  }, [events, showDebug]);

  const formatTime = (ts: number) => {
    const d = new Date(ts * 1000);
    return d.toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }) + ' [EST]';
  };

  const filteredEvents = showDebug ? events : events.filter(e => e.level !== 'DEBUG');

  return (
    <div style={{
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      background: '#000',
      fontFamily: '"Consolas", "Courier New", monospace',
      fontSize: '11px',
      lineHeight: '1.2',
      color: '#b3b3b3',
    }}>
      {/* Fake Terminal Prompt Header */}
      <div style={{ padding: '2px', borderBottom: '1px solid #222', flexShrink: 0, display: 'flex', justifyContent: 'space-between' }}>
        <div>
          <div>ald2020 HighlowTicker % python -m algos.al</div>
          <div>EGY: algo_spy</div>
          <div>{formatTime(Date.now() / 1000)} Console Output</div>
        </div>
        <div>
          <label style={{ cursor: 'pointer', color: '#666' }}>
            <input 
              type="checkbox" 
              checked={showDebug} 
              onChange={e => setShowDebug(e.target.checked)} 
              style={{ accentColor: '#444' }}
            />
            debug logs
          </label>
        </div>
      </div>

      {/* Logs */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '2px' }}>
        {filteredEvents.map((evt, i) => {
          let color = '#b3b3b3';
          if (evt.event_type.includes('SIGNAL_LONG') || evt.message.includes('OPEN LONG') || evt.message.includes('CLOSE SHORT')) {
            color = '#00cc55';
          } else if (evt.event_type.includes('SIGNAL_SHORT') || evt.message.includes('OPEN SHORT') || evt.message.includes('CLOSE LONG')) {
            color = '#cc2222';
          } else if (evt.event_type.includes('REGIME_CHANGE')) {
            color = '#ffcc00';
          } else if (evt.event_type.includes('WARNING') || evt.event_type.includes('ERROR') || evt.event_type.includes('KILL_SWITCH')) {
            color = '#ff6600';
          } else if (evt.event_type.includes('START') || evt.event_type.includes('CONNECTED')) {
            color = '#3399ff';
          } else if (evt.level === 'DEBUG') {
            color = '#555555';
          }

          const countStr = evt.count > 1 ? ` (x${evt.count})` : '';

          return (
            <div key={i} style={{ whiteSpace: 'nowrap' }}>
              <span style={{ color: '#ffffff' }}>{formatTime(evt.timestamp)}</span>
              {' '}
              <span style={{ color: '#666' }}>[{evt.level || 'INFO'}]</span>
              {' '}
              <span style={{ color }}>{evt.message}{countStr}</span>
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>
    </div>
  );
};
