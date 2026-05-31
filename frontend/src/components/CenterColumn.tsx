import React from 'react';
import type { DashboardState } from '../hooks/useDashboardState';
import type { WSStatus } from '../hooks/useMarketSocket';

interface Props {
  state: DashboardState;
  wsStatus: WSStatus;
}

const WS_COLORS: Record<WSStatus, string> = {
  connected: '#00cc55',
  connecting: '#ffaa00',
  reconnecting: '#ff6600',
  disconnected: '#cc2222',
};

const REGIME_COLORS: Record<string, string> = {
  BULLISH: '#00cc55',
  BEARISH: '#cc2222',
  CHOPPY: '#ffcc00',
  NEUTRAL: '#888888',
  HIGH_VOL_UNSTABLE: '#ffaa00',
  LOW_LIQUIDITY: '#444444',
};

const WINDOWS = [
  { key: '1200', label: '20m' },
  { key: '300', label: '5m' },
  { key: '60', label: '1m' },
  { key: '30', label: '30s' },
];

export const CenterColumn: React.FC<Props> = ({ state, wsStatus }) => {
  const now = new Date();
  const timeStr = now.toLocaleTimeString('en-US', { hour12: true, hour: 'numeric', minute: '2-digit', second: '2-digit' });

  const spy = state.index_prices.find(i => i.symbol === 'SPY');
  const qqq = state.index_prices.find(i => i.symbol === 'QQQ');
  const iwm = state.index_prices.find(i => i.symbol === 'IWM');

  const breadth = state.breadth;
  const diag = state.diagnostics;
  const ss = state.session_state;
  const burstActive = diag?.burst_active ?? false;
  const regimeStr = state.regime?.regime ?? 'UNKNOWN';
  const regimeColor = REGIME_COLORS[regimeStr] ?? '#fff';

  const isStale = (Date.now() - state.lastUpdateTs) > 5000;
  const tickAgeMs = ss?.last_tick_ts ? Math.floor((Date.now() / 1000 - ss.last_tick_ts) * 1000) : 0;
  const universeName = ss?.universe_name ?? 'MVP_100';

  let unifiedStatus = 'DISCONNECTED';
  let unifiedColor = '#cc2222';
  
  if (wsStatus === 'connected') {
    if (isStale) {
      unifiedStatus = 'STALE DATA';
      unifiedColor = '#ff0000';
    } else if (!ss?.running) {
      unifiedStatus = 'PAUSED';
      unifiedColor = '#ffaa00';
    } else if (ss?.mode === 'replay') {
      unifiedStatus = 'REPLAY';
      unifiedColor = '#3399ff';
    } else {
      unifiedStatus = 'LIVE';
      unifiedColor = '#00cc55';
    }
  } else if (wsStatus === 'connecting' || wsStatus === 'reconnecting') {
    unifiedStatus = wsStatus.toUpperCase();
    unifiedColor = '#ffaa00';
  }

  // Render Top Header
  const renderHeader = () => (
    <div style={{ flexShrink: 0, paddingBottom: '4px', borderBottom: '1px solid #444', marginBottom: '4px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#fff' }}>© 2026 BreadthFlow Engine</span>
        <span style={{ fontSize: '13px', color: '#666' }}>{timeStr}</span>
        <div style={{ display: 'flex', gap: '8px', color: '#555' }}>
          <span>Universe: <span style={{color: '#fff'}}>{universeName}</span></span>
          <span style={{ fontWeight: 'bold', color: unifiedColor, animation: isStale ? 'blink 1s linear infinite' : 'none' }}>
            {unifiedStatus} {wsStatus === 'connected' && <span style={{color: '#555'}}>[{tickAgeMs}ms]</span>}
          </span>
        </div>
      </div>
      <div style={{ display: 'flex', justifyContent: 'center', gap: '24px', paddingTop: '4px' }}>
        {[spy, qqq, iwm].map((idx) => {
          if (!idx) return null;
          const color = idx.pct_change >= 0 ? '#00cc55' : '#cc2222';
          return (
            <div key={idx.symbol} style={{ fontSize: '13px', fontWeight: 'bold', color }}>
              {idx.symbol} ${idx.price.toFixed(2)} ({idx.pct_change >= 0 ? '+' : ''}{idx.pct_change.toFixed(2)}%)
            </div>
          );
        })}
      </div>
      <style>{`
        @keyframes blink { 50% { opacity: 0; } }
      `}</style>
    </div>
  );

  // Render Rate Panel
  const renderRatePanel = () => (
    <fieldset style={{ border: '1px solid #555', borderRadius: '2px', padding: '0 8px 8px 8px', margin: '0 0 8px 0' }}>
      <legend style={{ color: '#fff', fontSize: '12px', marginLeft: '8px', padding: '0 4px' }}>rate / pressure</legend>
      <div style={{ display: 'flex', justifyContent: 'center', gap: '30px', marginBottom: '4px', color: '#b3b3b3' }}>
        <span>Lows</span>
        <span>Highs</span>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        {WINDOWS.map(({ key, label }) => {
          const w = breadth?.windows?.[key];
          const highs = w?.highs_count ?? 0;
          const lows = w?.lows_count ?? 0;
          const maxVal = Math.max(10, highs + lows);
          const hPct = Math.min((highs / maxVal) * 50, 48);
          const lPct = Math.min((lows / maxVal) * 50, 48);
          const ratio = w?.hl_ratio ?? 1;
          const pres = w?.pressure_score ?? 0;

          return (
            <div key={key} style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '16px' }}>
              <div style={{ flex: 1, color: '#b3b3b3', textAlign: 'left', display: 'flex', justifyContent: 'space-between' }}>
                <span>{lows > 0 ? lows : ''}</span>
                <span style={{color: '#666', fontSize: '10px', paddingRight: '4px'}}>r:{ratio.toFixed(1)}</span>
              </div>
              
              <div style={{ width: '35%', display: 'flex', justifyContent: 'flex-end', height: '100%' }}>
                <div style={{ width: `${lPct * 2}%`, background: '#cc2222' }} />
              </div>

              <div style={{ width: '40px', textAlign: 'center', color: '#888' }}>{label}</div>

              <div style={{ width: '35%', display: 'flex', justifyContent: 'flex-start', height: '100%' }}>
                <div style={{ width: `${hPct * 2}%`, background: '#00cc55' }} />
              </div>

              <div style={{ flex: 1, color: '#b3b3b3', textAlign: 'right', display: 'flex', justifyContent: 'space-between' }}>
                <span style={{color: pres >= 0 ? '#00cc55' : '#cc2222', fontSize: '10px', paddingLeft: '4px'}}>p:{pres >= 0 ? '+':''}{pres.toFixed(0)}</span>
                <span>{highs > 0 ? highs : ''}</span>
              </div>
            </div>
          );
        })}
      </div>
    </fieldset>
  );

  const formatHitTime = (ts: number) => {
    const d = new Date(ts * 1000);
    return d.toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  // Render Tables
  const renderTables = () => (
    <div style={{ display: 'flex', gap: '8px', flex: 1, minHeight: 0 }}>
      {/* Lows */}
      <fieldset style={{ border: '1px solid #cc2222', borderRadius: '2px', padding: '0 4px', flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
        <legend style={{ color: '#cc2222', marginLeft: '8px', padding: '0 4px', cursor: 'help' }} title="Symbols making new session lows. A symbol can have a positive daily % change but still make a new intraday low after a pullback.">Session new lows</legend>
        <div style={{ display: 'grid', gridTemplateColumns: '40px 30px 45px 45px 50px', color: '#b3b3b3', paddingBottom: '2px', borderBottom: '1px dotted #444', marginBottom: '2px', fontSize: '10px' }}>
          <span>Sym</span><span style={{ textAlign: 'right' }}>Cnt</span><span style={{ textAlign: 'right' }}>Px</span><span style={{ textAlign: 'right' }}>%Chg</span><span style={{ textAlign: 'right' }}>Time</span>
        </div>
        <div style={{ flex: 1, overflowY: 'auto' }}>
          {state.top_lows.map(row => (
            <div key={row.symbol} style={{ display: 'grid', gridTemplateColumns: '40px 30px 45px 45px 50px', color: row.pct_change >= 0 ? '#00cc55' : '#cc2222', padding: '1px 0', fontSize: '11px' }}>
              <span>{row.pct_change >= 0 ? '▲' : '▼'}{row.symbol}</span>
              <span style={{ textAlign: 'right', color: '#b3b3b3' }}>{row.count}</span>
              <span style={{ textAlign: 'right', color: '#b3b3b3' }}>{row.price.toFixed(2)}</span>
              <span style={{ textAlign: 'right' }}>{row.pct_change >= 0 ? '+' : ''}{row.pct_change.toFixed(2)}%</span>
              <span style={{ textAlign: 'right', color: '#666' }}>{formatHitTime(row.last_ts)}</span>
            </div>
          ))}
        </div>
      </fieldset>

      {/* Highs */}
      <fieldset style={{ border: '1px solid #00cc55', borderRadius: '2px', padding: '0 4px', flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
        <legend style={{ color: '#00cc55', marginLeft: '8px', padding: '0 4px', cursor: 'help' }} title="Symbols making new session highs. A symbol can have a negative daily % change but still make a new intraday high after a bounce.">
          Session new highs {burstActive && <span style={{ color: '#ffcc00' }}>[BURST]</span>}
        </legend>
        <div style={{ display: 'grid', gridTemplateColumns: '40px 30px 45px 45px 50px', color: '#b3b3b3', paddingBottom: '2px', borderBottom: '1px dotted #444', marginBottom: '2px', fontSize: '10px' }}>
          <span>Sym</span><span style={{ textAlign: 'right' }}>Cnt</span><span style={{ textAlign: 'right' }}>Px</span><span style={{ textAlign: 'right' }}>%Chg</span><span style={{ textAlign: 'right' }}>Time</span>
        </div>
        <div style={{ flex: 1, overflowY: 'auto' }}>
          {state.top_highs.map(row => {
            const isRecent = Date.now() / 1000 - row.last_ts < 2;
            const fg = isRecent ? '#000' : (row.pct_change >= 0 ? '#00cc55' : '#cc2222');
            const bg = isRecent ? '#ffcc00' : 'transparent';
            return (
              <div key={row.symbol} style={{ display: 'grid', gridTemplateColumns: '40px 30px 45px 45px 50px', color: fg, background: bg, padding: '1px 0', fontSize: '11px' }}>
                <span>{row.pct_change >= 0 ? '▲' : '▼'}{row.symbol}</span>
                <span style={{ textAlign: 'right', color: isRecent ? '#000' : '#b3b3b3' }}>{row.count}</span>
                <span style={{ textAlign: 'right', color: isRecent ? '#000' : '#b3b3b3' }}>{row.price.toFixed(2)}</span>
                <span style={{ textAlign: 'right' }}>{row.pct_change >= 0 ? '+' : ''}{row.pct_change.toFixed(2)}%</span>
                <span style={{ textAlign: 'right', color: isRecent ? '#000' : '#666' }}>{formatHitTime(row.last_ts)}</span>
              </div>
            );
          })}
        </div>
      </fieldset>
    </div>
  );

  // Render Bottom Stats
  const renderStats = () => {
    const pres1m = diag?.pressure_1m ?? 0;
    const pColor = pres1m >= 0 ? '#00cc55' : '#cc2222';
    
    // Convert 1m pressure (-100 to 100) to an S/B percentage for the bar
    const bPct = Math.max(0, Math.min(100, 50 + (pres1m / 2)));
    const sPct = 100 - bPct;

    return (
      <div style={{ flexShrink: 0, marginTop: '8px' }}>
        <div style={{ display: 'flex', borderBottom: '1px solid #444', paddingBottom: '4px', marginBottom: '4px' }}>
          <div style={{ flex: 1 }}>
            <div><span style={{ color: '#b3b3b3' }}>REGIME: </span><span style={{ color: regimeColor, fontWeight: 'bold' }}>{regimeStr}</span></div>
            <div><span style={{ color: '#b3b3b3' }}>Latency: </span><span style={{ color: '#00cc55' }}>2ms</span></div>
          </div>
          <div style={{ flex: 1 }}>
            <div><span style={{ color: '#b3b3b3' }}>P-Score: </span><span style={{ color: pColor }}>{pres1m >= 0 ? '+':''}{pres1m.toFixed(1)}</span></div>
            <div><span style={{ color: '#b3b3b3' }}>Status: </span><span style={{ color: ss?.running ? '#00cc55' : '#cc2222' }}>{ss?.running ? 'LIVE' : 'PAUSED'}</span></div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', marginBottom: '4px' }}>
          <span style={{ color: '#cc2222', width: '45px' }}>S {sPct.toFixed(0)}%</span>
          <div style={{ flex: 1, display: 'flex', height: '10px' }}>
            <div style={{ width: `${sPct}%`, background: '#cc2222', transition: 'width 0.3s' }} />
            <div style={{ width: `${bPct}%`, background: '#00cc55', transition: 'width 0.3s' }} />
          </div>
          <span style={{ color: '#00cc55', width: '45px', textAlign: 'right' }}>B {bPct.toFixed(0)}%</span>
        </div>

        <div style={{ display: 'flex', gap: '16px', color: '#b3b3b3' }}>
          <span>raw: {diag?.tick_count ?? 0} Hz</span>
          <span>prev30s: {diag?.updates_per_second ? diag.updates_per_second.toFixed(2) : '0.00'}/s</span>
          <span>drops: {diag?.dropped_ticks ?? 0}</span>
          <span>spikes: <span style={{ color: '#cc2222' }}>{diag?.dq_stats?.total_rejected ?? 0}</span></span>
          {burstActive && <span style={{ color: '#ffcc00' }}>● Bursting</span>}
        </div>
      </div>
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', paddingTop: '2px' }}>
      {renderHeader()}
      {/* Ticker Row */}
      <div style={{ color: '#b3b3b3', marginBottom: '4px', whiteSpace: 'nowrap', overflow: 'hidden' }}>
        Top Mvmt: 
        {state.top_highs.slice(0, 3).map(h => <span key={h.symbol}> <span style={{color: '#00cc55'}}>{h.symbol}</span> {h.count}</span>)}
        {' | '}
        {state.top_lows.slice(0, 3).map(l => <span key={l.symbol}> <span style={{color: '#cc2222'}}>{l.symbol}</span> {l.count}</span>)}
      </div>
      {renderRatePanel()}
      {renderTables()}
      {renderStats()}
    </div>
  );
};
