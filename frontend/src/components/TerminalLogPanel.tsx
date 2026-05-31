import React, { useRef, useEffect } from 'react';
import type { LogEvent } from '../types/market';

interface Props {
  events: LogEvent[];
}

export const TerminalLogPanel: React.FC<Props> = ({ events }) => {
  const bottomRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Always auto-scroll to bottom for terminal feel
  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'instant' });
    }
  }, [events]);

  const formatTime = (ts: number) => {
    const d = new Date(ts * 1000);
    return d.toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }) + ' EDT';
  };

  return (
    <div
      ref={containerRef}
      style={{
        height: '100%',
        background: '#000',
        overflowY: 'auto',
        fontFamily: 'monospace',
        fontSize: '11px',
        lineHeight: '1.2',
        padding: '2px',
      }}
    >
      {events.map((evt, i) => {
        let color = '#ccc';
        if (evt.message.includes('OPEN LONG') || evt.message.includes('CLOSE SHORT')) color = '#00cc77';
        if (evt.message.includes('OPEN SHORT') || evt.message.includes('CLOSE LONG')) color = '#ff3333';
        if (evt.message.includes('connecting') || evt.message.includes('disconnect')) color = '#aaa';

        return (
          <div key={i} style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            <span style={{ color: '#fff' }}>{formatTime(evt.timestamp)}</span>
            <span style={{ color: '#fff' }}>] </span>
            <span style={{ color }}>{evt.message}</span>
          </div>
        );
      })}
      <div ref={bottomRef} />
    </div>
  );
};
