"""Trade models — paper trading orders and results."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import uuid


@dataclass
class Order:
    order_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    signal_id: str = ""
    direction: str = "LONG"        # "LONG" | "SHORT"
    entry_price: float = 0.0
    entry_ts: float = 0.0
    stop_loss: float = 0.0
    take_profit: float = 0.0
    trailing_stop_pct: float = 0.0
    shares: int = 1
    commission: float = 0.0
    slippage: float = 0.0
    status: str = "OPEN"           # "OPEN" | "CLOSED"
    # Trailing stop tracking
    best_price: float = 0.0        # best favorable price seen since entry

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "direction": self.direction,
            "entry_price": round(self.entry_price, 4),
            "entry_ts": self.entry_ts,
            "stop_loss": round(self.stop_loss, 4),
            "take_profit": round(self.take_profit, 4),
            "shares": self.shares,
            "status": self.status,
        }


@dataclass
class Trade:
    order_id: str = ""
    signal_id: str = ""
    direction: str = "LONG"
    entry_price: float = 0.0
    exit_price: float = 0.0
    entry_ts: float = 0.0
    exit_ts: float = 0.0
    shares: int = 1
    gross_pnl: float = 0.0
    commission: float = 0.0
    slippage: float = 0.0
    realized_pnl: float = 0.0
    exit_reason: str = ""          # "STOP_LOSS" | "TAKE_PROFIT" | "TRAILING_STOP" | "MANUAL"
    regime_at_entry: str = "NEUTRAL"
    entry_reason: str = ""
    hold_seconds: float = 0.0

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "direction": self.direction,
            "entry_price": round(self.entry_price, 4),
            "exit_price": round(self.exit_price, 4),
            "entry_ts": self.entry_ts,
            "exit_ts": self.exit_ts,
            "shares": self.shares,
            "gross_pnl": round(self.gross_pnl, 4),
            "commission": round(self.commission, 4),
            "slippage": round(self.slippage, 4),
            "realized_pnl": round(self.realized_pnl, 4),
            "exit_reason": self.exit_reason,
            "regime_at_entry": self.regime_at_entry,
            "entry_reason": self.entry_reason,
            "hold_seconds": round(self.hold_seconds, 1),
        }
