"""Data Quality Engine — validates ticks before processing."""
from __future__ import annotations
import time
from app.models.tick import Tick
from app.core.logging import AuditLogger


class DataQualityEngine:
    """Validates incoming ticks. Rejects bad data with audit logging."""

    MAX_PRICE_MULTIPLIER = 5.0   # reject if price > 5x prev_close
    MIN_PRICE = 0.01

    def __init__(self, logger: AuditLogger) -> None:
        self._logger = logger
        self.total_received = 0
        self.total_rejected = 0
        self.total_accepted = 0

    def validate(self, tick: Tick) -> bool:
        """
        Returns True if tick is valid, False if rejected.
        Logs data_warning on rejection.
        """
        self.total_received += 1

        # Missing symbol
        if not tick.symbol or not isinstance(tick.symbol, str):
            self._reject(tick, "missing_symbol")
            return False

        # Invalid price
        if tick.price is None or tick.price != tick.price:  # NaN check
            self._reject(tick, "nan_price")
            return False

        if tick.price < self.MIN_PRICE:
            self._reject(tick, f"price_too_low:{tick.price}")
            return False

        # Price vs prev_close sanity
        if tick.prev_close and tick.prev_close > 0:
            ratio = tick.price / tick.prev_close
            if ratio > self.MAX_PRICE_MULTIPLIER or ratio < (1.0 / self.MAX_PRICE_MULTIPLIER):
                self._reject(tick, f"price_outlier:{tick.price:.2f}_vs_prev:{tick.prev_close:.2f}")
                return False

        # Timestamp
        if tick.timestamp <= 0:
            self._reject(tick, "invalid_timestamp")
            return False

        # Bid/ask sanity (optional fields)
        if tick.bid is not None and tick.ask is not None:
            if tick.bid > tick.ask:
                self._reject(tick, "bid_exceeds_ask")
                return False

        self.total_accepted += 1
        return True

    def _reject(self, tick: Tick, reason: str) -> None:
        self.total_rejected += 1
        self._logger.log_event(
            event_type="DATA_WARNING",
            message=f"Tick rejected [{reason}] symbol={getattr(tick, 'symbol', '?')} price={getattr(tick, 'price', '?')}",
            data={"reason": reason, "symbol": getattr(tick, "symbol", None)},
        )

    @property
    def rejection_rate(self) -> float:
        if self.total_received == 0:
            return 0.0
        return self.total_rejected / self.total_received

    def to_dict(self) -> dict:
        return {
            "total_received": self.total_received,
            "total_rejected": self.total_rejected,
            "total_accepted": self.total_accepted,
            "rejection_rate": round(self.rejection_rate, 4),
        }
