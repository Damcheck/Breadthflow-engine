"""Session clock and timestamp utilities."""
from __future__ import annotations
import time
from datetime import datetime, timezone


def now_ts() -> float:
    """Current unix timestamp in seconds."""
    return time.time()


def now_iso() -> str:
    """Current time as ISO string."""
    return datetime.now(timezone.utc).isoformat()


def format_ts(ts: float) -> str:
    """Format unix timestamp to HH:MM:SS.mmm"""
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return dt.strftime("%H:%M:%S.") + f"{dt.microsecond // 1000:03d}"


def session_elapsed(session_start_ts: float) -> float:
    """Seconds since session start."""
    return time.time() - session_start_ts
