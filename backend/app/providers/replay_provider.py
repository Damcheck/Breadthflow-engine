"""Replay Market Data Provider — streams from a jsonl file."""
import asyncio
import json
import time
from typing import AsyncGenerator, List, Dict
from app.providers.base_provider import MarketDataProvider
from app.models.tick import Tick

class ReplayProvider(MarketDataProvider):
    def __init__(self, cfg):
        self.cfg = cfg
        self._connected = False
        self._subs = set()
        self._file_path = cfg.replay.file
        self._speed = cfg.replay.speed_multiplier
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
        with open(self._file_path, "r") as f:
            first_tick_ts = None
            start_wall_time = time.time()
            
            for line in f:
                if not self._connected:
                    break
                    
                data = json.loads(line)
                if data["type"] == "manifest":
                    continue
                if data["type"] == "tick":
                    tick_data = data["tick"]
                    if tick_data["symbol"] not in self._subs:
                        continue

                    # Respect replay timing
                    ts = tick_data["timestamp"]
                    if first_tick_ts is None:
                        first_tick_ts = ts
                    else:
                        elapsed_sim = ts - first_tick_ts
                        elapsed_wall = (time.time() - start_wall_time) * self._speed
                        if elapsed_sim > elapsed_wall:
                            await asyncio.sleep((elapsed_sim - elapsed_wall) / self._speed)
                    
                    self._seq += 1
                    t = Tick(
                        symbol=tick_data["symbol"],
                        price=tick_data["price"],
                        timestamp=ts,
                        prev_close=tick_data.get("prev_close", 0.0),
                        bid=tick_data.get("bid"),
                        ask=tick_data.get("ask"),
                        volume=tick_data.get("volume"),
                        provider="replay",
                        sequence_id=self._seq
                    )
                    yield t

    def get_status(self) -> Dict[str, any]:
        return {
            "connected": self._connected,
            "subscriptions": len(self._subs),
            "provider": "replay"
        }

    def get_latency(self) -> float:
        return 0.0

    def get_error_state(self) -> str | None:
        return None
