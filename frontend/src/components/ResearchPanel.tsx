import React, { useState, useCallback } from 'react';

interface ReplayManifest {
  replay_id: string;
  version: string;
  start_time: number;
  end_time: number;
  universe_size: number;
  primary_index: string;
  tick_count: number;
  file_path: string;
}

interface TradeRecord {
  signal_id: string;
  direction: string;
  entry_price: number;
  exit_price: number;
  realized_pnl: number;
  commission: number;
  slippage: number;
  hold_seconds: number;
  exit_reason: string;
}

interface Report {
  execution_profile: string;
  tick_count: number;
  metrics: {
    total_trades: number;
    win_rate: number;
    profit_factor: number;
    expectancy: number;
    max_drawdown_pct: number;
    sharpe_ratio: number;
    avg_win: number;
    avg_loss: number;
    avg_hold_time: number;
    total_commission: number;
    total_slippage: number;
    largest_win: number;
    largest_loss: number;
    consecutive_wins: number;
    consecutive_losses: number;
    equity_curve: number[];
  };
  overtrading_warnings: string[];
  pnl_by_regime: Record<string, { trades: number; pnl: number; win_rate: number }>;
  lead_lag_analysis: Record<string, { avg_excursion_pct: number; win_rate: number }>;
  trades: TradeRecord[];
}

interface SweepResult {
  params: Record<string, number>;
  metrics: { total_trades: number; expectancy: number; profit_factor: number; max_drawdown_pct: number; win_rate: number };
  is_overfitted: boolean;
  score: number;
}

const API_BASE = `http://${window.location.hostname}:8000`;

const R = {
  bg: '#050508',
  bg2: '#0a0a10',
  surface: '#0f0f18',
  border: '#1e1e30',
  borderBright: '#2e2e50',
  green: '#00ff94',
  red: '#ff3860',
  amber: '#ffb800',
  blue: '#4d9fff',
  purple: '#a855f7',
  text: '#c8c8d8',
  textDim: '#606070',
  textBright: '#ffffff',
};

const Tag = ({ children, color }: { children: React.ReactNode; color: string }) => (
  <span style={{
    background: `${color}20`, color, border: `1px solid ${color}40`,
    padding: '1px 8px', borderRadius: 3, fontSize: 10, fontWeight: 700,
    letterSpacing: '0.08em', textTransform: 'uppercase' as const
  }}>{children}</span>
);

const MetricCard = ({ label, value, sub, color }: { label: string; value: string | number; sub?: string; color?: string }) => (
  <div style={{
    background: R.surface, border: `1px solid ${R.border}`, borderRadius: 6,
    padding: '10px 14px', minWidth: 120,
  }}>
    <div style={{ color: R.textDim, fontSize: 10, letterSpacing: '0.1em', textTransform: 'uppercase', marginBottom: 4 }}>{label}</div>
    <div style={{ color: color || R.textBright, fontSize: 18, fontWeight: 700, fontFamily: 'monospace' }}>{value}</div>
    {sub && <div style={{ color: R.textDim, fontSize: 10, marginTop: 2 }}>{sub}</div>}
  </div>
);

function MiniEquityChart({ curve }: { curve: number[] }) {
  if (!curve || curve.length < 2) return null;
  const h = 80, w = 320, pad = 4;
  const min = Math.min(...curve), max = Math.max(...curve);
  const range = max - min || 1;
  const pts = curve.map((v, i) => {
    const x = pad + (i / (curve.length - 1)) * (w - pad * 2);
    const y = h - pad - ((v - min) / range) * (h - pad * 2);
    return `${x},${y}`;
  });
  const isUp = curve[curve.length - 1] >= curve[0];
  const lineColor = isUp ? R.green : R.red;
  return (
    <svg width={w} height={h} style={{ display: 'block', overflow: 'visible' }}>
      <polyline points={pts.join(' ')} fill="none" stroke={lineColor} strokeWidth={1.5} />
      <line x1={pad} x2={w - pad} y1={h - pad - ((curve[0] - min) / range) * (h - pad * 2)}
        y2={h - pad - ((curve[0] - min) / range) * (h - pad * 2)}
        stroke={R.borderBright} strokeWidth={0.5} strokeDasharray="3,3" />
    </svg>
  );
}

export function ResearchPanel({ replays, send }: {
  replays: ReplayManifest[];
  send: (cmd: object) => void;
}) {
  const [selectedReplay, setSelectedReplay] = useState('');
  const [profile, setProfile] = useState<'IDEAL' | 'REALISTIC' | 'STRESS'>('REALISTIC');
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<Report | null>(null);
  const [compareReports, setCompareReports] = useState<Record<string, Report>>({});
  const [runningCompare, setRunningCompare] = useState(false);
  const [sweepResults, setSweepResults] = useState<SweepResult[]>([]);
  const [sweepRunning, setSweepRunning] = useState(false);
  const [activeTab, setActiveTab] = useState<'overview' | 'trades' | 'leadlag' | 'sweep' | 'compare'>('overview');
  const [error, setError] = useState('');

  const runExperiment = useCallback(async (replayId: string, prof: string) => {
    setLoading(true); setError(''); setReport(null);
    try {
      const res = await fetch(`${API_BASE}/api/research/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ replay_id: replayId, profile: prof }),
      });
      const data = await res.json();
      if (data.error) { setError(data.error); return; }
      setReport(data);
    } catch (e: any) {
      setError(`Request failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }, []);

  const runComparison = useCallback(async () => {
    if (!selectedReplay) return;
    setRunningCompare(true); setError('');
    const results: Record<string, Report> = {};
    for (const prof of ['IDEAL', 'REALISTIC', 'STRESS']) {
      try {
        const res = await fetch(`${API_BASE}/api/research/run`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ replay_id: selectedReplay, profile: prof }),
        });
        const data = await res.json();
        if (!data.error) results[prof] = data;
      } catch {}
    }
    setCompareReports(results);
    setRunningCompare(false);
  }, [selectedReplay]);

  const runSweep = useCallback(async () => {
    if (!selectedReplay) return;
    setSweepRunning(true); setError('');
    try {
      const res = await fetch(`${API_BASE}/api/research/sweep`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          replay_id: selectedReplay,
          param_grid: {
            'signals.pressure_long_threshold': [40, 50, 60, 70],
            'signals.cooldown_seconds': [10, 20, 30],
          },
        }),
      });
      const data = await res.json();
      setSweepResults(data.results || []);
    } catch (e: any) {
      setError(`Sweep failed: ${e.message}`);
    } finally {
      setSweepRunning(false);
    }
  }, [selectedReplay]);

  const fmt = (v: number, d = 2) => (typeof v === 'number' ? v.toFixed(d) : '—');
  const fmtPct = (v: number) => `${(v * 100).toFixed(1)}%`;

  const tabStyle = (t: string) => ({
    padding: '6px 16px', cursor: 'pointer', fontSize: 11, letterSpacing: '0.08em',
    background: activeTab === t ? R.purple + '30' : 'transparent',
    color: activeTab === t ? R.purple : R.textDim,
    border: 'none', borderBottom: activeTab === t ? `2px solid ${R.purple}` : '2px solid transparent',
    fontFamily: 'monospace', textTransform: 'uppercase' as const
  });

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', background: R.bg, color: R.text, fontFamily: 'monospace' }}>
      {/* Header */}
      <div style={{ padding: '10px 16px', borderBottom: `1px solid ${R.border}`, display: 'flex', alignItems: 'center', gap: 12, flexShrink: 0 }}>
        <span style={{ color: R.purple, fontWeight: 700, fontSize: 13, letterSpacing: '0.1em' }}>⬡ RESEARCH ENGINE</span>
        <Tag color={R.purple}>TRUTH MODE</Tag>
        <div style={{ marginLeft: 'auto', display: 'flex', gap: 8, alignItems: 'center' }}>
          <button
            onClick={() => send({ type: 'start_recording' })}
            style={{ background: R.green + '20', color: R.green, border: `1px solid ${R.green}40`, padding: '4px 12px', cursor: 'pointer', fontSize: 10, fontFamily: 'monospace', borderRadius: 3 }}
          >⏺ RECORD</button>
          <button
            onClick={() => send({ type: 'stop_recording' })}
            style={{ background: R.red + '20', color: R.red, border: `1px solid ${R.red}40`, padding: '4px 12px', cursor: 'pointer', fontSize: 10, fontFamily: 'monospace', borderRadius: 3 }}
          >⏹ STOP</button>
          <button
            onClick={() => send({ type: 'list_replays' })}
            style={{ background: R.blue + '20', color: R.blue, border: `1px solid ${R.blue}40`, padding: '4px 12px', cursor: 'pointer', fontSize: 10, fontFamily: 'monospace', borderRadius: 3 }}
          >↺ REFRESH REPLAYS</button>
        </div>
      </div>

      {/* Controls bar */}
      <div style={{ padding: '10px 16px', borderBottom: `1px solid ${R.border}`, display: 'flex', gap: 12, alignItems: 'center', flexShrink: 0, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <label style={{ color: R.textDim, fontSize: 10 }}>REPLAY FILE</label>
          <select value={selectedReplay} onChange={e => setSelectedReplay(e.target.value)} style={{
            background: R.surface, color: R.textBright, border: `1px solid ${R.border}`, padding: '4px 8px',
            fontSize: 11, fontFamily: 'monospace', borderRadius: 3, minWidth: 220,
          }}>
            <option value="">-- select replay --</option>
            {replays.map(r => (
              <option key={r.replay_id} value={r.replay_id}>
                {r.replay_id.substring(0, 24)} | {r.tick_count} ticks | {r.primary_index}
              </option>
            ))}
          </select>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <label style={{ color: R.textDim, fontSize: 10 }}>EXECUTION PROFILE</label>
          <div style={{ display: 'flex', gap: 4 }}>
            {(['IDEAL', 'REALISTIC', 'STRESS'] as const).map(p => (
              <button key={p} onClick={() => setProfile(p)} style={{
                padding: '4px 10px', cursor: 'pointer', fontSize: 10, fontFamily: 'monospace', borderRadius: 3,
                background: profile === p ? (p === 'IDEAL' ? R.green + '30' : p === 'REALISTIC' ? R.blue + '30' : R.red + '30') : R.surface,
                color: profile === p ? (p === 'IDEAL' ? R.green : p === 'REALISTIC' ? R.blue : R.red) : R.textDim,
                border: `1px solid ${profile === p ? (p === 'IDEAL' ? R.green : p === 'REALISTIC' ? R.blue : R.red) : R.border}40`,
              }}>{p}</button>
            ))}
          </div>
        </div>

        <div style={{ display: 'flex', gap: 6, alignItems: 'flex-end' }}>
          <button
            disabled={!selectedReplay || loading}
            onClick={() => runExperiment(selectedReplay, profile)}
            style={{
              padding: '6px 18px', cursor: selectedReplay ? 'pointer' : 'not-allowed', fontSize: 11,
              fontFamily: 'monospace', borderRadius: 3, fontWeight: 700, letterSpacing: '0.08em',
              background: selectedReplay ? R.purple + '30' : R.surface,
              color: selectedReplay ? R.purple : R.textDim,
              border: `1px solid ${selectedReplay ? R.purple : R.border}`,
            }}
          >{loading ? '⟳ RUNNING...' : '▶ RUN EXPERIMENT'}</button>
          <button
            disabled={!selectedReplay || runningCompare}
            onClick={runComparison}
            style={{
              padding: '6px 14px', cursor: selectedReplay ? 'pointer' : 'not-allowed', fontSize: 11,
              fontFamily: 'monospace', borderRadius: 3,
              background: R.amber + '20', color: R.amber, border: `1px solid ${R.amber}40`,
            }}
          >{runningCompare ? '⟳ COMPARING...' : '≡ COMPARE PROFILES'}</button>
        </div>

        {error && <div style={{ color: R.red, fontSize: 11 }}>⚠ {error}</div>}
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: `1px solid ${R.border}`, flexShrink: 0 }}>
        {(['overview', 'trades', 'leadlag', 'sweep', 'compare'] as const).map(t => (
          <button key={t} style={tabStyle(t)} onClick={() => setActiveTab(t)}>{t}</button>
        ))}
      </div>

      {/* Tab content */}
      <div style={{ flex: 1, overflow: 'auto', padding: '12px 16px' }}>
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && report && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {/* Top metrics grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(130px, 1fr))', gap: 8 }}>
              <MetricCard label="Total Trades" value={report.metrics.total_trades} />
              <MetricCard label="Win Rate" value={fmtPct(report.metrics.win_rate)} color={report.metrics.win_rate > 0.5 ? R.green : R.red} />
              <MetricCard label="Expectancy" value={`$${fmt(report.metrics.expectancy)}`} color={report.metrics.expectancy > 0 ? R.green : R.red} />
              <MetricCard label="Profit Factor" value={fmt(report.metrics.profit_factor)} color={report.metrics.profit_factor > 1 ? R.green : R.red} />
              <MetricCard label="Max Drawdown" value={`${fmt(report.metrics.max_drawdown_pct)}%`} color={report.metrics.max_drawdown_pct > 10 ? R.red : R.amber} />
              <MetricCard label="Sharpe Ratio" value={fmt(report.metrics.sharpe_ratio)} color={report.metrics.sharpe_ratio > 0.5 ? R.green : R.red} />
              <MetricCard label="Avg Win" value={`$${fmt(report.metrics.avg_win)}`} color={R.green} />
              <MetricCard label="Avg Loss" value={`$${fmt(report.metrics.avg_loss)}`} color={R.red} />
              <MetricCard label="Avg Hold" value={`${fmt(report.metrics.avg_hold_time, 0)}s`} />
              <MetricCard label="Commission" value={`$${fmt(report.metrics.total_commission)}`} color={R.amber} sub="total paid" />
              <MetricCard label="Slippage" value={`$${fmt(report.metrics.total_slippage)}`} color={R.amber} sub="total cost" />
              <MetricCard label="Consec Wins" value={report.metrics.consecutive_wins} color={R.green} />
              <MetricCard label="Consec Loss" value={report.metrics.consecutive_losses} color={R.red} />
              <MetricCard label="Largest Win" value={`$${fmt(report.metrics.largest_win)}`} color={R.green} />
              <MetricCard label="Largest Loss" value={`$${fmt(report.metrics.largest_loss)}`} color={R.red} />
            </div>

            {/* Equity Curve */}
            <div style={{ background: R.surface, border: `1px solid ${R.border}`, borderRadius: 6, padding: 12 }}>
              <div style={{ color: R.textDim, fontSize: 10, letterSpacing: '0.1em', marginBottom: 8 }}>EQUITY CURVE</div>
              <MiniEquityChart curve={report.metrics.equity_curve} />
            </div>

            {/* Regime breakdown */}
            {Object.keys(report.pnl_by_regime).length > 0 && (
              <div style={{ background: R.surface, border: `1px solid ${R.border}`, borderRadius: 6, padding: 12 }}>
                <div style={{ color: R.textDim, fontSize: 10, letterSpacing: '0.1em', marginBottom: 8 }}>P&L BY REGIME</div>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11 }}>
                  <thead>
                    <tr style={{ color: R.textDim, borderBottom: `1px solid ${R.border}` }}>
                      {['Regime', 'Trades', 'P&L', 'Win Rate'].map(h => (
                        <th key={h} style={{ textAlign: 'left', padding: '4px 8px', fontWeight: 400 }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(report.pnl_by_regime).map(([reg, d]) => (
                      <tr key={reg} style={{ borderBottom: `1px solid ${R.border}20` }}>
                        <td style={{ padding: '4px 8px' }}><Tag color={reg === 'BULLISH' ? R.green : reg === 'BEARISH' ? R.red : R.amber}>{reg}</Tag></td>
                        <td style={{ padding: '4px 8px' }}>{d.trades}</td>
                        <td style={{ padding: '4px 8px', color: d.pnl >= 0 ? R.green : R.red }}>${fmt(d.pnl)}</td>
                        <td style={{ padding: '4px 8px', color: d.win_rate > 0.5 ? R.green : R.red }}>{fmtPct(d.win_rate)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Overtrading Warnings */}
            {report.overtrading_warnings.length > 0 && (
              <div style={{ background: R.amber + '12', border: `1px solid ${R.amber}40`, borderRadius: 6, padding: 12 }}>
                <div style={{ color: R.amber, fontSize: 10, letterSpacing: '0.1em', marginBottom: 6 }}>⚠ OVERTRADING WARNINGS</div>
                {report.overtrading_warnings.map((w, i) => (
                  <div key={i} style={{ color: R.amber, fontSize: 11, marginBottom: 4 }}>• {w}</div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TRADES TAB */}
        {activeTab === 'trades' && report && (
          <div>
            <div style={{ color: R.textDim, fontSize: 10, marginBottom: 8 }}>{report.trades.length} CLOSED TRADES</div>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11 }}>
              <thead>
                <tr style={{ color: R.textDim, borderBottom: `1px solid ${R.border}` }}>
                  {['Dir', 'Entry', 'Exit', 'P&L', 'Commission', 'Slippage', 'Hold', 'Exit Reason'].map(h => (
                    <th key={h} style={{ textAlign: 'left', padding: '4px 8px', fontWeight: 400 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {report.trades.map((t, i) => (
                  <tr key={i} style={{ borderBottom: `1px solid ${R.border}20` }}>
                    <td style={{ padding: '4px 8px' }}>
                      <Tag color={t.direction === 'LONG' ? R.green : R.red}>{t.direction}</Tag>
                    </td>
                    <td style={{ padding: '4px 8px', fontFamily: 'monospace' }}>${fmt(t.entry_price)}</td>
                    <td style={{ padding: '4px 8px', fontFamily: 'monospace' }}>${fmt(t.exit_price)}</td>
                    <td style={{ padding: '4px 8px', color: t.realized_pnl >= 0 ? R.green : R.red, fontFamily: 'monospace' }}>
                      {t.realized_pnl >= 0 ? '+' : ''}${fmt(t.realized_pnl)}
                    </td>
                    <td style={{ padding: '4px 8px', color: R.amber }}>${fmt(t.commission)}</td>
                    <td style={{ padding: '4px 8px', color: R.amber }}>${fmt(t.slippage)}</td>
                    <td style={{ padding: '4px 8px' }}>{fmt(t.hold_seconds, 0)}s</td>
                    <td style={{ padding: '4px 8px', color: R.textDim }}>{t.exit_reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* LEAD/LAG TAB */}
        {activeTab === 'leadlag' && report && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ background: R.surface, border: `1px solid ${R.border}`, borderRadius: 6, padding: 12 }}>
              <div style={{ color: R.textDim, fontSize: 10, letterSpacing: '0.1em', marginBottom: 4 }}>
                DOES BREADTH LEAD PRICE OR LAG PRICE?
              </div>
              <div style={{ color: R.textDim, fontSize: 11, marginBottom: 12 }}>
                Avg favorable excursion after signal, by time horizon.
                Positive = signal fires before favorable move. Negative = signal fires after move already happened.
              </div>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                <thead>
                  <tr style={{ color: R.textDim, borderBottom: `1px solid ${R.border}` }}>
                    {['Horizon', 'Avg Excursion', 'Directional Win Rate', 'Signal Quality'].map(h => (
                      <th key={h} style={{ textAlign: 'left', padding: '6px 10px', fontWeight: 400 }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(report.lead_lag_analysis).map(([hz, d]) => {
                    const quality = d.win_rate > 0.55 ? '✓ PREDICTIVE' : d.win_rate < 0.45 ? '✗ LAGGING' : '~ NEUTRAL';
                    const qualColor = d.win_rate > 0.55 ? R.green : d.win_rate < 0.45 ? R.red : R.amber;
                    return (
                      <tr key={hz} style={{ borderBottom: `1px solid ${R.border}20` }}>
                        <td style={{ padding: '6px 10px', fontWeight: 700 }}>{hz}</td>
                        <td style={{ padding: '6px 10px', color: d.avg_excursion_pct >= 0 ? R.green : R.red, fontFamily: 'monospace' }}>
                          {d.avg_excursion_pct >= 0 ? '+' : ''}{d.avg_excursion_pct.toFixed(3)}%
                        </td>
                        <td style={{ padding: '6px 10px', color: d.win_rate > 0.5 ? R.green : R.red }}>
                          {fmtPct(d.win_rate)}
                        </td>
                        <td style={{ padding: '6px 10px', color: qualColor, fontWeight: 700 }}>{quality}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* SWEEP TAB */}
        {activeTab === 'sweep' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <button
                disabled={!selectedReplay || sweepRunning}
                onClick={runSweep}
                style={{
                  padding: '6px 18px', cursor: selectedReplay ? 'pointer' : 'not-allowed', fontSize: 11,
                  fontFamily: 'monospace', borderRadius: 3, fontWeight: 700,
                  background: R.blue + '30', color: R.blue, border: `1px solid ${R.blue}`,
                }}
              >{sweepRunning ? '⟳ SWEEPING...' : '▶ RUN PARAMETER SWEEP'}</button>
              <span style={{ color: R.textDim, fontSize: 10 }}>Tests: pressure_threshold × cooldown_seconds (12 combinations)</span>
            </div>

            {sweepResults.length > 0 && (
              <div>
                <div style={{ color: R.textDim, fontSize: 10, marginBottom: 8 }}>RESULTS — sorted by Expectancy ↓ (overfitted results flagged)</div>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11 }}>
                  <thead>
                    <tr style={{ color: R.textDim, borderBottom: `1px solid ${R.border}` }}>
                      {['Rank', 'Params', 'Trades', 'Expectancy', 'Profit Factor', 'Drawdown', 'Win Rate', 'Status'].map(h => (
                        <th key={h} style={{ textAlign: 'left', padding: '4px 8px', fontWeight: 400 }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {sweepResults.map((r, i) => (
                      <tr key={i} style={{ borderBottom: `1px solid ${R.border}20`, opacity: r.is_overfitted ? 0.5 : 1 }}>
                        <td style={{ padding: '4px 8px', color: i === 0 && !r.is_overfitted ? R.green : R.textDim }}>#{i + 1}</td>
                        <td style={{ padding: '4px 8px', fontFamily: 'monospace', fontSize: 10 }}>
                          {Object.entries(r.params).map(([k, v]) => `${k.split('.').pop()}=${v}`).join(' ')}
                        </td>
                        <td style={{ padding: '4px 8px' }}>{r.metrics.total_trades}</td>
                        <td style={{ padding: '4px 8px', color: r.metrics.expectancy > 0 ? R.green : R.red }}>
                          ${fmt(r.metrics.expectancy)}
                        </td>
                        <td style={{ padding: '4px 8px', color: r.metrics.profit_factor > 1 ? R.green : R.red }}>
                          {fmt(r.metrics.profit_factor)}
                        </td>
                        <td style={{ padding: '4px 8px', color: r.metrics.max_drawdown_pct > 10 ? R.red : R.amber }}>
                          {fmt(r.metrics.max_drawdown_pct)}%
                        </td>
                        <td style={{ padding: '4px 8px' }}>{fmtPct(r.metrics.win_rate)}</td>
                        <td style={{ padding: '4px 8px' }}>
                          {r.is_overfitted
                            ? <Tag color={R.red}>OVERFITTED</Tag>
                            : i === 0 ? <Tag color={R.green}>BEST</Tag>
                            : <Tag color={R.textDim}>OK</Tag>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* COMPARE TAB */}
        {activeTab === 'compare' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {Object.keys(compareReports).length === 0 && !runningCompare && (
              <div style={{ color: R.textDim, fontSize: 12 }}>
                Click "COMPARE PROFILES" to run all 3 execution profiles side-by-side.
              </div>
            )}
            {runningCompare && <div style={{ color: R.amber }}>⟳ Running 3 profiles...</div>}
            {Object.keys(compareReports).length > 0 && (
              <>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
                  {(['IDEAL', 'REALISTIC', 'STRESS'] as const).map(prof => {
                    const r = compareReports[prof];
                    if (!r) return null;
                    const colors = { IDEAL: R.green, REALISTIC: R.blue, STRESS: R.red };
                    const c = colors[prof];
                    return (
                      <div key={prof} style={{ background: R.surface, border: `1px solid ${c}40`, borderRadius: 6, padding: 12 }}>
                        <div style={{ color: c, fontWeight: 700, fontSize: 12, marginBottom: 10 }}>
                          {prof === 'IDEAL' ? '⊙ ' : prof === 'REALISTIC' ? '≈ ' : '⚡ '}{prof}
                        </div>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 11 }}>
                          {[
                            { l: 'Trades', v: r.metrics.total_trades.toString() },
                            { l: 'Win Rate', v: fmtPct(r.metrics.win_rate), col: r.metrics.win_rate > 0.5 ? R.green : R.red },
                            { l: 'Expectancy', v: `$${fmt(r.metrics.expectancy)}`, col: r.metrics.expectancy > 0 ? R.green : R.red },
                            { l: 'Profit Factor', v: fmt(r.metrics.profit_factor), col: r.metrics.profit_factor > 1 ? R.green : R.red },
                            { l: 'Drawdown', v: `${fmt(r.metrics.max_drawdown_pct)}%`, col: R.amber },
                            { l: 'Commission', v: `$${fmt(r.metrics.total_commission)}`, col: R.amber },
                            { l: 'Slippage', v: `$${fmt(r.metrics.total_slippage)}`, col: R.amber },
                          ].map(row => (
                            <div key={row.l} style={{ display: 'flex', justifyContent: 'space-between' }}>
                              <span style={{ color: R.textDim }}>{row.l}</span>
                              <span style={{ color: row.col || R.textBright, fontFamily: 'monospace' }}>{row.v}</span>
                            </div>
                          ))}
                        </div>
                        <div style={{ marginTop: 10 }}>
                          <MiniEquityChart curve={r.metrics.equity_curve} />
                        </div>
                      </div>
                    );
                  })}
                </div>
                {/* Side by side equity curves */}
                <div style={{ background: R.surface, border: `1px solid ${R.border}`, borderRadius: 6, padding: 12 }}>
                  <div style={{ color: R.textDim, fontSize: 10, marginBottom: 8 }}>EXECUTION COST IMPACT</div>
                  {Object.entries(compareReports).map(([prof, r]) => {
                    const colors = { IDEAL: R.green, REALISTIC: R.blue, STRESS: R.red };
                    const c = (colors as any)[prof] || R.textDim;
                    const finalEq = r.metrics.equity_curve[r.metrics.equity_curve.length - 1] || 0;
                    const initial = r.metrics.equity_curve[0] || 10000;
                    const ret = ((finalEq - initial) / initial * 100).toFixed(2);
                    return (
                      <div key={prof} style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
                        <span style={{ color: c, width: 80, fontWeight: 700, fontSize: 11 }}>{prof}</span>
                        <div style={{ flex: 1, height: 4, background: R.border, borderRadius: 2 }}>
                          <div style={{
                            width: `${Math.max(0, Math.min(100, (finalEq / initial) * 100))}%`,
                            height: '100%', background: c, borderRadius: 2
                          }} />
                        </div>
                        <span style={{ color: parseFloat(ret) >= 0 ? R.green : R.red, fontFamily: 'monospace', fontSize: 11, width: 60, textAlign: 'right' }}>
                          {parseFloat(ret) >= 0 ? '+' : ''}{ret}%
                        </span>
                      </div>
                    );
                  })}
                </div>
              </>
            )}
          </div>
        )}

        {/* Empty states */}
        {!report && activeTab !== 'sweep' && activeTab !== 'compare' && (
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '60%', gap: 8 }}>
            <div style={{ color: R.purple, fontSize: 32 }}>⬡</div>
            <div style={{ color: R.textDim, fontSize: 12 }}>Select a replay file and run an experiment</div>
            <div style={{ color: R.textDim, fontSize: 10 }}>or record a new session using the RECORD button above</div>
          </div>
        )}
      </div>
    </div>
  );
}
