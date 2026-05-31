"""Replay Engine — streams historical ticks from a JSONL file."""
from __future__ import annotations
import json
import time
import asyncio
import os
from typing import AsyncGenerator
from app.models.tick import Tick
from app.models.config import ReplayConfig


class ReplayEngine:
    """Reads ticks from a JSONL file and yields them, preserving original time gaps (scaled by speed)."""

    def __init__(self, config: ReplayConfig) -> None:
        self._config = config
        self._is_running = False
        self._speed_multiplier = config.speed_multiplier
        self._file_path = config.file

    def set_speed(self, multiplier: float) -> None:
        self._speed_multiplier = max(0.1, multiplier)

    def stop(self) -> None:
        self._is_running = False

    async def stream(self, headless: bool = False) -> AsyncGenerator[Tick, None]:
        """Yields ticks from the replay file. If headless=True, yields as fast as possible."""
        if not os.path.exists(self._file_path):
            print(f"[REPLAY] File not found: {self._file_path}")
            return

        self._is_running = True
        first_tick_file_ts = 0.0
        first_tick_real_ts = 0.0

        print(f"[REPLAY] Starting replay from {self._file_path} (headless={headless}, speed={self._speed_multiplier}x)")

        with open(self._file_path, "r") as f:
            for line in f:
                if not self._is_running:
                    break
                
                try:
                    data = json.loads(line)
                    if data.get("type") == "manifest":
                        continue
                    if data.get("type") == "tick":
                        tick_data = data["tick"]
                    else:
                        tick_data = data # fallback to old format
                        
                    tick = Tick(**tick_data)
                except Exception as e:
                    print(f"[REPLAY] Corrupt line: {e}")
                    continue

                if first_tick_file_ts == 0.0:
                    first_tick_file_ts = tick.timestamp
                    first_tick_real_ts = time.time()
                elif not headless:
                    # Calculate how long we should wait
                    elapsed_file = tick.timestamp - first_tick_file_ts
                    elapsed_real = time.time() - first_tick_real_ts
                    
                    target_real_elapsed = elapsed_file / self._speed_multiplier
                    sleep_time = target_real_elapsed - elapsed_real
                    
                    if sleep_time > 0:
                        await asyncio.sleep(sleep_time)

                # Update timestamp to NOW so engines don't think data is stale (only if NOT headless)
                # In headless backtesting, we want to use the historical timestamps exactly as they were!
                if not headless:
                    tick.timestamp = time.time()
                    
                yield tick

        print("[REPLAY] Replay finished.")


def generate_sample_session() -> None:
    """Utility to generate a sample session using the MockMarketDataEngine for testing."""
    print("Generating sample_session.jsonl...")
    
    # We will import the mock engine, generate N ticks, and save them.
    from app.engines.mock_market_data import MockMarketDataEngine
    from app.engines.universe_manager import UniverseManager
    from app.models.config import MockDataConfig, UniverseConfig
    import os

    cfg = MockDataConfig(tick_rate_hz=100.0, symbols_per_tick=10)
    uni = UniverseManager(UniverseConfig(size=100))
    engine = MockMarketDataEngine(cfg, uni)

    os.makedirs("data/replay", exist_ok=True)
    
    async def _run():
        count = 0
        with open("data/replay/sample_session.jsonl", "w") as f:
            async for tick in engine.stream():
                f.write(json.dumps(tick.to_dict()) + "\n")
                count += 1
                if count >= 5000:  # Save 5000 ticks
                    engine.stop()
                    break
        print(f"Saved {count} ticks to data/replay/sample_session.jsonl")

    asyncio.run(_run())

if __name__ == "__main__":
    generate_sample_session()
