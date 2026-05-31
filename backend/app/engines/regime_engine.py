"""Regime Engine — classifies market regime from breadth + EMA state."""
from __future__ import annotations
import time
from app.models.breadth import BreadthState
from app.engines.ema_engine import EMAState
from app.models.config import RegimeConfig


REGIME_BULLISH = "BULLISH"
REGIME_BEARISH = "BEARISH"
REGIME_CHOPPY = "CHOPPY"
REGIME_NEUTRAL = "NEUTRAL"
REGIME_HIGH_VOL = "HIGH_VOL_UNSTABLE"
REGIME_LOW_LIQ = "LOW_LIQUIDITY"


class RegimeState:
    __slots__ = ["regime", "confidence", "timestamp", "reason", "prev_regime"]

    def __init__(self) -> None:
        self.regime: str = REGIME_NEUTRAL
        self.confidence: float = 0.0
        self.timestamp: float = 0.0
        self.reason: str = "initializing"
        self.prev_regime: str = REGIME_NEUTRAL

    def to_dict(self) -> dict:
        return {
            "regime": self.regime,
            "confidence": round(self.confidence, 4),
            "timestamp": self.timestamp,
            "reason": self.reason,
            "prev_regime": self.prev_regime,
        }


class RegimeEngine:
    """
    Classifies market into one of 6 regimes using a priority decision tree.
    
    Priority order (highest wins):
    1. LOW_LIQUIDITY   — not enough tick rate
    2. HIGH_VOL        — burst + volatility spike
    3. BULLISH         — strong positive breadth + EMA above
    4. BEARISH         — strong negative breadth + EMA below  
    5. CHOPPY          — mixed signals
    6. NEUTRAL         — low pressure, no clear direction
    """

    def __init__(self, config: RegimeConfig) -> None:
        self._config = config
        self._state = RegimeState()
        self._last_tick_rate: float = 0.0
        self._proposed_regime: str = REGIME_NEUTRAL
        self._proposed_since: float = 0.0

    def classify(self, breadth: BreadthState, ema: EMAState, tick_rate_hz: float) -> RegimeState:
        self._last_tick_rate = tick_rate_hz
        now = time.time()

        w1m = breadth.get_window(60)
        w30s = breadth.get_window(30)
        pressure = w1m.pressure_score
        accel_1m = w1m.acceleration
        accel_30s = w30s.acceleration
        burst = w1m.burst_detected or w30s.burst_detected
        ema_bias = ema.bias if ema.is_valid else "INSUFFICIENT_DATA"

        prev = self._state.regime

        # ---------------------------------------------------------
        # Proposed new regime logic
        # ---------------------------------------------------------
        proposed_regime = REGIME_NEUTRAL
        reason = ""
        confidence = 0.5

        # Rule 1: Low liquidity
        if tick_rate_hz < self._config.min_tick_rate_hz:
            proposed_regime = REGIME_LOW_LIQ
            reason = f"tick_rate={tick_rate_hz:.2f}Hz below min={self._config.min_tick_rate_hz}"
            confidence = 0.9

        # Rule 2: High volatility burst
        elif burst and abs(pressure) > 60:
            proposed_regime = REGIME_HIGH_VOL
            reason = f"burst=True pressure={pressure:.1f}"
            confidence = 0.85

        # Rule 3 & 4 with Hysteresis
        else:
            is_bullish_enter = (pressure >= self._config.bullish_pressure_enter and ema_bias == "ABOVE" and accel_1m >= 0)
            is_bullish_maintain = (prev == REGIME_BULLISH and pressure >= self._config.bullish_pressure_exit and ema_bias == "ABOVE")
            
            is_bearish_enter = (pressure <= self._config.bearish_pressure_enter and ema_bias == "BELOW" and accel_1m <= 0)
            is_bearish_maintain = (prev == REGIME_BEARISH and pressure <= self._config.bearish_pressure_exit and ema_bias == "BELOW")

            if is_bullish_enter or is_bullish_maintain:
                confidence = min(1.0, (pressure / 100.0) * 0.7 + (0.3 if accel_30s > 0 else 0.1))
                proposed_regime = REGIME_BULLISH
                reason = f"pressure={pressure:.1f} ema=ABOVE accel_1m={accel_1m:.1f}"
            
            elif is_bearish_enter or is_bearish_maintain:
                confidence = min(1.0, (abs(pressure) / 100.0) * 0.7 + (0.3 if accel_30s < 0 else 0.1))
                proposed_regime = REGIME_BEARISH
                reason = f"pressure={pressure:.1f} ema=BELOW accel_1m={accel_1m:.1f}"
            
            # Choppy (conflicting signals)
            elif abs(pressure) < self._config.choppy_pressure_band or (
                ema_bias == "ABOVE" and pressure < 0
            ) or (
                ema_bias == "BELOW" and pressure > 0
            ):
                proposed_regime = REGIME_CHOPPY
                confidence = 0.6
                reason = f"pressure={pressure:.1f} ema={ema_bias} conflicting"
            
            # Neutral
            else:
                proposed_regime = REGIME_NEUTRAL
                confidence = 0.5
                reason = f"pressure={pressure:.1f} ema={ema_bias} no clear signal"

        # ---------------------------------------------------------
        # Time Gating (Hysteresis)
        # ---------------------------------------------------------
        if self._proposed_since == 0.0:
            self._proposed_regime = proposed_regime
            self._proposed_since = now

        if proposed_regime != self._proposed_regime:
            self._proposed_regime = proposed_regime
            self._proposed_since = now

        # Only switch actual regime if the proposed regime has persisted for N seconds
        # Or if it's an emergency regime (LOW_LIQ, HIGH_VOL)
        is_emergency = proposed_regime in (REGIME_LOW_LIQ, REGIME_HIGH_VOL)
        persisted_long_enough = (now - self._proposed_since) >= self._config.regime_persistence_seconds

        self._state.prev_regime = self._state.regime
        if is_emergency or persisted_long_enough:
            self._state.regime = proposed_regime
            self._state.reason = reason
        
        # Always update confidence and timestamp
        self._state.confidence = confidence
        self._state.timestamp = now

        return self._state

    def get_state(self) -> RegimeState:
        return self._state

    def did_regime_change(self) -> bool:
        return self._state.regime != self._state.prev_regime
