"""SymbolState — per-symbol runtime tracking."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class HighLowEvent:
    event_type: str          # "HIGH" or "LOW"
    symbol: str
    price: float
    timestamp: float
    count: int               # cumulative hit count this session

    def to_dict(self) -> dict:
        return {
            "type": self.event_type,
            "symbol": self.symbol,
            "price": round(self.price, 4),
            "timestamp": self.timestamp,
            "count": self.count,
        }


@dataclass
class SymbolState:
    symbol: str
    prev_close: float = 0.0
    last_price: float = 0.0
    session_high: float = 0.0
    session_low: float = float("inf")
    session_high_count: int = 0
    session_low_count: int = 0
    last_high_ts: float = 0.0
    last_low_ts: float = 0.0
    last_tick_ts: float = 0.0
    volume: int = 0
    tick_count: int = 0       # total ticks received this session
    groups: list[str] = field(default_factory=list)

    @property
    def pct_change(self) -> float:
        if self.prev_close and self.prev_close != 0:
            return (self.last_price - self.prev_close) / self.prev_close * 100.0
        return 0.0

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "last_price": round(self.last_price, 4),
            "session_high": round(self.session_high, 4),
            "session_low": round(self.session_low, 4) if self.session_low != float("inf") else 0.0,
            "session_high_count": self.session_high_count,
            "session_low_count": self.session_low_count,
            "pct_change": round(self.pct_change, 4),
            "last_tick_ts": self.last_tick_ts,
        }
