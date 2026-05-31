"""Shared test fixtures for BreadthFlow Engine tests."""
import pytest
from app.models.config import AppConfig, BreadthConfig, EMAConfig, SignalConfig, PaperTradingConfig, RegimeConfig
from app.core.logging import AuditLogger


@pytest.fixture
def logger():
    return AuditLogger(max_events=100)


@pytest.fixture
def breadth_cfg():
    return BreadthConfig(
        windows_seconds=[30, 60, 300, 1200],
        burst_threshold=10.0,
        min_price_move_for_new_hl=0.05,
        debounce_ticks=2,
    )


@pytest.fixture
def ema_cfg():
    return EMAConfig(period=5, timeframe="1m")


@pytest.fixture
def signal_cfg():
    return SignalConfig(
        pressure_score_long_threshold=30.0,
        pressure_score_short_threshold=-30.0,
        min_high_low_ratio=1.5,
        cooldown_seconds=0.0,   # no cooldown in tests
        max_trades_per_day=100,
    )


@pytest.fixture
def pt_cfg():
    return PaperTradingConfig(
        starting_balance=10_000.0,
        risk_per_trade=0.01,
        slippage_bps=5.0,
        commission_per_trade=1.50,
        max_daily_loss=500.0,
        stop_loss_pct=0.005,
        take_profit_pct=0.010,
        trailing_stop_pct=0.003,
    )


@pytest.fixture
def regime_cfg():
    return RegimeConfig(
        bullish_pressure_min=40.0,
        bearish_pressure_max=-40.0,
        choppy_pressure_band=20.0,
        min_tick_rate_hz=0.5,
    )
