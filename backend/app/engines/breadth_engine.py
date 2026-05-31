"""Breadth Engine — rolling windows, pressure score, burst detection."""
from __future__ import annotations
import time
from collections import deque
from typing import List
from app.models.breadth import BreadthWindow, BreadthState
from app.models.symbol_state import HighLowEvent
from app.models.config import BreadthConfig


class BreadthEngine:
    """
    Maintains rolling event buffers for each time window.
    Computes: highs, lows, ratio, net_breadth, pressure_score, acceleration, burst.
    """

    def __init__(self, config: BreadthConfig) -> None:
        self._config = config
        self._windows = config.windows_seconds
        # Each window: deque of (timestamp, event_type) tuples
        self._event_buffers: dict[int, deque] = {w: deque() for w in self._windows}
        self._state = BreadthState()
        # Initialize window state objects
        for w in self._windows:
            self._state.windows[w] = BreadthWindow(window_seconds=w)

    def on_event(self, event: HighLowEvent) -> BreadthState:
        """Process a new H/L event. Updates all windows and returns full state."""
        now = event.timestamp

        # Update session totals
        if event.event_type == "HIGH":
            self._state.total_highs_session += 1
        else:
            self._state.total_lows_session += 1

        # Append to all window buffers
        for w in self._windows:
            self._event_buffers[w].append((now, event.event_type))

        # Recompute all windows
        self._recompute_all_windows(now)
        self._state.last_update_ts = now
        return self._state

    def tick(self, now: float) -> BreadthState:
        """
        Called periodically even without new events.
        Expires old events and recomputes windows so pressure decays correctly.
        """
        self._recompute_all_windows(now)
        self._state.last_update_ts = now
        return self._state

    def _recompute_all_windows(self, now: float) -> None:
        for w in self._windows:
            self._recompute_window(w, now)

    def _recompute_window(self, window_seconds: int, now: float) -> None:
        buf = self._event_buffers[window_seconds]
        window_state = self._state.windows[window_seconds]
        cutoff = now - window_seconds

        # Expire old events
        while buf and buf[0][0] < cutoff:
            buf.popleft()

        # Count highs and lows
        highs = sum(1 for _, t in buf if t == "HIGH")
        lows = sum(1 for _, t in buf if t == "LOW")

        # Compute metrics
        total = highs + lows
        hl_ratio = highs / max(lows, 1)
        net_breadth = highs - lows

        # Bounded raw pressure score: requires at least 10 events to hit max 100
        # This prevents 1 high / 0 lows from giving +100 immediately
        if total > 0:
            raw = net_breadth / max(total, 10.0)
            raw_pressure = raw * 100.0
        else:
            raw_pressure = 0.0

        raw_pressure = max(-100.0, min(100.0, raw_pressure))

        # Smooth pressure using EMA (alpha = 0.2)
        alpha = 0.2
        if window_state.smoothed_pressure_score == 0.0 and window_state.highs_count == 0 and window_state.lows_count == 0:
             smoothed_pressure = raw_pressure # initialize
        else:
             smoothed_pressure = window_state.smoothed_pressure_score * (1 - alpha) + raw_pressure * alpha

        # Velocity
        velocity = smoothed_pressure - window_state.smoothed_pressure_score
        
        # Acceleration (change from previous velocity)
        acceleration = velocity - window_state.pressure_velocity

        # Event rate (events per second)
        event_rate = total / window_seconds if window_seconds > 0 else 0.0

        # Burst detection
        burst_detected = event_rate > self._config.burst_threshold

        # Update state
        window_state.prev_pressure_score = window_state.pressure_score
        window_state.highs_count = highs
        window_state.lows_count = lows
        window_state.hl_ratio = hl_ratio
        window_state.net_breadth = net_breadth
        window_state.raw_pressure_score = raw_pressure
        window_state.smoothed_pressure_score = smoothed_pressure
        window_state.pressure_score = smoothed_pressure  # Use smoothed for primary score
        window_state.pressure_velocity = velocity
        window_state.acceleration = acceleration
        window_state.burst_detected = burst_detected
        window_state.event_rate = event_rate

        if burst_detected:
            self._state.last_burst_ts = time.time()

    def get_state(self) -> BreadthState:
        return self._state

    def reset(self) -> None:
        for w in self._windows:
            self._event_buffers[w].clear()
            self._state.windows[w] = BreadthWindow(window_seconds=w)
        self._state.total_highs_session = 0
        self._state.total_lows_session = 0
        self._state.last_burst_ts = 0.0
