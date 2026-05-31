"""Signal model — paper-trading signal."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import uuid


@dataclass
class BreadthSnapshot:
    pressure_score_30s: float
    pressure_score_1m: float
    pressure_score_5m: float
    highs_1m: int
    lows_1m: int
    hl_ratio_1m: float
    acceleration_30s: float
    acceleration_1m: float
    burst_detected: bool

    def to_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class EMASnapshot:
    symbol: str
    ema_value: float
    current_price: float
    bias: str   # "ABOVE" | "BELOW" | "NEUTRAL" | "INSUFFICIENT_DATA"

    def to_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class Signal:
    """Represents a generated trade signal or a skipped signal decision."""
    timestamp: float
    direction: str  # "LONG", "SHORT", "NONE"
    entry_reason: str = ""
    invalidation_reason: str = ""
    breadth_snapshot: Optional[BreadthSnapshot] = None
    ema_snapshot: Optional[EMASnapshot] = None
    regime: str = ""
    confidence_score: float = 0.0
    risk_estimate: float = 0.0
    passed_conditions: list[str] = field(default_factory=list)
    failed_conditions: list[str] = field(default_factory=list)

    @property
    def signal_id(self) -> str:
        return f"SIG_{int(self.timestamp * 1000)}_{self.direction}"

    def to_dict(self) -> dict:
        return {
            "signal_id": self.signal_id,
            "timestamp": self.timestamp,
            "direction": self.direction,
            "entry_reason": self.entry_reason,
            "invalidation_reason": self.invalidation_reason,
            "regime": self.regime,
            "confidence_score": round(self.confidence_score, 4),
            "risk_estimate": round(self.risk_estimate, 4),
            "passed_conditions": self.passed_conditions,
            "failed_conditions": self.failed_conditions,
            "breadth": self.breadth_snapshot.__dict__ if self.breadth_snapshot else None,
            "ema": self.ema_snapshot.__dict__ if self.ema_snapshot else None,
        }
