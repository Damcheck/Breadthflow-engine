"""Mock Market Data Engine — generates realistic streaming tick data."""
from __future__ import annotations
import asyncio
import random
import time
import math
from typing import AsyncGenerator, Optional
from app.models.tick import Tick
from app.models.config import MockDataConfig, UniverseConfig
from app.engines.universe_manager import UniverseManager


class MockMarketDataEngine:
    """
    Generates a continuous stream of realistic mock ticks.
    
    Features:
    - Mean-reverting random walk (Ornstein-Uhlenbeck process)
    - Index-linked drift (symbols correlated to index direction)
    - Occasional burst events (news simulation)
    - Bid/ask spread simulation
    - Volume simulation
    - Configurable speed multiplier
    """

    def __init__(self, config: MockDataConfig, universe: UniverseManager) -> None:
        self._config = config
        self._universe = universe
        self._running = False
        self._speed = config.simulation_speed
        # Current prices (live, separate from universe state)
        self._prices: dict[str, float] = {}
        self._trends: dict[str, float] = {}   # current drift direction per symbol
        self._tick_count = 0
        self._session_start = time.time()
        self._burst_active = False
        self._burst_end_ts = 0.0

    def initialize(self) -> None:
        """Seed prices from universe metadata."""
        for symbol in self._universe.get_symbols():
            meta = self._universe.get_meta(symbol)
            if meta:
                self._prices[symbol] = meta["base_price"]
                self._trends[symbol] = 0.0

    def _next_price(self, symbol: str) -> float:
        """Generate next price using mean-reverting random walk."""
        meta = self._universe.get_meta(symbol)
        if not meta:
            return self._prices.get(symbol, 100.0)

        current = self._prices[symbol]
        base = meta["base_price"]
        vol = meta["volatility"]

        # Check if burst event is active (wider moves)
        burst_multiplier = 3.0 if self._burst_active else 1.0

        # Ornstein-Uhlenbeck: mean reversion toward base price
        theta = 0.01   # mean reversion speed
        drift = theta * (base - current) / base

        # Index influence (primary index drives correlated moves)
        index_sym = self._universe.primary_index
        if symbol != index_sym and index_sym in self._prices:
            index_price = self._prices[index_sym]
            index_base = self._universe.get_meta(index_sym)["base_price"]
            index_drift = (index_price - index_base) / index_base
            drift += index_drift * 0.3  # 30% index correlation

        # Random shock
        shock = random.gauss(0, vol * burst_multiplier)

        new_price = current * (1.0 + drift + shock)
        new_price = max(new_price, 0.5)  # floor at $0.50
        self._prices[symbol] = round(new_price, 4)
        return self._prices[symbol]

    def _maybe_trigger_burst(self) -> None:
        """Randomly trigger burst events (simulating news/spikes)."""
        now = time.time()
        if not self._burst_active and random.random() < 0.002:  # 0.2% per tick cycle
            self._burst_active = True
            self._burst_end_ts = now + random.uniform(3.0, 8.0)
        if self._burst_active and now > self._burst_end_ts:
            self._burst_active = False

    def _make_tick(self, symbol: str) -> Tick:
        price = self._next_price(symbol)
        meta = self._universe.get_meta(symbol)
        spread_pct = 0.0005  # 5bps spread
        half_spread = price * spread_pct / 2
        bid = round(price - half_spread, 4)
        ask = round(price + half_spread, 4)
        volume = random.randint(100, 5000)
        return Tick(
            symbol=symbol,
            price=price,
            timestamp=time.time(),
            prev_close=meta["prev_close"] if meta else price,
            session_high=price,    # actual session high tracked by HighLowDetector
            session_low=price,
            bid=bid,
            ask=ask,
            volume=volume,
        )

    async def stream(self) -> AsyncGenerator[Tick, None]:
        """
        Async generator that yields ticks continuously.
        Each cycle updates a random subset of symbols.
        """
        self._running = True
        symbols = self._universe.get_symbols()
        base_interval = 1.0 / (self._config.tick_rate_hz * max(self._speed, 0.1))

        while self._running:
            self._maybe_trigger_burst()
            self._tick_count += 1

            # Pick symbols_per_tick random symbols to update this cycle
            n = min(self._config.symbols_per_tick, len(symbols))
            chosen = random.sample(symbols, n)

            for symbol in chosen:
                yield self._make_tick(symbol)

            # Also always tick the primary index and group indices
            for idx_sym in [self._universe.primary_index] + list(self._universe._config.groups):
                if idx_sym not in chosen and idx_sym in self._prices:
                    yield self._make_tick(idx_sym)

            await asyncio.sleep(base_interval)

    def stop(self) -> None:
        self._running = False

    def set_speed(self, speed: float) -> None:
        self._speed = max(0.1, min(50.0, speed))

    @property
    def tick_count(self) -> int:
        return self._tick_count

    @property
    def is_burst_active(self) -> bool:
        return self._burst_active

    @property
    def uptime_seconds(self) -> float:
        return time.time() - self._session_start
