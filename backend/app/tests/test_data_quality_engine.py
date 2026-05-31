"""Tests for DataQualityEngine."""
import pytest
from app.engines.data_quality_engine import DataQualityEngine
from app.models.tick import Tick
import time


def make_valid_tick(**overrides) -> Tick:
    defaults = dict(
        symbol="AAPL",
        price=150.0,
        timestamp=time.time(),
        prev_close=148.0,
        session_high=152.0,
        session_low=147.0,
        bid=149.99,
        ask=150.01,
        volume=1000,
    )
    defaults.update(overrides)
    return Tick(**defaults)


class TestDataQualityEngine:

    def test_valid_tick_accepted(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick()
        assert engine.validate(tick) is True
        assert engine.total_accepted == 1
        assert engine.total_rejected == 0

    def test_nan_price_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=float("nan"))
        assert engine.validate(tick) is False
        assert engine.total_rejected == 1

    def test_zero_price_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=0.0)
        assert engine.validate(tick) is False

    def test_negative_price_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=-5.0)
        assert engine.validate(tick) is False

    def test_missing_symbol_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(symbol="")
        assert engine.validate(tick) is False

    def test_price_5x_prev_close_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=1000.0, prev_close=100.0)  # 10x
        assert engine.validate(tick) is False

    def test_price_below_fifth_of_prev_close_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=10.0, prev_close=100.0)  # 0.1x
        assert engine.validate(tick) is False

    def test_price_within_5x_accepted(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=490.0, prev_close=100.0)  # 4.9x — just under limit
        assert engine.validate(tick) is True

    def test_invalid_timestamp_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(timestamp=0.0)
        assert engine.validate(tick) is False

    def test_bid_exceeds_ask_rejected(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(bid=150.10, ask=149.90)
        assert engine.validate(tick) is False

    def test_rejection_logged_as_data_warning(self, logger):
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=float("nan"))
        engine.validate(tick)
        events = logger.get_recent(10)
        assert any(e["event_type"] == "DATA_WARNING" for e in events)

    def test_rejection_rate_calculation(self, logger):
        engine = DataQualityEngine(logger)
        engine.validate(make_valid_tick())          # accepted
        engine.validate(make_valid_tick(price=0.0))  # rejected
        assert engine.rejection_rate == pytest.approx(0.5)

    def test_no_prev_close_skips_ratio_check(self, logger):
        """Ticks with prev_close=0 should skip the 5x ratio check."""
        engine = DataQualityEngine(logger)
        tick = make_valid_tick(price=9999.0, prev_close=0.0)
        assert engine.validate(tick) is True
