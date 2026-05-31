import React, { useEffect, useRef } from 'react';
import type { ChartBar } from '../types/market';
import type { EMAState } from '../types/breadth';
import { pressureColor } from '../utils/colors';

interface Props {
  chartIndex: ChartBar[];
  chartBreadth: ChartBar[];
  ema: EMAState | null;
}

export const ChartPanel: React.FC<Props> = ({ chartIndex, chartBreadth, ema }) => {
  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      gap: '4px',
      height: '100%',
      background: '#050508',
      border: '1px solid #1a1a22',
      borderRadius: '2px',
      padding: '4px',
      overflow: 'hidden',
    }}>
      <div style={{ flex: 2, minHeight: 0 }}>
        <MiniChart
          data={chartIndex}
          label={`INDEX ${ema?.symbol ?? 'SPY'}`}
          color="#00aaff"
          emaValue={ema?.is_valid ? ema.ema_value : undefined}
          showEMA
        />
      </div>
      <div style={{ flex: 1, minHeight: 0 }}>
        <MiniChart
          data={chartBreadth}
          label="BREADTH PRESSURE"
          color={pressureColor(chartBreadth[chartBreadth.length - 1]?.value ?? 0)}
          zeroLine
          isOscillator
        />
      </div>
    </div>
  );
};

interface MiniChartProps {
  data: ChartBar[];
  label: string;
  color: string;
  emaValue?: number;
  showEMA?: boolean;
  zeroLine?: boolean;
  isOscillator?: boolean;
}

const MiniChart: React.FC<MiniChartProps> = ({
  data, label, color, emaValue, showEMA, zeroLine, isOscillator,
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
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;

    const toY = (v: number) => H - ((v - min) / range) * (H - 8) - 4;
    const toX = (i: number) => (i / (data.length - 1)) * W;

    // Grid lines
    ctx.strokeStyle = '#111118';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const y = Math.round((H / 4) * i) + 0.5;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(W, y);
      ctx.stroke();
    }

    // Zero line for oscillators
    if (zeroLine) {
      const zeroY = toY(0);
      ctx.strokeStyle = '#333';
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(0, zeroY);
      ctx.lineTo(W, zeroY);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Area fill
    const gradient = ctx.createLinearGradient(0, 0, 0, H);
    gradient.addColorStop(0, color + '44');
    gradient.addColorStop(1, color + '00');

    ctx.beginPath();
    ctx.moveTo(toX(0), H);
    data.forEach((d, i) => {
      ctx.lineTo(toX(i), toY(d.value));
    });
    ctx.lineTo(toX(data.length - 1), H);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();

    // Price line
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    data.forEach((d, i) => {
      if (i === 0) ctx.moveTo(toX(i), toY(d.value));
      else ctx.lineTo(toX(i), toY(d.value));
    });
    ctx.stroke();

    // EMA line
    if (showEMA && emaValue !== undefined) {
      const emaY = toY(emaValue);
      ctx.beginPath();
      ctx.strokeStyle = '#ffaa00';
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 4]);
      ctx.moveTo(0, emaY);
      ctx.lineTo(W, emaY);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Last value label
    const lastVal = values[values.length - 1];
    const lastY = toY(lastVal);
    ctx.fillStyle = color;
    ctx.font = 'bold 9px monospace';
    const valStr = isOscillator
      ? (lastVal >= 0 ? '+' : '') + lastVal.toFixed(1)
      : '$' + lastVal.toFixed(2);
    ctx.fillText(valStr, W - 52, Math.max(10, Math.min(H - 4, lastY - 2)));
  }, [data, color, emaValue, showEMA, zeroLine, isOscillator]);

  return (
    <div style={{ height: '100%', position: 'relative' }}>
      <div style={{
        position: 'absolute',
        top: '3px',
        left: '4px',
        fontSize: '8px',
        color: '#333',
        fontFamily: 'monospace',
        letterSpacing: '0.06em',
        pointerEvents: 'none',
        zIndex: 1,
      }}>
        {label}
        {showEMA && emaValue !== undefined && (
          <span style={{ color: '#ffaa0088', marginLeft: '6px' }}>EMA:{emaValue.toFixed(2)}</span>
        )}
      </div>
      <canvas
        ref={canvasRef}
        width={300}
        height={100}
        style={{ width: '100%', height: '100%', display: 'block' }}
      />
    </div>
  );
};
