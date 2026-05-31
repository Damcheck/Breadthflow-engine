# Real Market Data Readiness Checklist

Before activating live market data and real broker execution, ensure all items below are checked and verified.

## 1. Provider Connectivity
- [ ] API keys configured securely (using `.env` or secret manager).
- [ ] Provider adapter (`polygon_provider.py`, `tradier_provider.py`, or `alpaca_provider.py`) fully implemented.
- [ ] `connect()` handles authentication errors gracefully.
- [ ] Websocket or streaming connection recovers from disconnects.

## 2. Data Quality & Normalization
- [ ] `TickNormalizer` correctly maps provider-specific fields to the internal `Tick` model.
- [ ] Spike detection logic validated against historical anomalies.
- [ ] Stale tick and delayed tick detection triggers properly based on provider timestamps.
- [ ] Missing previous close handles fallback logic.

## 3. Universe Management
- [ ] Real constituent lists (SPY, QQQ, etc.) loaded from accurate sources.
- [ ] Universe loader syncs weightings correctly.
- [ ] Provider subscriptions correctly map our internal universe symbols to provider-specific formats (e.g., handling dot/dash in tickers like `BRK.B`).

## 4. Market Sessions
- [ ] `SessionCalendar` correctly identifies Regular Trading Hours (09:30 - 16:00 ET).
- [ ] Session highs and lows are reset precisely at 09:30:00.000.
- [ ] Premarket data is streamed but separated or filtered according to strategy rules.
- [ ] Holiday calendar integrated (early closes, market holidays).

## 5. System Safety
- [ ] `live_market_data_enabled` = `True` in config.
- [ ] `live_broker_execution_enabled` = `False` (until Paper Trading via Live Data is fully validated).
- [ ] Broker order submission logic is still blocked at the application layer.

## 6. Execution Validation (Paper Trading)
- [ ] Replay engine matches expected PnL on real recorded data.
- [ ] Commission and spread logic accurately models the chosen live broker.
- [ ] Latency delays applied to paper trades realistically reflect the broker API.

Once all items are checked, you may flip `live_market_data_enabled` to True and restart the engine.
