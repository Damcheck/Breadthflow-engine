import React from 'react';
import { REGIME_COLORS, REGIME_BG } from '../utils/colors';

interface Props {
  regime: string;
  confidence?: number;
  size?: 'sm' | 'md';
}

export const StatusBadge: React.FC<Props> = ({ regime, confidence, size = 'md' }) => {
  const color = REGIME_COLORS[regime] ?? '#888888';
  const bg = REGIME_BG[regime] ?? 'rgba(128,128,128,0.08)';
  const fontSize = size === 'sm' ? '9px' : '10px';
  const padding = size === 'sm' ? '2px 6px' : '3px 8px';

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        fontSize,
        fontFamily: 'monospace',
        fontWeight: 700,
        letterSpacing: '0.08em',
        color,
        background: bg,
        border: `1px solid ${color}44`,
        borderRadius: '2px',
        padding,
        textTransform: 'uppercase',
      }}
    >
      <span
        style={{
          width: '5px',
          height: '5px',
          borderRadius: '50%',
          background: color,
          display: 'inline-block',
          boxShadow: `0 0 4px ${color}`,
          animation: regime === 'BULLISH' || regime === 'BEARISH' ? 'pulse 1.5s ease-in-out infinite' : 'none',
        }}
      />
      {regime.replace('_', ' ')}
      {confidence !== undefined && (
        <span style={{ color: `${color}99`, fontSize: '8px', marginLeft: '2px' }}>
          {(confidence * 100).toFixed(0)}%
        </span>
      )}
    </span>
  );
};
