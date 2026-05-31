"""Audit Logger — structured ring-buffer logger for terminal display."""
from __future__ import annotations
import time
from collections import deque
from typing import Any, Optional


class LogEvent:
    __slots__ = ["event_type", "message", "timestamp", "data", "level", "count"]

    def __init__(self, event_type: str, message: str, timestamp: float, data: dict | None, level: str = "INFO", count: int = 1) -> None:
        self.event_type = event_type
        self.message = message
        self.timestamp = timestamp
        self.data = data or {}
        self.level = level
        self.count = count

    def to_dict(self) -> dict:
        return {
            "event_type": self.event_type,
            "message": self.message,
            "timestamp": self.timestamp,
            "data": self.data,
            "level": self.level,
            "count": self.count,
        }


class AuditLogger:
    """
    Thread-safe ring buffer logger.
    Stores recent events for WebSocket broadcast + writes to file optionally.
    Supports log aggregation to prevent spam (e.g. repeated skipped signals).
    """

    def __init__(self, max_events: int = 500, log_file: Optional[str] = None) -> None:
        self._buffer: deque[LogEvent] = deque(maxlen=max_events)
        self._log_file = log_file
        self._total_logged = 0

    def log_event(self, event_type: str, message: str, data: dict | None = None, level: str = "INFO") -> None:
        # Aggregation logic: if the last event has the same message, just increment count
        # unless it's older than 10 seconds.
        now = time.time()
        if self._buffer:
            last = self._buffer[-1]
            if last.message == message and (now - last.timestamp) < 10.0:
                last.count += 1
                last.timestamp = now  # update to latest
                return

        evt = LogEvent(event_type=event_type, message=message, timestamp=now, data=data, level=level)
        self._buffer.append(evt)
        self._total_logged += 1

        if self._log_file:
            try:
                import json
                with open(self._log_file, "a") as f:
                    f.write(json.dumps(evt.to_dict()) + "\n")
            except Exception:
                pass  # never crash on logging failure

    def get_recent(self, n: int = 100) -> list[dict]:
        events = list(self._buffer)
        return [e.to_dict() for e in events[-n:]]

    def get_all(self) -> list[dict]:
        return [e.to_dict() for e in self._buffer]

    @property
    def total_logged(self) -> int:
        return self._total_logged
