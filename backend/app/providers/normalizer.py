"""Data Normalization layer for converting provider-specific ticks to internal Ticks and checking quality."""
import time
from typing import Dict, Optional
from app.models.tick import Tick

class TickNormalizer:
    def __init__(self):
        self._last_tick_time: Dict[str, float] = {}
        self._last_price: Dict[str, float] = {}
        self._seq_ids: Dict[str, int] = {}

    def normalize(self, raw: dict, provider: str) -> Optional[Tick]:
        """Convert a raw dictionary tick to a validated, flagged internal Tick."""
        # This is a generic normalize that expects dict with standard fields.
        # Real providers would have specific normalizer methods (e.g. normalize_alpaca)
        
        sym = raw.get("symbol")
        if not sym:
            return None

        # Extract basics
        px = float(raw.get("price", 0.0))
        ts = float(raw.get("timestamp", time.time()))
        bid = raw.get("bid")
        ask = raw.get("ask")
        vol = raw.get("volume")
        prev_close = raw.get("prev_close", 0.0)
        seq = raw.get("sequence_id")

        # Create tick with default flags
        t = Tick(
            symbol=sym,
            price=px,
            timestamp=ts,
            prev_close=prev_close,
            bid=bid,
            ask=ask,
            volume=vol,
            provider=provider,
            raw_provider_timestamp=raw.get("raw_timestamp", ts),
            sequence_id=seq
        )

        # Basic Quality Checks
        if px <= 0:
            t.zero_or_negative_price = True
        
        if bid is None or ask is None:
            t.missing_bid_ask = True
            
        if prev_close <= 0:
            t.missing_previous_close = True

        # Stateful Quality Checks
        last_ts = self._last_tick_time.get(sym, 0.0)
        last_px = self._last_price.get(sym, px)
        last_seq = self._seq_ids.get(sym, -1)

        # Delayed / Out of order
        now = time.time()
        if now - ts > 2.0:
            t.delayed_tick = True
            
        if ts < last_ts:
            t.out_of_order_tick = True
            
        # Duplicate
        if seq is not None and seq <= last_seq:
            t.duplicate_tick = True
            
        # Suspicious spike (e.g. > 5% tick-to-tick move)
        if last_px > 0 and abs(px - last_px) / last_px > 0.05:
            t.suspicious_spike = True

        # Update state
        self._last_tick_time[sym] = max(last_ts, ts)
        self._last_price[sym] = px
        if seq is not None:
            self._seq_ids[sym] = max(last_seq, seq)

        return t
