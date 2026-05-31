"""DashboardSnapshot model — typed structure for the full WS broadcast payload."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class DashboardSnapshot:
    """
    Typed structure that mirrors what main.py's build_snapshot() returns.
    Used as documentation contract between backend and frontend.
    Not serialized directly — build_snapshot() builds the dict manually
    for performance, but this class documents every field.
    """
    type: str = "snapshot"
    ts: float = 0.0

    # Session control state
    session_state: dict = field(default_factory=dict)
    # Fields: running, paper_trading, mode, speed, session_start_ts,
    #         tick_count, updates_per_second, last_tick_ts, latency_ms,
    #         dropped_ticks, tick_rate_hz, symbol_count

    # Index prices: [{symbol, price, pct_change}]
    index_prices: list = field(default_factory=list)

    # Breadth engine state (BreadthState.to_dict())
    breadth: dict = field(default_factory=dict)

    # EMA engine state (EMAState.to_dict())
    ema: dict = field(default_factory=dict)

    # Regime classification (RegimeState.to_dict())
    regime: dict = field(default_factory=dict)

    # Top session highs [{symbol, count, price, pct_change, last_ts}]
    top_highs: list = field(default_factory=list)

    # Top session lows [{symbol, count, price, pct_change, last_ts}]
    top_lows: list = field(default_factory=list)

    # Recent audit log events [{event_type, message, timestamp, data}]
    log_events: list = field(default_factory=list)

    # Active paper trade (Order.to_dict()) or None
    active_trade: Any = None

    # Performance summary (PerformanceSummary.to_dict())
    performance: dict = field(default_factory=dict)

    # Chart bars for index price [{time, value}]
    chart_index: list = field(default_factory=list)

    # Chart bars for breadth pressure [{time, value}]
    chart_breadth: list = field(default_factory=list)

    # Diagnostics: tick counts, rates, burst status, regime, paper trading
    diagnostics: dict = field(default_factory=dict)
    # Fields: tick_count, updates_per_second, dropped_ticks, dq_stats,
    #         burst_active, pressure_1m, regime, paper_trading, ws_clients
