"""Universe Manager — symbol registry, state map, group membership."""
from __future__ import annotations
import random
from typing import Optional
from app.models.symbol_state import SymbolState
from app.models.config import UniverseConfig


# Sector groupings with realistic price ranges (for mock generation)
SECTOR_TEMPLATES = [
    # (sector_name, symbols, price_range)
    ("TECH",    ["AAPL","MSFT","NVDA","GOOGL","META","AMZN","AMD","INTC","QCOM","MU",
                 "AVGO","TSM","AMAT","KLAC","LRCX","ASML","MRVL","ORCL","CRM","ADBE",
                 "SNPS","CDNS","ANSS","KEYS","ONTO","CRUS","SLAB","SWKS","QRVO","MPWR"], (50, 900)),
    ("FINANCE", ["JPM","BAC","WFC","GS","MS","C","BLK","SCHW","AXP","V",
                 "MA","COF","DFS","SYF","PNC","USB","TFC","FITB","HBAN","RF",
                 "KEY","CFG","ZION","CMA","MTB","WTFC","PPBI","BOKF","CVBF","NBTB"], (20, 600)),
    ("ENERGY",  ["XOM","CVX","SLB","EOG","PXD","COP","MPC","PSX","VLO","HES",
                 "HAL","BKR","DVN","FANG","APA","OXY","MRO","CTRA","SM","AR",
                 "CHRD","CNX","GPOR","SWN","EQT","RRC","CRK","MNRL","VTLE","PHX"], (10, 150)),
    ("HEALTH",  ["JNJ","UNH","PFE","ABBV","MRK","BMY","AMGN","GILD","BIIB","REGN",
                 "VRTX","SGEN","INCY","ALNY","MRNA","BNTX","DVAX","ARNA","HALO","PCVX",
                 "ELV","CVS","HUM","CI","CNC","MOH","HCA","THC","UHS","SEM"], (15, 800)),
    ("CONSUMER",["AMZN","WMT","COST","TGT","HD","LOW","MCD","SBUX","NKE","TJX",
                 "ROST","DLTR","DG","KR","ACI","SFM","CASY","WEIS","INGR","CPB",
                 "HSY","MKC","CAG","SJM","KHC","GIS","K","TSN","HRL","POST"], (20, 400)),
    ("INDICES", ["SPY","QQQ","IWM","DIA","XLK","XLF","XLE","XLV","XLI","XLP",
                 "XLY","XLU","XLRE","XLB","XLC","VTI","VOO","IVV","GLD","SLV"], (10, 600)),
]


def build_mock_universe(config: UniverseConfig) -> dict[str, dict]:
    """
    Build a flat dictionary of symbol → metadata for the mock universe.
    Returns: { symbol: {price, sector, groups, prev_close} }
    """
    universe: dict[str, dict] = {}
    all_symbols = []

    for sector, symbols, (price_lo, price_hi) in SECTOR_TEMPLATES:
        for sym in symbols:
            price = round(random.uniform(price_lo, price_hi), 2)
            universe[sym] = {
                "sector": sector,
                "groups": [sector],
                "base_price": price,
                "prev_close": price * random.uniform(0.97, 1.03),
                "volatility": random.uniform(0.0005, 0.003),  # per tick vol
            }
            all_symbols.append(sym)

    # Always include the index symbols in their own group
    for sym in config.groups:
        if sym in universe:
            if "INDEX" not in universe[sym]["groups"]:
                universe[sym]["groups"].append("INDEX")

    # Add the primary index if not already present
    if config.index_symbol not in universe:
        universe[config.index_symbol] = {
            "sector": "INDICES",
            "groups": ["INDICES", "INDEX"],
            "base_price": 580.0,
            "prev_close": 580.0 * random.uniform(0.99, 1.01),
            "volatility": 0.0003,
        }

    # Trim to configured size (keep indices + fill rest)
    index_syms = set(config.groups) | {config.index_symbol}
    others = [s for s in universe if s not in index_syms]
    random.shuffle(others)
    keep = list(index_syms) + others[:max(0, config.size - len(index_syms))]
    universe = {k: v for k, v in universe.items() if k in keep}

    return universe


class UniverseManager:
    """Manages the active symbol universe and per-symbol runtime state."""

    def __init__(self, config: UniverseConfig) -> None:
        self._config = config
        self._meta: dict[str, dict] = {}        # symbol → static metadata
        self._states: dict[str, SymbolState] = {}  # symbol → runtime state
        self._index_symbols: set[str] = set(config.groups) | {config.index_symbol}

    def load_mock(self) -> None:
        """Initialize from mock universe generator."""
        self._meta = build_mock_universe(self._config)
        self._states = {}
        for symbol, meta in self._meta.items():
            state = SymbolState(symbol=symbol, groups=list(meta["groups"]))
            state.prev_close = meta["prev_close"]
            state.last_price = meta["base_price"]
            state.session_high = meta["base_price"]
            state.session_low = meta["base_price"]
            self._states[symbol] = state

    def get_symbols(self) -> list[str]:
        return list(self._meta.keys())

    def get_meta(self, symbol: str) -> Optional[dict]:
        return self._meta.get(symbol)

    def get_state(self, symbol: str) -> Optional[SymbolState]:
        return self._states.get(symbol)

    def is_index(self, symbol: str) -> bool:
        return symbol in self._index_symbols

    @property
    def primary_index(self) -> str:
        return self._config.index_symbol

    @property
    def symbol_count(self) -> int:
        return len(self._meta)

    def get_index_states(self) -> dict[str, SymbolState]:
        return {s: st for s, st in self._states.items() if s in self._index_symbols}

    def reset_session(self) -> None:
        """Reset all per-symbol session state (keep static meta, reset prices)."""
        for symbol, meta in self._meta.items():
            state = self._states[symbol]
            state.session_high = state.last_price
            state.session_low = state.last_price
            state.session_high_count = 0
            state.session_low_count = 0
            state.last_high_ts = 0.0
            state.last_low_ts = 0.0
            state.tick_count = 0
            state.volume = 0
