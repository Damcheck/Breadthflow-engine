"""Tests for config validation — ensures invalid configs are rejected cleanly."""
from __future__ import annotations
import pytest
from app.models.config import AppConfig, load_config


class TestConfigValidation:

    def _base(self) -> AppConfig:
        """Return a valid default config."""
        return AppConfig()

    def test_default_config_is_valid(self):
        cfg = self._base()
        cfg.validate()  # must not raise

    def test_negative_slippage_rejected(self):
        cfg = self._base()
        cfg.paper_trading.slippage_bps = -1.0
        with pytest.raises(ValueError, match="slippage_bps"):
            cfg.validate()

    def test_zero_max_daily_loss_rejected(self):
        cfg = self._base()
        cfg.paper_trading.max_daily_loss = 0.0
        with pytest.raises(ValueError, match="max_daily_loss"):
            cfg.validate()

    def test_zero_starting_balance_rejected(self):
        cfg = self._base()
        cfg.paper_trading.starting_balance = 0.0
        with pytest.raises(ValueError, match="starting_balance"):
            cfg.validate()

    def test_invalid_pressure_long_threshold_zero(self):
        cfg = self._base()
        cfg.signals.pressure_score_long_threshold = 0.0
        with pytest.raises(ValueError, match="pressure_score_long_threshold"):
            cfg.validate()

    def test_invalid_pressure_long_threshold_above_100(self):
        cfg = self._base()
        cfg.signals.pressure_score_long_threshold = 101.0
        with pytest.raises(ValueError, match="pressure_score_long_threshold"):
            cfg.validate()

    def test_invalid_pressure_short_threshold_zero(self):
        cfg = self._base()
        cfg.signals.pressure_score_short_threshold = 0.0
        with pytest.raises(ValueError, match="pressure_score_short_threshold"):
            cfg.validate()

    def test_invalid_pressure_short_threshold_positive(self):
        cfg = self._base()
        cfg.signals.pressure_score_short_threshold = 10.0
        with pytest.raises(ValueError, match="pressure_score_short_threshold"):
            cfg.validate()

    def test_negative_cooldown_rejected(self):
        cfg = self._base()
        cfg.signals.cooldown_seconds = -5.0
        with pytest.raises(ValueError, match="cooldown_seconds"):
            cfg.validate()

    def test_ema_period_one_rejected(self):
        cfg = self._base()
        cfg.ema.period = 1
        with pytest.raises(ValueError, match="ema.period"):
            cfg.validate()

    def test_negative_debounce_rejected(self):
        cfg = self._base()
        cfg.breadth.debounce_ticks = -1
        with pytest.raises(ValueError, match="debounce_ticks"):
            cfg.validate()

    def test_load_config_no_file_returns_defaults(self):
        cfg = load_config(None)
        assert cfg.paper_trading.starting_balance == 10_000.0
        assert cfg.signals.pressure_score_long_threshold == 35.0

    def test_load_config_missing_path_returns_defaults(self):
        cfg = load_config("/nonexistent/path/config.yaml")
        assert isinstance(cfg, AppConfig)
