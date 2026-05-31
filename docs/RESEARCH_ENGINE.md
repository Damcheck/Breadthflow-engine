# Research Engine

The BreadthFlow Research Engine is a headless, deterministic backtesting and analytics system designed to answer one question: **does the breadth signal actually have edge?**

## Architecture

```
Replay File (.jsonl)
     │
     ▼
ExperimentRunner   ←── AppConfig (strategy parameters)
     │
     ├─ BreadthEngine
     ├─ EMAEngine
     ├─ RegimeEngine
     ├─ SignalEngine
     └─ PaperTrader (with execution profile)
     │
     ▼
Raw Results (trades, signals, price_history)
     │
     ▼
ReportGenerator
     │
     ├─ Advanced Metrics (metrics.py)
     ├─ Lead/Lag Analysis
     ├─ Regime Breakdown
     └─ Overtrading Detection
```

## Running an Experiment

### 1. Record a session (from a running server)
Use the UI Record button, or via WebSocket:
```json
{"type": "start_recording"}
{"type": "stop_recording"}
```

### 2. List available replays
```json
{"type": "list_replays"}
```

### 3. Run headless via CLI
```bash
cd backend
uv run python -m app.research.run_experiment \
  --replay data/replays/replay_1234567890_abcdef.jsonl \
  --profile REALISTIC \
  --output report.json
```

### 4. Run via HTTP API
```bash
curl -X POST http://localhost:8000/api/research/run \
  -H "Content-Type: application/json" \
  -d '{"replay_id": "replay_1234567890_abcdef", "profile": "REALISTIC"}'
```

## Execution Profiles

| Profile   | Slippage | Commission | Latency | Missed Fills |
|-----------|----------|------------|---------|--------------|
| IDEAL     | 0        | 0          | 0       | None         |
| REALISTIC | 2 bps    | $1.00      | ~10ms   | None         |
| STRESS    | 6 bps    | $1.00      | ~30ms   | Occasional   |

## Interpreting Results

### Expectancy
The expected P&L per trade after costs. Must be **positive** for edge to exist.
```
Expectancy = (Win Rate × Avg Win) - (Loss Rate × Avg Loss)
```

### Profit Factor
Gross profit / gross loss. Values above **1.5** indicate consistent edge. Below 1.0 = no edge.

### Sharpe Ratio (Proxy)
Annualized Sharpe estimated from per-trade returns. Above 0.5 is reasonable for a strategy of this type.

### Lead/Lag Analysis
If the breadth signal **leads** price: excursion at 10s/30s should show positive direction win rate (>50%).  
If the breadth signal **lags** price: the move has already happened by the time the signal fires.

A win rate < 45% at all horizons means the strategy is chasing, not leading.

## Overtrading Warnings

The engine flags:
- `> 20 trades/hour` → suggest larger cooldown
- `avg_hold_time < 15s` → churn behavior detected
