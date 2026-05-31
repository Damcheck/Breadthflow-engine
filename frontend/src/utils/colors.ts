// Color utility helpers for terminal UI
export const REGIME_COLORS: Record<string, string> = {
  BULLISH: '#00ff88',
  BEARISH: '#ff3333',
  CHOPPY: '#ffaa00',
  NEUTRAL: '#888888',
  HIGH_VOL_UNSTABLE: '#ff6600',
  LOW_LIQUIDITY: '#666666',
};

export const REGIME_BG: Record<string, string> = {
  BULLISH: 'rgba(0,255,136,0.12)',
  BEARISH: 'rgba(255,51,51,0.12)',
  CHOPPY: 'rgba(255,170,0,0.12)',
  NEUTRAL: 'rgba(136,136,136,0.08)',
  HIGH_VOL_UNSTABLE: 'rgba(255,102,0,0.12)',
  LOW_LIQUIDITY: 'rgba(80,80,80,0.08)',
};

export const LOG_COLORS: Record<string, string> = {
  CONNECTING: '#888888',
  CONNECTED: '#00ff88',
  DISCONNECTED: '#ff3333',
  RECONNECTING: '#ffaa00',
  WS_CONNECT: '#00ff88',
  WS_DISCONNECT: '#ff3333',
  OPEN_LONG: '#00ff88',
  CLOSE_LONG: '#00cc66',
  OPEN_SHORT: '#ff3333',
  CLOSE_SHORT: '#cc2222',
  SIGNAL_LONG: '#00ffcc',
  SIGNAL_SHORT: '#ff6699',
  SIGNAL_SKIPPED: '#666666',
  NEW_HIGH: '#00cc88',
  NEW_LOW: '#cc3333',
  REGIME_CHANGE: '#ffaa00',
  DATA_WARNING: '#ff6600',
  KILL_SWITCH: '#ff0000',
  SESSION_START: '#00ff88',
  SESSION_STOP: '#ffaa00',
  SESSION_RESET: '#888888',
  BURST: '#ffcc00',
  DEFAULT: '#aaaaaa',
};

export function getLogColor(eventType: string): string {
  return LOG_COLORS[eventType] ?? LOG_COLORS.DEFAULT;
}

export function pressureColor(score: number): string {
  if (score >= 50) return '#00ff88';
  if (score >= 20) return '#66ff99';
  if (score >= -20) return '#888888';
  if (score >= -50) return '#ff6666';
  return '#ff2222';
}

export function pnlColor(value: number): string {
  if (value > 0) return '#00ff88';
  if (value < 0) return '#ff3333';
  return '#888888';
}

export function pctChangeColor(pct: number): string {
  if (pct > 0) return '#00cc77';
  if (pct < 0) return '#ff3333';
  return '#888888';
}
