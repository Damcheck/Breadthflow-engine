"""Mock Market Data Provider — generates synthetic ticks."""
import asyncio
import time
from typing import AsyncGenerator, List, Dict
from app.providers.base_provider import MarketDataProvider
from app.models.tick import Tick

class MockProvider(MarketDataProvider):
    def __init__(self, cfg):
        self.cfg = cfg
        self._connected = False
        self._subs = set()
        self._seq = 0

    async def connect(self) -> bool:
        self._connected = True
        return True

    async def disconnect(self) -> None:
        self._connected = False

    async def subscribe(self, symbols: List[str]) -> bool:
        self._subs.update(symbols)
        return True

    async def unsubscribe(self, symbols: List[str]) -> bool:
        for sym in symbols:
            self._subs.discard(sym)
        return True

    async def stream_ticks(self) -> AsyncGenerator[Tick, None]:
        hz = self.cfg.mock_data.tick_rate_hz
        sleep_time = (1.0 / hz) / self.cfg.mock_data.simulation_speed
        batch_size = self.cfg.mock_data.symbols_per_tick

        while self._connected:
            await asyncio.sleep(sleep_time)
            if not self._subs:
                continue
                
            active = list(self._subs)
            import random
            batch = random.sample(active, min(batch_size, len(active)))
            
            ts = time.time()
            for sym in batch:
                self._seq += 1
                # Use the existing mock logic to generate price
                # For this adapter, we will just use basic mock logic
                px = 100.0 + (random.random() - 0.5)
                
                t = Tick(
                    symbol=sym,
                    price=px,
                    timestamp=ts,
                    prev_close=100.0,
                    bid=px - 0.01,
                    ask=px + 0.01,
                    volume=100,
                    provider="mock",
                    sequence_id=self._seq
                )
                yield t

    def get_status(self) -> Dict[str, any]:
        return {
            "connected": self._connected,
            "subscriptions": len(self._subs),
            "provider": "mock"
        }

    def get_latency(self) -> float:
        return 1.5  # Mock latency

    def get_error_state(self) -> str | None:
        return None
