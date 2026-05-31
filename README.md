# BreadthFlow Engine

**A production-quality market breadth and high/low pressure analytics platform.**

> ⚠️ **Risk Warning**: This software is for educational and analytics purposes only. It is NOT financial advice and does NOT guarantee profitable trading. Paper trading only. No real money is ever at risk.

---

## What It Does

BreadthFlow Engine monitors a large universe of symbols in real time, detecting session new highs and new lows, computing rolling breadth pressure scores, classifying the market regime, and generating paper-trade signals — all visualized in a live terminal-style dashboard.

---

## Quick Start

### 1. Prerequisites
- Python 3.12+
- Node.js 18+
- [`uv`](https://github.com/astral-sh/uv) (Python package manager)

### 2. Clone / Open the project
```
breadthflow-engine/
├── backend/
├── frontend/
├── data/
├── docs/
├── README.md
└── .env.example
```

### 3. Run the Backend
```bash
cd backend

# Install dependencies
uv sync

# Start the FastAPI server (port 8000)
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend is now live at: **http://localhost:8000**
WebSocket endpoint: **ws://localhost:8000/ws**
Health check: **http://localhost:8000/health**

### 4. Run the Frontend
```bash
cd frontend

# Install dependencies
npm install

# Start the Vite dev server (port 3000)
npm run dev
```

Frontend is now live at: **http://localhost:3000**

### 5. Run Tests
```bash
cd backend
uv run pytest app/tests/ -v
```

---

## Architecture

```
                          ┌─────────────────────┐
                          │   FastAPI Backend    │
                          │   (port 8000)        │
                          │                     │
  ┌──────────────┐        │  MockMarketData ──► HighLowDetector
  │  Frontend    │◄──WS──►│  ReplayEngine       │
  │  React+Vite  │        │  ↓                  │
  │  (port 3000) │        │  BreadthEngine ──► RegimeEngine
  └──────────────┘        │  EMAEngine          │
                          │  ↓                  │
                          │  SignalEngine ──► PaperTrader
                          │  ↓                  │
                          │  PerformanceEngine  │
                          └─────────────────────┘
```

### Data Flow

```
Tick → DataQualityEngine → HighLowDetector → BreadthEngine
                                                    ↓
                          RegimeEngine ←── EMAEngine
                                ↓
                          SignalEngine → PaperTrader → PerformanceEngine
                                                            ↓
                                        WebSocket Broadcast (100ms)
                                                            ↓
                                              React Dashboard
```

---

## Backend Engines

| Engine | File | Purpose |
|--------|------|---------|
| MockMarketData | `engines/mock_market_data.py` | Generates realistic streaming ticks (OU process) |
| ReplayEngine | `engines/replay_engine.py` | Replays saved tick sessions deterministically |
| UniverseManager | `engines/universe_manager.py` | Manages symbol universe and metadata |
| DataQualityEngine | `engines/data_quality_engine.py` | Validates and rejects bad ticks |
| HighLowDetector | `engines/high_low_detector.py` | Detects session new highs/lows with debounce |
| BreadthEngine | `engines/breadth_engine.py` | Rolling breadth windows + pressure scores |
| EMAEngine | `engines/ema_engine.py` | Exponential moving average per symbol |
| RegimeEngine | `engines/regime_engine.py` | Market regime classification (6 regimes) |
| SignalEngine | `engines/signal_engine.py` | Paper trade signal generation |
| PaperTrader | `engines/paper_trader.py` | Simulates order execution with slippage |
| PerformanceEngine | `engines/performance_engine.py` | Tracks P&L, win rate, drawdown, expectancy |

---

## Frontend Components

| Component | Purpose |
|-----------|---------|
| `LeftColumn.tsx` | Scrolling terminal event log |
| `CenterColumn.tsx` | Breadth bars + session highs/lows tables + diagnostics |
| `RightColumn.tsx` | Canvas charts (price + breadth oscillator) + P&L panel |
| `Footer.tsx` | Control bar: Start/Pause/Reset/Speed/Export |
| `useMarketSocket.ts` | WebSocket hook with exponential backoff reconnect |
| `useDashboardState.ts` | State management parsing WS snapshots |

---

## Configuration

Edit `backend/app/config/default_config.yaml`:

| Key | Default | Description |
|-----|---------|-------------|
| `universe.size` | 200 | Number of symbols to simulate |
| `breadth.burst_threshold` | 15.0 | Events/sec to trigger burst |
| `signals.pressure_score_long_threshold` | 35.0 | Minimum pressure for LONG |
| `signals.pressure_score_short_threshold` | -35.0 | Maximum pressure for SHORT |
| `signals.cooldown_seconds` | 60 | Seconds between signals |
| `paper_trading.starting_balance` | 10000 | Paper account balance |
| `paper_trading.risk_per_trade` | 0.01 | 1% risk per trade |
| `paper_trading.slippage_bps` | 5.0 | Slippage in basis points |
| `paper_trading.max_daily_loss` | 500 | Kill-switch threshold |
| `mock_data.simulation_speed` | 1.0 | Speed multiplier (1x–50x) |
| `ema.period` | 20 | EMA period in ticks |

---

## How to Replace Mock Data with a Real Provider

The `MockMarketDataEngine` exposes an async generator `stream()` that yields `Tick` objects. To connect a real data provider:

1. Create `backend/app/engines/real_market_data.py`
2. Implement the same `stream()` interface
3. Swap it in `app/main.py` by replacing `MockMarketDataEngine` with your new class
4. The rest of the pipeline (detection, breadth, regime, signals) is provider-agnostic

---

## How to Add Real Broker Execution

The `PaperTrader` receives `Signal` objects and simulates execution. To go live:

1. Create `backend/app/engines/live_broker.py`
2. Implement an `execute_signal(signal: Signal)` method against your broker API (Tradier, Alpaca, IBKR, etc.)
3. Add a `LIVE_TRADING` guard flag in config — never enable without review

---

## Replay Mode

Replay mode plays back a saved `.jsonl` tick file at configurable speed:

```bash
# Generate a sample replay file
uv run python -c "from app.engines.replay_engine import generate_sample_session; generate_sample_session()"

# Switch to replay mode via WebSocket command
{"type": "set_mode", "payload": {"mode": "replay"}}
```

---

## Controls (Footer Bar)

| Key | Action |
|-----|--------|
| `s: Start` / `p: Pause` | Start or pause the simulation |
| `r: Reset Session` | Clear all state and restart |
| `t: Paper [ON/OFF]` | Toggle paper trading signals |
| `v: Speed [Nx]` | Cycle simulation speed (1x → 5x → 10x) |
| `$: Reset P&L` | Reset paper P&L only |
| `c: Export CSV` | Download trades as CSV |
| `l: Export Logs` | Download audit log as text |

---

## Tests

```bash
cd backend
uv run pytest app/tests/ -v --tb=short
```

Expected: **all tests pass**

Test coverage:
- High/Low detection + debounce
- Breadth rolling windows + burst detection
- EMA calculation + bias
- Data quality validation
- Paper trader P&L math + kill-switch
- Performance metrics (win rate, expectancy, profit factor, drawdown)
- Signal engine (LONG, SHORT, NONE)
- Regime classification
- Config validation

---

## Known Limitations

1. **Mock data only** — no real broker or market data connection yet
2. **No persistence** — state resets on server restart
3. **Single-process** — not designed for multi-user concurrent sessions yet
4. **EMA period in ticks** — not calendar time (faster/slower depending on tick rate)
5. **No order book depth** — slippage is a simple BPS model

---

## Next Upgrade Plan

- [ ] Connect Tradier or Alpaca WebSocket for real market data
- [ ] Add PostgreSQL persistence for trades and sessions
- [ ] Multi-universe support with live switching
- [ ] Backtesting module with historical CSV import
- [ ] Alert system (email/webhook on signal or regime change)
- [ ] Multi-user session isolation
- [ ] Add VWAP and volume-weighted breadth weighting
