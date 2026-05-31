// Formatting utility functions for terminal display

export function fmtPrice(value: number | undefined | null, decimals = 2): string {
  if (value == null || isNaN(value)) return '—';
  return '$' + value.toFixed(decimals);
}

export function fmtPct(value: number | undefined | null, decimals = 2): string {
  if (value == null || isNaN(value)) return '—';
  const sign = value >= 0 ? '+' : '';
  return sign + (value * 100).toFixed(decimals) + '%';
}

export function fmtPctRaw(value: number | undefined | null, decimals = 2): string {
  if (value == null || isNaN(value)) return '—';
  const sign = value >= 0 ? '+' : '';
  return sign + value.toFixed(decimals) + '%';
}

export function fmtPnl(value: number | undefined | null): string {
  if (value == null || isNaN(value)) return '—';
  const sign = value >= 0 ? '+' : '';
  return sign + '$' + value.toFixed(2);
}

export function fmtNumber(value: number | undefined | null, decimals = 2): string {
  if (value == null || isNaN(value)) return '—';
  return value.toFixed(decimals);
}

export function fmtTime(ts: number | undefined | null): string {
  if (!ts) return '—';
  const d = new Date(ts * 1000);
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  const ss = String(d.getSeconds()).padStart(2, '0');
  const ms = String(d.getMilliseconds()).padStart(3, '0');
  return `${hh}:${mm}:${ss}.${ms}`;
}

export function fmtTimeSince(ts: number | undefined | null): string {
  if (!ts) return '—';
  const delta = Date.now() / 1000 - ts;
  if (delta < 60) return `${delta.toFixed(0)}s ago`;
  return `${(delta / 60).toFixed(0)}m ago`;
}

export function fmtDuration(seconds: number | undefined | null): string {
  if (seconds == null) return '—';
  if (seconds < 60) return `${seconds.toFixed(0)}s`;
  return `${(seconds / 60).toFixed(1)}m`;
}

export function fmtHz(hz: number | undefined | null): string {
  if (hz == null || isNaN(hz)) return '—';
  return hz.toFixed(1) + ' Hz';
}

export function clamp(val: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, val));
}
