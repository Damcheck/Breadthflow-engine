"""Breadth models — rolling window state."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List


@dataclass
class BreadthWindow:
    __slots__ = [
        "window_seconds", "highs_count", "lows_count", "hl_ratio", "net_breadth",
        "pressure_score", "raw_pressure_score", "smoothed_pressure_score", "pressure_velocity",
        "prev_pressure_score", "acceleration", "burst_detected", "event_rate",
    ]

    def __init__(self, window_seconds: int) -> None:
        self.window_seconds = window_seconds
        self.highs_count = 0
        self.lows_count = 0
        self.hl_ratio = 1.0
        self.net_breadth = 0
        self.pressure_score = 0.0
        self.raw_pressure_score = 0.0
        self.smoothed_pressure_score = 0.0
        self.pressure_velocity = 0.0
        self.prev_pressure_score = 0.0
        self.acceleration = 0.0
        self.burst_detected = False
        self.event_rate = 0.0

    def to_dict(self) -> dict:
        return {
            "window_seconds": self.window_seconds,
            "highs": self.highs_count,
            "lows": self.lows_count,
            "hl_ratio": round(self.hl_ratio, 2),
            "net_breadth": self.net_breadth,
            "pressure_score": round(self.smoothed_pressure_score, 2),  # UI uses this now
            "raw_pressure_score": round(self.raw_pressure_score, 2),
            "smoothed_pressure_score": round(self.smoothed_pressure_score, 2),
            "pressure_velocity": round(self.pressure_velocity, 2),
            "acceleration": round(self.acceleration, 2),
            "burst_detected": self.burst_detected,
            "event_rate": round(self.event_rate, 2),
        }


@dataclass
class BreadthState:
    """Full breadth state across all windows."""
    windows: dict[int, BreadthWindow] = field(default_factory=dict)
    total_highs_session: int = 0
    total_lows_session: int = 0
    last_burst_ts: float = 0.0
    last_update_ts: float = 0.0

    def get_window(self, seconds: int) -> BreadthWindow:
        return self.windows.get(seconds, BreadthWindow(window_seconds=seconds))

    def primary_pressure(self, window_seconds: int = 60) -> float:
        """Get pressure score for primary window (default 1m)."""
        return self.get_window(window_seconds).pressure_score

    def to_dict(self) -> dict:
        return {
            "windows": {str(k): v.to_dict() for k, v in self.windows.items()},
            "total_highs_session": self.total_highs_session,
            "total_lows_session": self.total_lows_session,
            "last_burst_ts": self.last_burst_ts,
            "last_update_ts": self.last_update_ts,
        }
