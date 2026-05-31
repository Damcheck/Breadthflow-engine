import React, { useState, useCallback } from 'react';
import { useDashboardState } from './hooks/useDashboardState';
import { useMarketSocket } from './hooks/useMarketSocket';
import { LeftColumn } from './components/LeftColumn';
import { CenterColumn } from './components/CenterColumn';
import { RightColumn } from './components/RightColumn';
import { Footer } from './components/Footer';
import { ResearchPanel } from './components/ResearchPanel';

type AppView = 'terminal' | 'research';

export default function App() {
  const { state, onMessage } = useDashboardState();
  const [view, setView] = useState<AppView>('terminal');
  const [replays, setReplays] = useState<any[]>([]);

  // Single WebSocket — routes replay_list messages to local state, all others to dashboard
  const handleMessage = useCallback((data: any) => {
    if (data?.type === 'replay_list') {
      setReplays(data.replays || []);
    } else {
      onMessage(data);
    }
  }, [onMessage]);

  const { status, send } = useMarketSocket(handleMessage);

  const ss = state.session_state;
  const mode = ss?.mode ?? 'mock';
  const running = ss?.running ?? false;

  const engineStatusLabel = () => {
    if (!running) return 'PAUSED';
    if (mode === 'replay') return 'REPLAY';
    return 'MOCK LIVE';
  };

  const statusColor = () => {
    const s = engineStatusLabel();
    if (s === 'MOCK LIVE') return '#00ff94';
    if (s === 'REPLAY') return '#4d9fff';
    return '#ffb800';
  };

  return (
    <div style={{
      display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw',
      background: '#050508', color: '#b3b3b3', overflow: 'hidden',
      fontFamily: '"Consolas", "Courier New", monospace', fontSize: '12px',
    }}>
      {/* View switcher bar */}
      <div style={{
        display: 'flex', alignItems: 'center', background: '#0a0a10',
        borderBottom: '1px solid #1e1e30', padding: '0 12px', height: 32, flexShrink: 0, gap: 4,
      }}>
        {/* Engine status badge */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginRight: 12 }}>
          <div style={{
            width: 7, height: 7, borderRadius: '50%',
            background: statusColor(), boxShadow: `0 0 6px ${statusColor()}`,
          }} />
          <span style={{ color: statusColor(), fontSize: 10, fontWeight: 700, letterSpacing: '0.1em' }}>
            {engineStatusLabel()}
          </span>
        </div>

        {/* Tab buttons */}
        {(['terminal', 'research'] as AppView[]).map(v => (
          <button key={v} onClick={() => setView(v)} style={{
            background: view === v ? (v === 'terminal' ? '#00ff9420' : '#a855f720') : 'transparent',
            color: view === v ? (v === 'terminal' ? '#00ff94' : '#a855f7') : '#505060',
            border: 'none', padding: '4px 14px', cursor: 'pointer', fontSize: 10,
            fontFamily: 'monospace', letterSpacing: '0.1em', textTransform: 'uppercase',
            borderBottom: view === v
              ? `2px solid ${v === 'terminal' ? '#00ff94' : '#a855f7'}`
              : '2px solid transparent',
          }}>
            {v === 'terminal' ? '⬡ TERMINAL' : '⬢ RESEARCH'}
          </button>
        ))}

        <div style={{ flex: 1 }} />
        <span style={{ color: '#303040', fontSize: 10 }}>BreadthFlow Engine v2.0</span>
      </div>

      {/* Main content */}
      {view === 'terminal' ? (
        <>
          <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '260px 1fr 300px', minHeight: 0 }}>
            <div style={{ borderRight: '1px solid #1e1e30', minHeight: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
              <LeftColumn events={state.log_events} />
            </div>
            <div style={{ minHeight: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column', padding: '0 8px' }}>
              <CenterColumn state={state} wsStatus={status} />
            </div>
            <div style={{ borderLeft: '1px solid #1e1e30', minHeight: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
              <RightColumn state={state} />
            </div>
          </div>
          <Footer
            send={send}
            running={ss?.running ?? false}
            paperTrading={ss?.paper_trading ?? true}
            speed={ss?.speed ?? 1}
            mode={mode}
          />
        </>
      ) : (
        <div style={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
          <ResearchPanel replays={replays} send={send} />
        </div>
      )}
    </div>
  );
}
