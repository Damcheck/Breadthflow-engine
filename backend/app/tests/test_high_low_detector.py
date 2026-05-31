"""Tests for HighLowDetector."""
import time
import pytest
from app.engines.high_low_detector import HighLowDetector
from app.models.tick import Tick
from app.models.symbol_state import HighLowEvent


def make_tick(symbol: str, price: float, prev_close: float = 100.0, ts: float | None = None) -> Tick:
    return Tick(
        symbol=symbol,
        price=price,
        timestamp=ts or time.time(),
        prev_close=prev_close,
        session_high=price,
        session_low=price,
    )


class TestHighLowDetector:

    def test_no_event_on_first_tick(self, logger, breadth_cfg):
        det = HighLowDetector(breadth_cfg, logger)
        tick = make_tick("AAPL", 150.0)
        event = det.on_tick(tick)
        assert event is None  # first tick initializes, never fires event

    def test_new_high_detected(self, logger, breadth_cfg):
        det = HighLowDetector(breadth_cfg, logger)
        # First tick: initialize at 150
        det.on_tick(make_tick("AAPL", 150.0))
        # Wait past debounce (debounce_ticks=2, send 3 more ticks)
        det.on_tick(make_tick("AAPL", 150.01))
        det.on_tick(make_tick("AAPL", 150.02))
        det.on_tick(make_tick("AAPL", 150.03))
        # Now price exceeds session_high + min_move (0.05)
        event = det.on_tick(make_tick("AAPL", 150.10))
        assert event is not None
        assert event.event_type == "HIGH"
        assert event.symbol == "AAPL"
        assert event.price == pytest.approx(150.10)

    def test_new_low_detected(self, logger, breadth_cfg):
        det = HighLowDetector(breadth_cfg, logger)
        det.on_tick(make_tick("AAPL", 150.0))
        det.on_tick(make_tick("AAPL", 149.99))
        det.on_tick(make_tick("AAPL", 149.98))
        det.on_tick(make_tick("AAPL", 149.97))
        event = det.on_tick(make_tick("AAPL", 149.90))
        assert event is not None
        assert event.event_type == "LOW"
        assert event.price == pytest.approx(149.90)

    def test_count_increments(self, logger, breadth_cfg):
        det = HighLowDetector(breadth_cfg, logger)
        det.on_tick(make_tick("AAPL", 100.0))
        # Each new high increments count
        for i, price in enumerate([100.0, 100.0, 100.0, 100.10, 100.20, 100.35]):
            det.on_tick(make_tick("AAPL", price))
        state = det.get_state("AAPL")
        assert state is not None
        assert state.session_high_count >= 1

    def test_debounce_prevents_rapid_events(self, logger, breadth_cfg):
        """Should not fire two consecutive HIGH events within debounce_ticks."""
        breadth_cfg.debounce_ticks = 5
        det = HighLowDetector(breadth_cfg, logger)
        det.on_tick(make_tick("AAPL", 100.0))
        # Immediately try to register new high (not enough ticks since last)
        event1 = det.on_tick(make_tick("AAPL", 100.1))
        event2 = det.on_tick(make_tick("AAPL", 100.2))
        # At most one should fire; they can't both fire within 2 ticks of debounce=5
        events = [e for e in [event1, event2] if e is not None and e.event_type == "HIGH"]
        assert len(events) <= 1

    def test_no_event_within_min_move(self, logger, breadth_cfg):
        """Tiny moves below min_price_move_for_new_hl must not trigger events."""
        breadth_cfg.min_price_move_for_new_hl = 0.10  # 10 cent min move
        det = HighLowDetector(breadth_cfg, logger)
        det.on_tick(make_tick("AAPL", 100.0))
        # 3 ticks to clear debounce
        det.on_tick(make_tick("AAPL", 100.01))
        det.on_tick(make_tick("AAPL", 100.02))
        det.on_tick(make_tick("AAPL", 100.03))
        # Price move = 0.05 which is < min_move=0.10
        event = det.on_tick(make_tick("AAPL", 100.05))
        assert event is None

    def test_top_highs_sorted_by_count(self, logger, breadth_cfg):
        breadth_cfg.debounce_ticks = 0
        breadth_cfg.min_price_move_for_new_hl = 0.01
        det = HighLowDetector(breadth_cfg, logger)
        ts = 1000.0
        # MSFT gets 3 highs, AAPL gets 1
        det.on_tick(make_tick("MSFT", 300.0, ts=ts)); ts += 1
        det.on_tick(make_tick("AAPL", 150.0, ts=ts)); ts += 1
        for p in [300.05, 300.15, 300.30]:
            det.on_tick(make_tick("MSFT", p, ts=ts)); ts += 1
        det.on_tick(make_tick("AAPL", 150.10, ts=ts)); ts += 1

        tops = det.get_top_highs(10)
        assert tops[0]["symbol"] == "MSFT"

    def test_reset_clears_all_state(self, logger, breadth_cfg):
        det = HighLowDetector(breadth_cfg, logger)
        det.on_tick(make_tick("AAPL", 100.0))
        det.reset()
        assert det.get_state("AAPL") is None
        assert det.get_top_highs() == []
