"""Tests for EMAEngine."""
import pytest
from app.engines.ema_engine import EMAEngine
from app.models.config import EMAConfig


class TestEMAEngine:

    def test_insufficient_data_before_period(self, ema_cfg):
        """EMA should not be valid until period ticks received."""
        ema_cfg.period = 5
        engine = EMAEngine(ema_cfg)
        for i in range(4):  # one short of period
            state = engine.on_tick("SPY", 100.0 + i, float(i))
        assert state.is_valid is False
        assert state.bias == "INSUFFICIENT_DATA"

    def test_valid_after_period_ticks(self, ema_cfg):
        ema_cfg.period = 5
        engine = EMAEngine(ema_cfg)
        for i in range(5):
            state = engine.on_tick("SPY", 100.0, float(i))
        assert state.is_valid is True

    def test_ema_seeded_with_sma(self, ema_cfg):
        """EMA should equal SMA of first period prices on seed."""
        ema_cfg.period = 4
        engine = EMAEngine(ema_cfg)
        prices = [100.0, 102.0, 98.0, 104.0]
        for i, p in enumerate(prices):
            state = engine.on_tick("SPY", p, float(i))
        expected_sma = sum(prices) / 4
        assert state.ema_value == pytest.approx(expected_sma, rel=1e-6)

    def test_price_above_ema_gives_above_bias(self, ema_cfg):
        ema_cfg.period = 3
        engine = EMAEngine(ema_cfg)
        # Seed at 100
        for i in range(3):
            engine.on_tick("SPY", 100.0, float(i))
        # Jump price far above EMA
        state = engine.on_tick("SPY", 200.0, 3.0)
        assert state.bias == "ABOVE"

    def test_price_below_ema_gives_below_bias(self, ema_cfg):
        ema_cfg.period = 3
        engine = EMAEngine(ema_cfg)
        for i in range(3):
            engine.on_tick("SPY", 100.0, float(i))
        state = engine.on_tick("SPY", 50.0, 3.0)
        assert state.bias == "BELOW"

    def test_ema_convergence(self, ema_cfg):
        """EMA must converge toward a constant price."""
        ema_cfg.period = 5
        engine = EMAEngine(ema_cfg)
        target = 150.0
        for i in range(50):
            state = engine.on_tick("SPY", target, float(i))
        # After 50 ticks at constant price, EMA should be very close to target
        assert abs(state.ema_value - target) < 0.01

    def test_multiple_symbols_independent(self, ema_cfg):
        ema_cfg.period = 3
        engine = EMAEngine(ema_cfg)
        for i in range(3):
            engine.on_tick("SPY", 500.0, float(i))
            engine.on_tick("QQQ", 200.0, float(i))
        spy_state = engine.get_state("SPY")
        qqq_state = engine.get_state("QQQ")
        assert spy_state.ema_value != qqq_state.ema_value
        assert spy_state.ema_value == pytest.approx(500.0, rel=0.01)
        assert qqq_state.ema_value == pytest.approx(200.0, rel=0.01)

    def test_reset_clears_state(self, ema_cfg):
        ema_cfg.period = 3
        engine = EMAEngine(ema_cfg)
        for i in range(3):
            engine.on_tick("SPY", 100.0, float(i))
        engine.reset()
        state = engine.get_state("SPY")
        assert state.is_valid is False
        assert state.tick_count == 0

    def test_ema_responds_to_rising_prices(self, ema_cfg):
        """EMA should rise when prices are consistently rising."""
        ema_cfg.period = 5
        engine = EMAEngine(ema_cfg)
        for i in range(5):
            engine.on_tick("SPY", 100.0 + i, float(i))
        ema_start = engine.get_state("SPY").ema_value
        for i in range(5, 20):
            engine.on_tick("SPY", 100.0 + i, float(i))
        ema_end = engine.get_state("SPY").ema_value
        assert ema_end > ema_start
