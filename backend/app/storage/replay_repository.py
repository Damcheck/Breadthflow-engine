"""Replay Repository — manages saved replay files and their manifests."""
import json
import os
import glob
from dataclasses import dataclass, asdict
from typing import List, Optional

REPLAY_DIR = os.path.join(os.path.dirname(__file__), "../../../data/replays")

@dataclass
class ReplayManifest:
    replay_id: str
    version: str
    seed: int
    start_time: float
    end_time: float
    universe_size: int
    primary_index: str
    tick_count: int
    file_path: str

    def to_dict(self):
        return asdict(self)

class ReplayRepository:
    def __init__(self, directory: str = REPLAY_DIR):
        self._dir = directory
        os.makedirs(self._dir, exist_ok=True)

    def list_replays(self) -> List[ReplayManifest]:
        """Scans the replay directory and reads manifests from the first line of each .jsonl."""
        replays = []
        pattern = os.path.join(self._dir, "*.jsonl")
        for filepath in glob.glob(pattern):
            try:
                with open(filepath, 'r') as f:
                    first_line = f.readline()
                    if not first_line:
                        continue
                    
                    data = json.loads(first_line)
                    if data.get("type") == "manifest":
                        replays.append(ReplayManifest(
                            replay_id=data["replay_id"],
                            version=data.get("version", "1.0"),
                            seed=data.get("seed", 0),
                            start_time=data.get("start_time", 0.0),
                            end_time=data.get("end_time", 0.0),
                            universe_size=data.get("universe_size", 0),
                            primary_index=data.get("primary_index", ""),
                            tick_count=data.get("tick_count", 0),
                            file_path=filepath
                        ))
            except Exception as e:
                print(f"Error reading replay {filepath}: {e}")
        
        # Sort by start_time descending
        return sorted(replays, key=lambda r: r.start_time, reverse=True)

    def get_replay(self, replay_id: str) -> Optional[ReplayManifest]:
        for r in self.list_replays():
            if r.replay_id == replay_id:
                return r
        return None
