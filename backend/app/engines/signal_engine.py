"""Signal Engine — generates paper-trading signals from breadth + regime state."""
from __future__ import annotations
import time
from app.models.signal import Signal, BreadthSnapshot, EMASnapshot
from app.models.breadth import BreadthState
from app.engines.ema_engine import EMAState
from app.engines.regime_engine import RegimeState, REGIME_BULLISH, REGIME_BEARISH, REGIME_CHOPPY, REGIME_HIGH_VOL, REGIME_LOW_LIQ
from app.models.config import SignalConfig, PaperTradingConfig
from app.core.logging import AuditLogger


class SignalEngine:
    """
    Evaluates market conditions and generates LONG/SHORT signals for paper trading.
    Enforces: cooldown, max trades per day, kill-switch, regime filter.
    """

    def __init__(self, signal_cfg: SignalConfig, pt_cfg: PaperTradingConfig, logger: AuditLogger) -> None:
        self._signal_cfg = signal_cfg
        self._pt_cfg = pt_cfg
        self._logger = logger
        self._last_signal_ts: float = 0.0
        self._trades_today: int = 0
        self._kill_switch_active: bool = False
        self._paper_trading_enabled: bool = True

    def evaluate(
        self,
        breadth: BreadthState,
        ema: EMAState,
        regime: RegimeState,
        current_equity: float,
        open_trade_count: int,
    ) -> Signal:
        """
        Evaluates current market state and returns a Signal.
        direction will be "NONE" if no trade is warranted.
        """
        now = time.time()
        w30s = breadth.get_window(30)
        w1m = breadth.get_window(60)

        # Build snapshots
        breadth_snap = BreadthSnapshot(
            pressure_score_30s=w30s.pressure_score,
            pressure_score_1m=w1m.pressure_score,
            pressure_score_5m=breadth.get_window(300).pressure_score,
            highs_1m=w1m.highs_count,
            lows_1m=w1m.lows_count,
            hl_ratio_1m=w1m.hl_ratio,
            acceleration_30s=w30s.acceleration,
            acceleration_1m=w1m.acceleration,
            burst_detected=w1m.burst_detected,
        )
        ema_snap = EMASnapshot(
            symbol=ema.symbol,
            ema_value=ema.ema_value,
            current_price=ema.current_price,
            bias=ema.bias,
        )

        # Tracking truth conditions
        passed = []
        failed = []

        def check(condition: bool, pass_msg: str, fail_msg: str) -> bool:
            if condition:
                passed.append(pass_msg)
            else:
                failed.append(fail_msg)
            return condition

        def skip(reason: str, confidence: float = 0.0) -> Signal:
            self._logger.log_event("SIGNAL_SKIPPED", f"SKIPPED: {reason}", {"reason": reason}, level="DEBUG")
            return Signal(
                timestamp=now, direction="NONE",
                invalidation_reason=reason,
                breadth_snapshot=breadth_snap,
                ema_snapshot=ema_snap,
                regime=regime.regime,
                confidence_score=confidence,
                passed_conditions=passed,
                failed_conditions=failed,
            )

        # Global guards
        if not self._paper_trading_enabled:
            return skip("paper_trading_disabled")
        if self._kill_switch_active:
            return skip("kill_switch_active")
        if open_trade_count > 0:
            return skip("trade_already_open")
        if self._trades_today >= self._signal_cfg.max_trades_per_day:
            return skip(f"max_trades_reached:{self._trades_today}")

        # Cooldown check
        if now - self._last_signal_ts < self._signal_cfg.cooldown_seconds:
            remaining = self._signal_cfg.cooldown_seconds - (now - self._last_signal_ts)
            return skip(f"cooldown_active:{remaining:.0f}s_remaining")

        # Regime filters
        if regime.regime in (REGIME_CHOPPY, REGIME_HIGH_VOL, REGIME_LOW_LIQ):
            return skip(f"regime_filter:{regime.regime}")

        # EMA must be valid
        if not ema.is_valid:
            return skip("ema_insufficient_data")

        cfg = self._signal_cfg
        pressure_1m = w1m.pressure_score

        # Check conditions
        is_ema_above = check(ema.bias == "ABOVE", "EMA ABOVE", "EMA not ABOVE")
        is_ema_below = check(ema.bias == "BELOW", "EMA BELOW", "EMA not BELOW")
        is_pressure_long = check(pressure_1m >= cfg.pressure_score_long_threshold, "Pressure Strong Positive", "Pressure Weak Positive")
        is_pressure_short = check(pressure_1m <= cfg.pressure_score_short_threshold, "Pressure Strong Negative", "Pressure Weak Negative")
        is_ratio_long = check(w1m.hl_ratio >= cfg.min_high_low_ratio, "Ratio High", "Ratio Low")
        is_ratio_short = check(w1m.lows_count > 0 and w1m.hl_ratio <= (1.0 / max(cfg.min_high_low_ratio, 0.01)), "Ratio Low", "Ratio High")
        is_accel_pos = check(w30s.acceleration >= 0 and w1m.acceleration >= 0, "Acceleration Positive", "Acceleration Negative")
        is_accel_neg = check(w30s.acceleration <= 0 and w1m.acceleration <= 0, "Acceleration Negative", "Acceleration Positive")
        is_regime_bullish = check(regime.regime == REGIME_BULLISH, "Regime BULLISH", f"Regime {regime.regime}")
        is_regime_bearish = check(regime.regime == REGIME_BEARISH, "Regime BEARISH", f"Regime {regime.regime}")

        # ---- LONG CONDITIONS ----
        if is_ema_above and is_pressure_long and is_ratio_long and is_accel_pos and is_regime_bullish:
            confidence = min(1.0, (pressure_1m / 100.0) * regime.confidence)
            risk = current_equity * self._pt_cfg.risk_per_trade
            signal = Signal(
                timestamp=now,
                direction="LONG",
                entry_reason=f"breadth_long: pressure={pressure_1m:.1f} ema=ABOVE ratio={w1m.hl_ratio:.2f}",
                invalidation_reason="",
                breadth_snapshot=breadth_snap,
                ema_snapshot=ema_snap,
                regime=regime.regime,
                confidence_score=confidence,
                risk_estimate=risk,
                passed_conditions=passed,
                failed_conditions=failed,
            )
            self._last_signal_ts = now
            self._trades_today += 1
            self._logger.log_event("SIGNAL_LONG", f"SIGNAL LONG confidence={confidence:.2f} risk=${risk:.2f}", signal.to_dict())
            return signal

        # ---- SHORT CONDITIONS ----
        elif is_ema_below and is_pressure_short and is_ratio_short and is_accel_neg and is_regime_bearish:
            confidence = min(1.0, (abs(pressure_1m) / 100.0) * regime.confidence)
            risk = current_equity * self._pt_cfg.risk_per_trade
            signal = Signal(
                timestamp=now,
                direction="SHORT",
                entry_reason=f"breadth_short: pressure={pressure_1m:.1f} ema=BELOW ratio={w1m.hl_ratio:.2f}",
                invalidation_reason="",
                breadth_snapshot=breadth_snap,
                ema_snapshot=ema_snap,
                regime=regime.regime,
                confidence_score=confidence,
                risk_estimate=risk,
                passed_conditions=passed,
                failed_conditions=failed,
            )
            self._last_signal_ts = now
            self._trades_today += 1
            self._logger.log_event("SIGNAL_SHORT", f"SIGNAL SHORT confidence={confidence:.2f} risk=${risk:.2f}", signal.to_dict())
            return signal

        # No conditions met
        return skip("conditions_not_met")

    def activate_kill_switch(self) -> None:
        self._kill_switch_active = True
        self._logger.log_event("KILL_SWITCH", "KILL SWITCH ACTIVATED — max daily loss hit", {})

    def reset_session(self) -> None:
        self._trades_today = 0
        self._kill_switch_active = False
        self._last_signal_ts = 0.0

    def set_paper_trading(self, enabled: bool) -> None:
        self._paper_trading_enabled = enabled

    @property
    def trades_today(self) -> int:
        return self._trades_today

    @property
    def is_kill_switch_active(self) -> bool:
        return self._kill_switch_active
