"""High/Low Detector — detects session new highs and lows per symbol."""
from __future__ import annotations
import time
from typing import Optional
from app.models.symbol_state import SymbolState, HighLowEvent
from app.models.tick import Tick
from app.models.config import BreadthConfig
from app.core.logging import AuditLogger


class HighLowDetector:
    """
    Tracks session high/low for each symbol.
    Emits HighLowEvent when a genuine new extreme is hit.
    Debounce prevents rapid-fire duplicates on noisy ticks.
    """

    def __init__(self, config: BreadthConfig, logger: AuditLogger) -> None:
        self._config = config
        self._logger = logger
        self._states: dict[str, SymbolState] = {}
        # Debounce: track consecutive tick count since last H/L event
        self._ticks_since_high: dict[str, int] = {}
        self._ticks_since_low: dict[str, int] = {}

    def get_or_create_state(self, symbol: str) -> SymbolState:
        if symbol not in self._states:
            self._states[symbol] = SymbolState(symbol=symbol)
            self._ticks_since_high[symbol] = self._config.debounce_ticks + 1
            self._ticks_since_low[symbol] = self._config.debounce_ticks + 1
        return self._states[symbol]

    def on_tick(self, tick: Tick) -> Optional[HighLowEvent]:
        """
        Process a tick. Returns a HighLowEvent if a new session extreme is detected,
        or None otherwise.
        """
        state = self.get_or_create_state(tick.symbol)

        # Initialise on first tick
        if state.last_tick_ts == 0.0:
            state.prev_close = tick.prev_close
            state.last_price = tick.price
            state.session_high = tick.price
            state.session_low = tick.price
            state.last_tick_ts = tick.timestamp
            return None

        state.last_price = tick.price
        state.last_tick_ts = tick.timestamp
        state.tick_count += 1
        if tick.volume:
            state.volume += tick.volume

        # Increment debounce counters
        self._ticks_since_high[tick.symbol] += 1
        self._ticks_since_low[tick.symbol] += 1

        # Check for new HIGH
        min_move = self._config.min_price_move_for_new_hl
        if tick.price > state.session_high + min_move:
            debounce_ticks_ok = self._ticks_since_high[tick.symbol] > self._config.debounce_ticks
            debounce_time_ok = (tick.timestamp - state.last_high_ts) > self._config.min_seconds_between_events
            if debounce_ticks_ok and debounce_time_ok:
                state.session_high = tick.price
                state.session_high_count += 1
                state.last_high_ts = tick.timestamp
                self._ticks_since_high[tick.symbol] = 0
                event = HighLowEvent(
                    event_type="HIGH",
                    symbol=tick.symbol,
                    price=tick.price,
                    timestamp=tick.timestamp,
                    count=state.session_high_count,
                )
                self._logger.log_event(
                    "NEW_HIGH",
                    f"NEW HIGH {tick.symbol} @ {tick.price:.2f} (#{state.session_high_count})",
                    {"symbol": tick.symbol, "price": tick.price, "count": state.session_high_count},
                )
                return event
            else:
                # Update session high silently (no event, just tracking)
                state.session_high = tick.price

        # Check for new LOW
        elif tick.price < state.session_low - min_move:
            debounce_ticks_ok = self._ticks_since_low[tick.symbol] > self._config.debounce_ticks
            debounce_time_ok = (tick.timestamp - state.last_low_ts) > self._config.min_seconds_between_events
            if debounce_ticks_ok and debounce_time_ok:
                state.session_low = tick.price
                state.session_low_count += 1
                state.last_low_ts = tick.timestamp
                self._ticks_since_low[tick.symbol] = 0
                event = HighLowEvent(
                    event_type="LOW",
                    symbol=tick.symbol,
                    price=tick.price,
                    timestamp=tick.timestamp,
                    count=state.session_low_count,
                )
                self._logger.log_event(
                    "NEW_LOW",
                    f"NEW LOW  {tick.symbol} @ {tick.price:.2f} (#{state.session_low_count})",
                    {"symbol": tick.symbol, "price": tick.price, "count": state.session_low_count},
                )
                return event
            else:
                state.session_low = tick.price

        return None

    def get_state(self, symbol: str) -> Optional[SymbolState]:
        return self._states.get(symbol)

    def get_all_states(self) -> dict[str, SymbolState]:
        return self._states

    def get_top_highs(self, n: int = 50) -> list[dict]:
        """Return top N symbols by session high count."""
        states = [s for s in self._states.values() if s.session_high_count > 0]
        states.sort(key=lambda s: s.session_high_count, reverse=True)
        return [
            {
                "symbol": s.symbol,
                "count": s.session_high_count,
                "price": round(s.last_price, 4),
                "pct_change": round(s.pct_change, 4),
                "last_ts": s.last_high_ts,
            }
            for s in states[:n]
        ]

    def get_top_lows(self, n: int = 50) -> list[dict]:
        """Return top N symbols by session low count."""
        states = [s for s in self._states.values() if s.session_low_count > 0]
        states.sort(key=lambda s: s.session_low_count, reverse=True)
        return [
            {
                "symbol": s.symbol,
                "count": s.session_low_count,
                "price": round(s.last_price, 4),
                "pct_change": round(s.pct_change, 4),
                "last_ts": s.last_low_ts,
            }
            for s in states[:n]
        ]

    def reset(self) -> None:
        self._states.clear()
        self._ticks_since_high.clear()
        self._ticks_since_low.clear()
