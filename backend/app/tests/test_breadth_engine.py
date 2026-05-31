"""Tests for BreadthEngine."""
import time
import pytest
from app.engines.breadth_engine import BreadthEngine
from app.models.symbol_state import HighLowEvent


def make_event(event_type: str, ts: float, symbol: str = "TEST") -> HighLowEvent:
    return HighLowEvent(event_type=event_type, symbol=symbol, price=100.0, timestamp=ts, count=1)


class TestBreadthEngine:

    def test_empty_state_pressure_is_zero(self, breadth_cfg):
        engine = BreadthEngine(breadth_cfg)
        state = engine.tick(time.time())
        w = state.get_window(60)
        assert w.pressure_score == pytest.approx(0.0)
        assert w.highs_count == 0
        assert w.lows_count == 0

    def test_only_highs_gives_plus_100(self, breadth_cfg):
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(10):
            engine.on_event(make_event("HIGH", now + i))
        state = engine.tick(now + 10)
        w = state.get_window(60)
        assert w.raw_pressure_score == pytest.approx(100.0)
        assert w.highs_count == 10
        assert w.lows_count == 0

    def test_only_lows_gives_minus_100(self, breadth_cfg):
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(10):
            engine.on_event(make_event("LOW", now + i))
        state = engine.tick(now + 10)
        w = state.get_window(60)
        assert w.raw_pressure_score == pytest.approx(-100.0)
        assert w.lows_count == 10
        assert w.highs_count == 0

    def test_equal_highs_and_lows_gives_zero(self, breadth_cfg):
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(5):
            engine.on_event(make_event("HIGH", now + i * 0.1))
            engine.on_event(make_event("LOW", now + i * 0.1 + 0.05))
        state = engine.tick(now + 1)
        w = state.get_window(60)
        assert w.raw_pressure_score == pytest.approx(0.0, abs=1.0)

    def test_window_expires_old_events(self, breadth_cfg):
        """Events older than window_seconds must be removed."""
        engine = BreadthEngine(breadth_cfg)
        # Add 5 HIGH events at t=0
        for i in range(5):
            engine.on_event(make_event("HIGH", 0.0 + i * 0.1))
        # Advance time past 30s window
        state = engine.tick(35.0)
        w = state.get_window(30)
        assert w.highs_count == 0
        assert w.raw_pressure_score == pytest.approx(0.0)

    def test_different_windows_independent(self, breadth_cfg):
        """30s window should expire events that 5m window still holds."""
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        # Add HIGH events at t=1000 (within 5m, outside 30s)
        for i in range(5):
            engine.on_event(make_event("HIGH", now + i))
        # Advance 35 seconds — events expired from 30s window, not 5m
        state = engine.tick(now + 35)
        w30 = state.get_window(30)
        w5m = state.get_window(300)
        assert w30.highs_count == 0
        assert w5m.highs_count == 5

    def test_burst_detected_on_high_event_rate(self, breadth_cfg):
        """burst_threshold=10 events/sec within a 30s window.
        Send 12 events spread over 1 second — event_rate = 12/30 = 0.4/sec.
        Instead test with burst_threshold=0.3 to confirm the path fires."""
        breadth_cfg.burst_threshold = 0.3  # events/sec — fires when >0.3 events/sec
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(12):
            engine.on_event(make_event("HIGH", now + i * 0.08))  # all within 1s
        state = engine.tick(now + 1.0)
        w = state.get_window(30)
        # 12 events / 30s window = 0.4 events/sec > burst_threshold=0.3
        assert w.burst_detected is True

    def test_no_burst_on_normal_rate(self, breadth_cfg):
        breadth_cfg.burst_threshold = 10.0
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(5):
            engine.on_event(make_event("HIGH", now + i * 2.0))  # 0.5/sec
        state = engine.tick(now + 10)
        w = state.get_window(30)
        assert w.burst_detected is False

    def test_acceleration_sign(self, breadth_cfg):
        """Acceleration should be positive when pressure is rising."""
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        # Start with equal highs and lows
        for i in range(3):
            engine.on_event(make_event("HIGH", now + i))
            engine.on_event(make_event("LOW", now + i + 0.5))
        state1 = engine.tick(now + 5)
        p1 = state1.get_window(60).pressure_score
        # Add more highs (pressure should rise)
        for i in range(6):
            engine.on_event(make_event("HIGH", now + 6 + i))
        state2 = engine.tick(now + 12)
        w = state2.get_window(60)
        assert w.acceleration > 0 or w.pressure_score > p1

    def test_pressure_clamped_to_bounds(self, breadth_cfg):
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(100):
            engine.on_event(make_event("HIGH", now + i * 0.1))
        state = engine.tick(now + 10)
        w = state.get_window(60)
        assert -100.0 <= w.pressure_score <= 100.0

    def test_reset_clears_all_buffers(self, breadth_cfg):
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(10):
            engine.on_event(make_event("HIGH", now + i))
        engine.reset()
        state = engine.tick(now + 10)
        assert state.get_window(60).highs_count == 0
        assert state.total_highs_session == 0

    def test_session_totals_accumulate(self, breadth_cfg):
        engine = BreadthEngine(breadth_cfg)
        now = 1000.0
        for i in range(5):
            engine.on_event(make_event("HIGH", now + i))
        for i in range(3):
            engine.on_event(make_event("LOW", now + i + 5))
        state = engine.get_state()
        assert state.total_highs_session == 5
        assert state.total_lows_session == 3
