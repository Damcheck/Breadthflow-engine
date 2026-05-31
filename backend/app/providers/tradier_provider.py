"""Tradier API Provider Adapter (Placeholder)."""
import os
from typing import AsyncGenerator, List, Dict
from app.providers.base_provider import MarketDataProvider
from app.models.tick import Tick

class TradierProvider(MarketDataProvider):
    def __init__(self, cfg):
        self.cfg = cfg
        self._connected = False
        self._api_key = os.environ.get("TRADIER_API_KEY", "")

    async def connect(self) -> bool:
        if not self.cfg.live.live_market_data_enabled:
            raise ValueError("Live market data is disabled in config.")
        if not self._api_key:
            raise ValueError("TRADIER_API_KEY is missing.")
        self._connected = True
        return True

    async def disconnect(self) -> None:
        self._connected = False

    async def subscribe(self, symbols: List[str]) -> bool:
        return True

    async def unsubscribe(self, symbols: List[str]) -> bool:
        return True

    async def stream_ticks(self) -> AsyncGenerator[Tick, None]:
        # Placeholder for real streaming logic
        while self._connected:
            import asyncio
            await asyncio.sleep(1)
            yield None # type: ignore

    def get_status(self) -> Dict[str, any]:
        return {"connected": self._connected, "provider": "tradier"}

    def get_latency(self) -> float:
        return 0.0

    def get_error_state(self) -> str | None:
        return None
