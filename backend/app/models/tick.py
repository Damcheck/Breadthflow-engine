"""Tick — the fundamental market data unit."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass(slots=True)
class Tick:
    symbol: str
    price: float
    timestamp: float          # unix seconds (float for sub-second precision)
    prev_close: float = 0.0
    session_high: float = 0.0
    session_low: float = 0.0
    bid: Optional[float] = None
    ask: Optional[float] = None
    volume: Optional[int] = None

    # Real data fields
    provider: str = "mock"
    raw_provider_timestamp: Optional[float] = None
    sequence_id: Optional[int] = None

    # Quality flags
    missing_bid_ask: bool = False
    delayed_tick: bool = False
    out_of_order_tick: bool = False
    duplicate_tick: bool = False
    suspicious_spike: bool = False
    zero_or_negative_price: bool = False
    stale_symbol: bool = False
    missing_previous_close: bool = False

    @property
    def mid(self) -> float:
        if self.bid is not None and self.ask is not None:
            return (self.bid + self.ask) / 2.0
        return self.price

    @property
    def spread(self) -> float:
        if self.bid is not None and self.ask is not None:
            return self.ask - self.bid
        return 0.0

    @property
    def pct_change(self) -> float:
        if self.prev_close and self.prev_close != 0:
            return (self.price - self.prev_close) / self.prev_close * 100.0
        return 0.0

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "price": self.price,
            "timestamp": self.timestamp,
            "prev_close": self.prev_close,
            "session_high": self.session_high,
            "session_low": self.session_low,
            "bid": self.bid,
            "ask": self.ask,
            "volume": self.volume,
            "pct_change": round(self.pct_change, 4),
        }
