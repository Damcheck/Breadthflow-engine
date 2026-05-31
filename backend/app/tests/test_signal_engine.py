"""Unit tests for the Signal Engine — LONG, SHORT, NONE conditions, kill switch, cooldowns."""
from __future__ import annotations
import pytest
import time
from app.engines.signal_engine import SignalEngine
from app.models.config import SignalConfig, PaperTradingConfig
from app.core.logging import AuditLogger
from app.models.breadth import BreadthState, BreadthWindow
from app.engines.ema_engine import EMAState
from app.engines.regime_engine import RegimeState, REGIME_BULLISH, REGIME_BEARISH, REGIME_CHOPPY


def _make_configs() -> tuple[SignalConfig, PaperTradingConfig]:
    return SignalConfig(
        pressure_score_long_threshold=35.0,
        pressure_score_short_threshold=-35.0,
        min_high_low_ratio=1.5,
        cooldown_seconds=60.0,
        max_trades_per_day=3,
    ), PaperTradingConfig(
        risk_per_trade=0.01
    )


def _make_breadth(pressure_1m: float = 0.0, hl_ratio: float = 1.0, accel_1m: float = 0.0, lows_count: int = 0) -> BreadthState:
    bs = BreadthState()
    w1m = BreadthWindow(window_seconds=60)
    w1m.pressure_score = pressure_1m
    w1m.hl_ratio = hl_ratio
    w1m.acceleration = accel_1m
    w1m.lows_count = lows_count
    
    w30s = BreadthWindow(window_seconds=30)
    w30s.acceleration = accel_1m * 0.9

    bs.windows[60] = w1m
    bs.windows[30] = w30s
    bs.windows[300] = BreadthWindow(window_seconds=300)
    return bs


def _make_ema(bias: str = "ABOVE", is_valid: bool = True) -> EMAState:
    e = EMAState("SPY")
    e.bias = bias
    e.is_valid = is_valid
    e.ema_value = 100.0
    e.current_price = 105.0 if bias == "ABOVE" else 95.0
    return e


def _make_regime(regime_type: str = REGIME_BULLISH) -> RegimeState:
    r = RegimeState()
    r.regime = regime_type
    r.confidence = 0.8
    return r


class TestSignalEngine:

    def setup_method(self):
        sig_cfg, pt_cfg = _make_configs()
        self.logger = AuditLogger(max_events=10)
        self.engine = SignalEngine(sig_cfg, pt_cfg, self.logger)

    def test_paper_trading_disabled_returns_none(self):
        self.engine.set_paper_trading(False)
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_BULLISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "NONE"
        assert "paper_trading_disabled" in signal.invalidation_reason

    def test_kill_switch_active_returns_none(self):
        self.engine.activate_kill_switch()
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_BULLISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "NONE"
        assert "kill_switch_active" in signal.invalidation_reason

    def test_open_trade_returns_none(self):
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_BULLISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 1) # 1 open trade
        assert signal.direction == "NONE"
        assert "trade_already_open" in signal.invalidation_reason

    def test_max_trades_per_day_returns_none(self):
        self.engine._trades_today = 3 # Max is 3
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_BULLISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "NONE"
        assert "max_trades_reached" in signal.invalidation_reason

    def test_valid_long_signal(self):
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_BULLISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "LONG"
        assert signal.confidence_score > 0
        assert signal.risk_estimate == 100.0 # 1% of 10k
        assert self.engine.trades_today == 1

    def test_valid_short_signal(self):
        breadth = _make_breadth(pressure_1m=-50.0, hl_ratio=0.5, accel_1m=-1.0, lows_count=10)
        ema = _make_ema("BELOW")
        regime = _make_regime(REGIME_BEARISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "SHORT"
        assert signal.confidence_score > 0
        assert self.engine.trades_today == 1

    def test_cooldown_prevents_rapid_trades(self):
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_BULLISH)
        
        signal1 = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal1.direction == "LONG"
        
        # Immediate second evaluation should be blocked
        signal2 = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal2.direction == "NONE"
        assert "cooldown_active" in signal2.invalidation_reason

    def test_regime_filter_blocks_choppy(self):
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_CHOPPY)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "NONE"
        assert "regime_filter" in signal.invalidation_reason

    def test_invalid_ema_returns_none(self):
        breadth = _make_breadth(pressure_1m=50.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE", is_valid=False)
        regime = _make_regime(REGIME_BULLISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "NONE"
        assert "ema_insufficient_data" in signal.invalidation_reason

    def test_weak_pressure_returns_none(self):
        # Pressure threshold is 35, we give 30
        breadth = _make_breadth(pressure_1m=30.0, hl_ratio=2.0, accel_1m=1.0)
        ema = _make_ema("ABOVE")
        regime = _make_regime(REGIME_BULLISH)
        
        signal = self.engine.evaluate(breadth, ema, regime, 10000.0, 0)
        assert signal.direction == "NONE"
        assert any("Pressure Weak Positive" in fc for fc in signal.failed_conditions)
