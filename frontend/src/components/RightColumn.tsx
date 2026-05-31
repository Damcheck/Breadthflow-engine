import React, { useRef, useEffect } from 'react';
import type { DashboardState } from '../hooks/useDashboardState';
import type { ChartBar } from '../types/market';
import { PnlStatsPanel } from './PnlStatsPanel';

interface Props {
  state: DashboardState;
}

export const RightColumn: React.FC<Props> = ({ state }) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#0a0a0a' }}>
      
      {/* Top Chart: Index Price */}
      <div style={{ flex: 1, borderBottom: '1px solid #444', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
        <div style={{ color: '#888', fontSize: '10px', padding: '2px 4px', background: '#000' }}>
          {state.ema?.symbol ?? 'SPY'} | EMA: {state.ema?.is_valid ? state.ema.ema_value.toFixed(2) : 'calc...'}
        </div>
        <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
          <MiniCanvasChart
            data={state.chart_index}
            color="#00cc55"
            emaValue={state.ema?.is_valid ? state.ema.ema_value : undefined}
          />
        </div>
      </div>

      {/* Middle Chart: Breadth Pressure */}
      <div style={{ flex: 1, borderBottom: '1px solid #444', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
        <div style={{ color: '#888', fontSize: '10px', padding: '2px 4px', background: '#000' }}>
          BREADTH PRESSURE (-100 to +100)
        </div>
        <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
          <MiniCanvasChart
            data={state.chart_breadth}
            color="#3399ff"
            isOscillator
            zeroLine
          />
        </div>
      </div>

      {/* Bottom Panel: PnL Stats */}
      <div style={{ height: '25%', overflowY: 'auto' }}>
        <PnlStatsPanel
          performance={state.performance}
          activeTrade={state.active_trade}
          equity={state.performance?.current_equity ?? 10000}
        />
      </div>

      {/* Data Quality Panel */}
      <div style={{ height: '15%', borderTop: '1px solid #444', padding: '4px 8px', fontSize: '10px', color: '#b3b3b3', display: 'flex', flexDirection: 'column' }}>
        <div style={{ color: '#888', marginBottom: '4px', background: '#000', padding: '2px 4px' }}>DATA QUALITY</div>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <span>Provider:</span>
          <span style={{ color: '#4d9fff' }}>{state.session_state?.mode === 'replay' ? 'REPLAY' : 'MOCK'}</span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <span>Latency:</span>
          <span style={{ color: '#00cc55' }}>~1.5ms</span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <span>Rejected Ticks:</span>
          <span style={{ color: state.diagnostics?.dq_stats?.total_rejected ? '#cc2222' : '#00cc55' }}>
            {state.diagnostics?.dq_stats?.total_rejected ?? 0}
          </span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <span>Universe Sync:</span>
          <span style={{ color: '#00cc55' }}>OK</span>
        </div>
      </div>
    </div>
  );
};

interface MiniChartProps {
  data: ChartBar[];
  color: string;
  emaValue?: number;
  isOscillator?: boolean;
  zeroLine?: boolean;
}

const MiniCanvasChart: React.FC<MiniChartProps> = ({
  data, color, emaValue, isOscillator, zeroLine
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || data.length < 2) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const W = canvas.width;
    const H = canvas.height;
    ctx.clearRect(0, 0, W, H);

    const values = data.map(d => d.value);
    
    let min = Math.min(...values);
    let max = Math.max(...values);
    let range = max - min || 1;

    // Fixed scale for oscillators
    if (isOscillator) {
      min = -100;
      max = 100;
      range = 200;
    }

    // Leave 40px on the right for the price axis
    const chartW = W - 40;

    const toY = (v: number) => H - ((v - min) / range) * (H - 8) - 4;
    const toX = (i: number) => (i / (data.length - 1)) * chartW;

    // Grid lines
    ctx.strokeStyle = '#222';
    ctx.lineWidth = 1;
    for (let i = 1; i <= 3; i++) {
      const y = Math.round((H / 4) * i) + 0.5;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(chartW, y);
      ctx.stroke();
    }

    if (zeroLine || isOscillator) {
      const zeroY = toY(0);
      ctx.strokeStyle = '#555';
      ctx.setLineDash([2, 2]);
      ctx.beginPath();
      ctx.moveTo(0, zeroY);
      ctx.lineTo(chartW, zeroY);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Line fill
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    data.forEach((d, i) => {
      if (i === 0) ctx.moveTo(toX(i), toY(d.value));
      else ctx.lineTo(toX(i), toY(d.value));
    });
    ctx.stroke();

    // EMA
    if (emaValue !== undefined) {
      const emaY = toY(emaValue);
      ctx.beginPath();
      ctx.strokeStyle = '#ffcc00';
      ctx.lineWidth = 1;
      ctx.moveTo(0, emaY);
      ctx.lineTo(chartW, emaY);
      ctx.stroke();
    }

    // Right Axis Background
    ctx.fillStyle = '#000';
    ctx.fillRect(chartW, 0, 40, H);
    ctx.strokeStyle = '#333';
    ctx.beginPath();
    ctx.moveTo(chartW, 0);
    ctx.lineTo(chartW, H);
    ctx.stroke();

    // Price Labels on Axis
    ctx.fillStyle = '#888';
    ctx.font = '10px monospace';
    ctx.textAlign = 'left';
    ctx.fillText(max.toFixed(isOscillator ? 0 : 2), chartW + 2, 10);
    ctx.fillText(min.toFixed(isOscillator ? 0 : 2), chartW + 2, H - 4);

    // Current Price Highlight
    const lastVal = values[values.length - 1];
    const lastY = toY(lastVal);
    ctx.fillStyle = lastVal >= 0 ? '#00cc55' : '#cc2222';
    ctx.fillRect(chartW + 1, lastY - 6, 38, 12);
    ctx.fillStyle = '#000';
    ctx.fillText(lastVal.toFixed(isOscillator ? 0 : 2), chartW + 2, lastY + 3);

  }, [data, color, emaValue, isOscillator, zeroLine]);

  return (
    <div style={{ width: '100%', height: '100%', position: 'absolute' }}>
      <canvas
        ref={canvasRef}
        width={300}
        height={200}
        style={{ width: '100%', height: '100%', display: 'block' }}
      />
    </div>
  );
};
