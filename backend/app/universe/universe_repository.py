"""Manages the active universe of symbols."""
import os
from typing import List, Dict
from app.universe.universe_loader import UniverseLoader, UniverseSymbol

class UniverseRepository:
    def __init__(self, config):
        self.config = config
        base_dir = os.path.dirname(__file__)
        self.loader = UniverseLoader(os.path.join(base_dir, "universes"))
        self._active_symbols: Dict[str, UniverseSymbol] = {}
        self._load_active_universes()

    def _load_active_universes(self):
        self._active_symbols.clear()
        for u in self.config.universe.groups:
            symbols = self.loader.load(u)
            for s in symbols:
                if s.active:
                    self._active_symbols[s.symbol] = s

    def get_all_symbols(self) -> List[str]:
        return list(self._active_symbols.keys())

    def get_symbol_info(self, symbol: str) -> UniverseSymbol | None:
        return self._active_symbols.get(symbol)

    def reload(self):
        self._load_active_universes()
