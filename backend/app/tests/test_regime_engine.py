"""Unit tests for the Regime Engine — all 6 regime classifications."""
from __future__ import annotations
import pytest
from app.engines.regime_engine import (
    RegimeEngine, REGIME_BULLISH, REGIME_BEARISH,
    REGIME_CHOPPY, REGIME_NEUTRAL, REGIME_HIGH_VOL, REGIME_LOW_LIQ,
)
from app.models.config import RegimeConfig
from app.models.breadth import BreadthState, BreadthWindow
from app.engines.ema_engine import EMAState


def _make_regime_cfg(**kwargs) -> RegimeConfig:
    return RegimeConfig(
        bullish_pressure_enter=40.0,
        bullish_pressure_exit=20.0,
        bearish_pressure_enter=-40.0,
        bearish_pressure_exit=-20.0,
        choppy_pressure_band=20.0,
        min_tick_rate_hz=0.5,
        regime_persistence_seconds=0.0,
        **kwargs,
    )


def _make_breadth(pressure_1m: float = 0.0, accel_1m: float = 0.0,
                  accel_30s: float = 0.0, burst: bool = False) -> BreadthState:
    """Build a BreadthState with specific 1m and 30s windows."""
    bs = BreadthState()
    # Inject pre-built window stats directly
    w1m = BreadthWindow(window_seconds=60)
    w1m.pressure_score = pressure_1m
    w1m.acceleration = accel_1m
    w1m.burst_detected = burst

    w30s = BreadthWindow(window_seconds=30)
    w30s.pressure_score = pressure_1m * 0.9  # roughly correlated
    w30s.acceleration = accel_30s
    w30s.burst_detected = burst

    bs.windows[60] = w1m
    bs.windows[30] = w30s
    return bs


def _make_ema(bias: str = "ABOVE", is_valid: bool = True) -> EMAState:
    e = EMAState("SPY")
    e.is_valid = is_valid
    e.bias = bias
    e.ema_value = 400.0
    e.current_price = 405.0 if bias == "ABOVE" else 395.0
    return e


class TestRegimeEngine:

    def setup_method(self):
        self.engine = RegimeEngine(_make_regime_cfg())

    # ── LOW LIQUIDITY ─────────────────────────────────────────────────────────

    def test_low_tick_rate_gives_low_liquidity(self):
        breadth = _make_breadth(pressure_1m=80.0, accel_1m=5.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=0.1)
        assert state.regime == REGIME_LOW_LIQ

    def test_tick_rate_at_threshold_is_not_low_liq(self):
        breadth = _make_breadth(pressure_1m=80.0, accel_1m=5.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=0.5)
        # At exactly the threshold it should NOT be LOW_LIQUIDITY
        assert state.regime != REGIME_LOW_LIQ

    # ── HIGH VOLATILITY ───────────────────────────────────────────────────────

    def test_burst_with_high_pressure_gives_high_vol(self):
        breadth = _make_breadth(pressure_1m=70.0, burst=True)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime == REGIME_HIGH_VOL

    def test_burst_with_low_pressure_does_not_give_high_vol(self):
        breadth = _make_breadth(pressure_1m=10.0, burst=True)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime != REGIME_HIGH_VOL

    # ── BULLISH ───────────────────────────────────────────────────────────────

    def test_strong_breadth_above_ema_is_bullish(self):
        breadth = _make_breadth(pressure_1m=60.0, accel_1m=2.0, accel_30s=1.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime == REGIME_BULLISH

    def test_bullish_requires_ema_above(self):
        breadth = _make_breadth(pressure_1m=60.0, accel_1m=2.0)
        ema = _make_ema("BELOW")  # EMA below → not bullish
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime != REGIME_BULLISH

    def test_bullish_requires_positive_acceleration(self):
        breadth = _make_breadth(pressure_1m=60.0, accel_1m=-1.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime != REGIME_BULLISH

    def test_bullish_confidence_in_range(self):
        breadth = _make_breadth(pressure_1m=80.0, accel_1m=3.0, accel_30s=2.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime == REGIME_BULLISH
        assert 0.0 < state.confidence <= 1.0

    # ── BEARISH ───────────────────────────────────────────────────────────────

    def test_strong_negative_breadth_below_ema_is_bearish(self):
        breadth = _make_breadth(pressure_1m=-60.0, accel_1m=-2.0, accel_30s=-1.0)
        ema = _make_ema("BELOW")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime == REGIME_BEARISH

    def test_bearish_requires_ema_below(self):
        breadth = _make_breadth(pressure_1m=-60.0, accel_1m=-2.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime != REGIME_BEARISH

    # ── CHOPPY ────────────────────────────────────────────────────────────────

    def test_conflicting_ema_above_negative_pressure_is_choppy(self):
        breadth = _make_breadth(pressure_1m=-30.0, accel_1m=0.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime == REGIME_CHOPPY

    def test_conflicting_ema_below_positive_pressure_is_choppy(self):
        breadth = _make_breadth(pressure_1m=30.0, accel_1m=0.0)
        ema = _make_ema("BELOW")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime == REGIME_CHOPPY

    def test_low_absolute_pressure_is_choppy(self):
        breadth = _make_breadth(pressure_1m=5.0, accel_1m=0.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, tick_rate_hz=5.0)
        assert state.regime in (REGIME_CHOPPY, REGIME_NEUTRAL)

    # ── REGIME CHANGE DETECTION ───────────────────────────────────────────────

    def test_regime_change_detected(self):
        breadth_bull = _make_breadth(pressure_1m=60.0, accel_1m=2.0, accel_30s=1.0)
        ema = _make_ema("ABOVE")
        self.engine.classify(breadth_bull, ema, 5.0)
        assert self.engine.did_regime_change()  # Changed from NEUTRAL to BULLISH

        breadth_bear = _make_breadth(pressure_1m=-60.0, accel_1m=-2.0)
        ema_below = _make_ema("BELOW")
        self.engine.classify(breadth_bear, ema_below, 5.0)
        assert self.engine.did_regime_change()

    def test_same_regime_no_change(self):
        breadth = _make_breadth(pressure_1m=60.0, accel_1m=2.0)
        ema = _make_ema("ABOVE")
        self.engine.classify(breadth, ema, 5.0)
        self.engine.classify(breadth, ema, 5.0)
        assert not self.engine.did_regime_change()

    def test_to_dict_has_required_fields(self):
        breadth = _make_breadth(pressure_1m=50.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        state = self.engine.classify(breadth, ema, 5.0)
        d = state.to_dict()
        assert "regime" in d
        assert "confidence" in d
        assert "timestamp" in d
        assert "reason" in d
        assert "prev_regime" in d
