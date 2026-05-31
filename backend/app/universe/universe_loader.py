"""Loads symbols from universe CSV files."""
import csv
import os
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class UniverseSymbol:
    symbol: str
    name: str = ""
    sector: str = "Unknown"
    weight: float = 0.0
    active: bool = True
    universe: str = ""

class UniverseLoader:
    def __init__(self, universes_dir: str):
        self.universes_dir = universes_dir

    def load(self, universe_name: str) -> List[UniverseSymbol]:
        """Load symbols from a specific universe CSV file."""
        file_path = os.path.join(self.universes_dir, f"{universe_name}.csv")
        symbols = []
        if not os.path.exists(file_path):
            return symbols

        with open(file_path, "r", newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                sym = row.get("symbol", "").strip().upper()
                if not sym:
                    continue
                symbols.append(
                    UniverseSymbol(
                        symbol=sym,
                        name=row.get("name", ""),
                        sector=row.get("sector", "Unknown"),
                        weight=float(row.get("weight", "0.0")),
                        active=row.get("active", "true").lower() == "true",
                        universe=universe_name
                    )
                )
        return symbols
