"""EMA Engine — tracks exponential moving average for index symbols."""
from __future__ import annotations
from collections import deque
from app.models.config import EMAConfig


class EMAState:
    __slots__ = ["symbol", "ema_value", "current_price", "bias", "tick_count", "is_valid"]

    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.ema_value: float = 0.0
        self.current_price: float = 0.0
        self.bias: str = "INSUFFICIENT_DATA"
        self.tick_count: int = 0
        self.is_valid: bool = False

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "ema_value": round(self.ema_value, 4),
            "current_price": round(self.current_price, 4),
            "bias": self.bias,
            "tick_count": self.tick_count,
            "is_valid": self.is_valid,
        }


class EMAEngine:
    """
    Calculates EMA for a given index symbol.
    Uses standard exponential smoothing: EMA_t = price * k + EMA_{t-1} * (1-k)
    where k = 2 / (period + 1)
    """
    BIAS_THRESHOLD_PCT = 0.001  # 0.1% buffer to avoid neutral chop near EMA

    def __init__(self, config: EMAConfig) -> None:
        self._config = config
        self._period = config.period
        self._k = 2.0 / (self._period + 1)
        self._states: dict[str, EMAState] = {}
        self._price_buffers: dict[str, deque] = {}

    def on_tick(self, symbol: str, price: float, timestamp: float) -> EMAState:
        """Update EMA for symbol with new price. Returns updated EMAState."""
        if symbol not in self._states:
            self._states[symbol] = EMAState(symbol)
            self._price_buffers[symbol] = deque(maxlen=self._period * 3)

        state = self._states[symbol]
        buf = self._price_buffers[symbol]
        buf.append(price)
        state.current_price = price
        state.tick_count += 1

        if not state.is_valid:
            if len(buf) >= self._period:
                # Seed EMA with SMA of first `period` prices
                state.ema_value = sum(list(buf)[:self._period]) / self._period
                state.is_valid = True
                state.bias = self._compute_bias(price, state.ema_value)
        else:
            # Standard EMA update
            state.ema_value = price * self._k + state.ema_value * (1 - self._k)
            state.bias = self._compute_bias(price, state.ema_value)

        return state

    def _compute_bias(self, price: float, ema: float) -> str:
        if ema == 0:
            return "INSUFFICIENT_DATA"
        pct_diff = (price - ema) / ema
        if pct_diff > self.BIAS_THRESHOLD_PCT:
            return "ABOVE"
        elif pct_diff < -self.BIAS_THRESHOLD_PCT:
            return "BELOW"
        else:
            return "NEUTRAL"

    def get_state(self, symbol: str) -> EMAState:
        return self._states.get(symbol, EMAState(symbol))

    def reset(self) -> None:
        self._states.clear()
        self._price_buffers.clear()
