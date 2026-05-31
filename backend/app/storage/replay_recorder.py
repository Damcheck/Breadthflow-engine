"""Replay Recorder — records ticks from the live/mock stream to a file."""
import json
import os
import time
import asyncio
import uuid
from typing import Optional
from app.models.tick import Tick
from app.engines.universe_manager import UniverseManager
from app.storage.replay_repository import REPLAY_DIR

class ReplayRecorder:
    def __init__(self, universe: UniverseManager, directory: str = REPLAY_DIR):
        self._universe = universe
        self._dir = directory
        self._is_recording = False
        self._file = None
        self._replay_id = ""
        self._start_time = 0.0
        self._tick_count = 0
        os.makedirs(self._dir, exist_ok=True)

    @property
    def is_recording(self) -> bool:
        return self._is_recording

    def start_recording(self) -> str:
        if self._is_recording:
            return self._replay_id

        self._replay_id = f"replay_{int(time.time())}_{str(uuid.uuid4())[:8]}"
        filepath = os.path.join(self._dir, f"{self._replay_id}.jsonl")
        self._start_time = time.time()
        self._tick_count = 0
        
        self._file = open(filepath, 'w')
        
        # Write temporary manifest (will be updated on stop)
        manifest = {
            "type": "manifest",
            "replay_id": self._replay_id,
            "version": "1.0",
            "seed": 0, # could be parameterized
            "start_time": self._start_time,
            "end_time": 0.0,
            "universe_size": self._universe.symbol_count,
            "primary_index": self._universe.primary_index,
            "tick_count": 0,
        }
        self._file.write(json.dumps(manifest) + "\n")
        self._file.flush()
        
        self._is_recording = True
        print(f"[RECORDER] Started recording to {filepath}")
        return self._replay_id

    def record_tick(self, tick: Tick):
        if not self._is_recording or not self._file:
            return
            
        data = {
            "type": "tick",
            "tick": tick.to_dict()
        }
        self._file.write(json.dumps(data) + "\n")
        self._tick_count += 1

    def stop_recording(self):
        if not self._is_recording or not self._file:
            return
            
        end_time = time.time()
        filepath = self._file.name
        self._file.close()
        self._file = None
        self._is_recording = False
        
        # We need to rewrite the manifest line at the top with final stats
        # Since it's the first line, we can read all, update first, write back.
        # This is fine for small/medium replay files.
        try:
            with open(filepath, 'r') as f:
                lines = f.readlines()
            
            if lines:
                manifest = json.loads(lines[0])
                manifest["end_time"] = end_time
                manifest["tick_count"] = self._tick_count
                lines[0] = json.dumps(manifest) + "\n"
                
                with open(filepath, 'w') as f:
                    f.writelines(lines)
            
            print(f"[RECORDER] Stopped recording. Total ticks: {self._tick_count}")
        except Exception as e:
            print(f"[RECORDER] Failed to finalize manifest: {e}")
