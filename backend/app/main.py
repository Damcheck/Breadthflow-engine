"""BreadthFlow Engine — FastAPI main application."""
from __future__ import annotations
import asyncio
import json
import os
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.models.config import load_config, AppConfig
from app.core.logging import AuditLogger
from app.core.clock import now_ts, format_ts
from app.websocket import ConnectionManager
from app.engines.universe_manager import UniverseManager
from app.engines.mock_market_data import MockMarketDataEngine
from app.engines.data_quality_engine import DataQualityEngine
from app.engines.high_low_detector import HighLowDetector
from app.engines.breadth_engine import BreadthEngine
from app.engines.ema_engine import EMAEngine
from app.engines.regime_engine import RegimeEngine
from app.engines.signal_engine import SignalEngine
from app.engines.paper_trader import PaperTrader
from app.engines.performance_engine import PerformanceEngine
from app.engines.replay_engine import ReplayEngine


from app.storage.replay_recorder import ReplayRecorder
from app.storage.replay_repository import ReplayRepository

# ---------------------------------------------------------------------------
# Global engine state (module-level singletons)
# ---------------------------------------------------------------------------
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config", "default_config.yaml")

cfg: AppConfig = load_config(CONFIG_PATH)
logger = AuditLogger(max_events=cfg.websocket.max_log_events)
ws_manager = ConnectionManager()

universe = UniverseManager(cfg.universe)
mock_engine = MockMarketDataEngine(cfg.mock_data, universe)
replay_engine = ReplayEngine(cfg.replay)
replay_repo = ReplayRepository()
replay_recorder = ReplayRecorder(universe)
dq_engine = DataQualityEngine(logger)
hl_detector = HighLowDetector(cfg.breadth, logger)
breadth_engine = BreadthEngine(cfg.breadth)
ema_engine = EMAEngine(cfg.ema)
regime_engine = RegimeEngine(cfg.regime)
signal_engine = SignalEngine(cfg.signals, cfg.paper_trading, logger)
paper_trader = PaperTrader(cfg.paper_trading, logger)
perf_engine = PerformanceEngine(cfg.paper_trading.starting_balance)

paper_trader.set_kill_switch_callback(signal_engine.activate_kill_switch)

# Session state
session_state = {
    "running": False,
    "paper_trading": True,
    "mode": "mock",          # "mock" | "replay"
    "speed": 1.0,
    "session_start_ts": 0.0,
    "tick_count": 0,
    "updates_per_second": 0.0,
    "last_tick_ts": 0.0,
    "latency_ms": 0.0,
    "dropped_ticks": 0,
}

# Chart bar ring buffers
chart_index: list[dict] = []
chart_breadth: list[dict] = []
MAX_CHART_BARS = cfg.websocket.max_chart_bars


# ---------------------------------------------------------------------------
# Tick processing pipeline
# ---------------------------------------------------------------------------
def process_tick(tick) -> None:
    """Full tick processing pipeline: validate → detect H/L → breadth → EMA → regime → signal → paper trade."""
    session_state["tick_count"] += 1
    session_state["last_tick_ts"] = tick.timestamp

    # Data quality check
    if not dq_engine.validate(tick):
        session_state["dropped_ticks"] += 1
        return

    # Record tick if recording
    if replay_recorder.is_recording:
        replay_recorder.record_tick(tick)

    # High/low detection
    event = hl_detector.on_tick(tick)

    # Update breadth engine if H/L event
    if event:
        breadth_engine.on_event(event)

    # EMA update for index symbols
    if universe.is_index(tick.symbol):
        ema_engine.on_tick(tick.symbol, tick.price, tick.timestamp)

    # Regime classification (every tick for primary index)
    if tick.symbol == universe.primary_index:
        now = time.time()
        elapsed = now - session_state["session_start_ts"]
        tick_rate = session_state["tick_count"] / max(elapsed, 1.0)
        ema_state = ema_engine.get_state(universe.primary_index)
        breadth_state = breadth_engine.get_state()

        # Update breadth window timestamps
        breadth_engine.tick(tick.timestamp)

        regime_state = regime_engine.classify(breadth_state, ema_state, tick_rate)

        if regime_engine.did_regime_change():
            logger.log_event(
                "REGIME_CHANGE",
                f"REGIME → {regime_state.regime} [{regime_state.reason}]",
                regime_state.to_dict(),
            )

        # Signal evaluation
        if session_state["paper_trading"] and session_state["running"]:
            open_count = 1 if paper_trader.active_order else 0
            signal = signal_engine.evaluate(
                breadth_state, ema_state, regime_state,
                paper_trader.equity, open_count
            )
            if signal.direction != "NONE":
                paper_trader.on_signal(signal)

        # Paper trade price update (index price as proxy)
        if session_state["paper_trading"]:
            trade = paper_trader.on_price_update(tick.price, tick.timestamp)
            if trade:
                perf_engine.on_trade_close(trade, paper_trader.equity)

        # Unrealized PnL
        unrealized = paper_trader.get_unrealized_pnl(tick.price)
        perf_engine.update_unrealized(unrealized, paper_trader.equity + unrealized)

        # Chart data append
        _append_chart_bar(tick.price, breadth_state.primary_pressure(60))


def _append_chart_bar(index_price: float, pressure: float) -> None:
    ts = time.time()
    chart_index.append({"time": int(ts), "value": round(index_price, 4)})
    chart_breadth.append({"time": int(ts), "value": round(pressure, 2)})
    # Trim to max bars
    if len(chart_index) > MAX_CHART_BARS:
        chart_index.pop(0)
    if len(chart_breadth) > MAX_CHART_BARS:
        chart_breadth.pop(0)


def build_snapshot() -> dict:
    """Build the full dashboard snapshot for WebSocket broadcast."""
    now = time.time()
    breadth_state = breadth_engine.get_state()
    ema_state = ema_engine.get_state(universe.primary_index)
    regime_state = regime_engine.get_state()
    perf_summary = perf_engine.get_summary()

    elapsed = now - session_state["session_start_ts"]
    tick_rate = session_state["tick_count"] / max(elapsed, 1.0)

    # Index prices
    index_prices = []
    for sym in cfg.universe.groups:
        state = universe.get_state(sym)
        if state:
            index_prices.append({
                "symbol": sym,
                "price": round(state.last_price, 2),
                "pct_change": round(state.pct_change, 4),
            })

    # Active trade
    active_trade = None
    if paper_trader.active_order:
        active_trade = paper_trader.active_order.to_dict()

    return {
        "type": "snapshot",
        "ts": now,
        "session_state": {
            **session_state,
            "tick_rate_hz": round(tick_rate, 2),
            "symbol_count": universe.symbol_count,
            "universe_name": universe.primary_index,
            "last_snapshot_time": now,
        },
        "index_prices": index_prices,
        "breadth": breadth_state.to_dict(),
        "ema": ema_state.to_dict(),
        "regime": regime_state.to_dict(),
        "top_highs": hl_detector.get_top_highs(50),
        "top_lows": hl_detector.get_top_lows(50),
        "log_events": logger.get_recent(100),
        "active_trade": active_trade,
        "performance": perf_summary.to_dict(),
        "chart_index": chart_index[-MAX_CHART_BARS:],
        "chart_breadth": chart_breadth[-MAX_CHART_BARS:],
        "diagnostics": {
            "tick_count": session_state["tick_count"],
            "updates_per_second": round(tick_rate, 2),
            "dropped_ticks": session_state["dropped_ticks"],
            "dq_stats": dq_engine.to_dict(),
            "burst_active": breadth_state.windows[60].burst_detected if 60 in breadth_state.windows else False,
            "pressure_1m": round(breadth_state.primary_pressure(60), 2),
            "regime": regime_state.regime,
            "paper_trading": session_state["paper_trading"],
            "ws_clients": ws_manager.client_count,
        },
    }


# ---------------------------------------------------------------------------
# Background tasks
# ---------------------------------------------------------------------------
async def tick_loop() -> None:
    """Main tick ingestion loop."""
    logger.log_event("CONNECTING", "BreadthFlow Engine starting data stream...", {})
    universe.load_mock()
    mock_engine.initialize()
    logger.log_event("CONNECTED", f"Universe loaded: {universe.symbol_count} symbols", {})

    while True:
        try:
            if session_state["mode"] == "mock":
                stream = mock_engine.stream()
            else:
                stream = replay_engine.stream()

            async for tick in stream:
                if not session_state["running"]:
                    await asyncio.sleep(0.1)
                    continue
                
                # If mode switched while in stream, break to get new stream
                current_mode = "mock" if isinstance(stream, type(mock_engine.stream())) else "replay" # Roughly
                if session_state["mode"] == "replay" and current_mode == "mock":
                    break
                elif session_state["mode"] == "mock" and current_mode == "replay":
                    break
                    
                process_tick(tick)
                
            # If we exit the stream (e.g. replay finished), just wait before restart
            if session_state["mode"] == "replay":
                logger.log_event("REPLAY", "Replay finished. Waiting...", {})
                session_state["running"] = False
                while session_state["mode"] == "replay" and not session_state["running"]:
                    await asyncio.sleep(0.5)

        except Exception as e:
            logger.log_event("DATA_WARNING", f"Tick processing error: {e}", {"error": str(e)})
            await asyncio.sleep(1.0)


async def broadcast_loop() -> None:
    """Periodic state snapshot broadcast to all WebSocket clients."""
    interval = cfg.websocket.broadcast_interval_ms / 1000.0
    while True:
        try:
            if ws_manager.client_count > 0:
                snapshot = build_snapshot()
                await ws_manager.broadcast(snapshot)
        except Exception as e:
            logger.log_event("DATA_WARNING", f"Broadcast error: {e}", {})
        await asyncio.sleep(interval)


# ---------------------------------------------------------------------------
# FastAPI lifespan
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    session_state["session_start_ts"] = time.time()
    session_state["running"] = True

    tick_task = asyncio.create_task(tick_loop())
    broadcast_task = asyncio.create_task(broadcast_loop())

    yield

    session_state["running"] = False
    mock_engine.stop()
    tick_task.cancel()
    broadcast_task.cancel()


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="BreadthFlow Engine",
    version="1.0.0",
    description="Market breadth and high/low pressure analytics platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    logger.log_event("WS_CONNECT", f"Client connected. Total: {ws_manager.client_count}", {})
    # Send immediate snapshot on connect
    await ws_manager.send_to(websocket, build_snapshot())
    try:
        while True:
            raw = await websocket.receive_text()
            await handle_command(raw, websocket)
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
        logger.log_event("WS_DISCONNECT", f"Client disconnected. Remaining: {ws_manager.client_count}", {})


async def handle_command(raw: str, websocket: WebSocket) -> None:
    """Handle commands sent from the frontend."""
    try:
        cmd = json.loads(raw)
        cmd_type = cmd.get("type")
        payload = cmd.get("payload", {})

        if cmd_type == "start":
            session_state["running"] = True
            logger.log_event("SESSION_START", "Simulation STARTED", {})

        elif cmd_type == "stop":
            session_state["running"] = False
            logger.log_event("SESSION_STOP", "Simulation PAUSED", {})

        elif cmd_type == "reset":
            session_state["running"] = False
            session_state["tick_count"] = 0
            session_state["dropped_ticks"] = 0
            session_state["session_start_ts"] = time.time()
            hl_detector.reset()
            breadth_engine.reset()
            ema_engine.reset()
            paper_trader.reset_session()
            perf_engine.reset()
            signal_engine.reset_session()
            universe.reset_session()
            chart_index.clear()
            chart_breadth.clear()
            logger.log_event("SESSION_RESET", "Session RESET — all state cleared", {})
            session_state["running"] = True

        elif cmd_type == "set_speed":
            speed = float(payload.get("speed", 1.0))
            session_state["speed"] = speed
            mock_engine.set_speed(speed)
            replay_engine.set_speed(speed)
            logger.log_event("SET_SPEED", f"Speed set to {speed}x", {"speed": speed})
            
        elif cmd_type == "set_mode":
            mode = payload.get("mode", "mock")
            if mode in ["mock", "replay"]:
                session_state["mode"] = mode
                if mode == "replay" and payload.get("file"):
                    cfg.replay.file = payload["file"]
                    replay_engine._file_path = payload["file"]
                logger.log_event("SET_MODE", f"Mode set to {mode.upper()}", {})

        elif cmd_type == "start_recording":
            if session_state["mode"] == "mock":
                rid = replay_recorder.start_recording()
                logger.log_event("RECORDING_START", f"Started recording: {rid}", {})

        elif cmd_type == "stop_recording":
            replay_recorder.stop_recording()
            logger.log_event("RECORDING_STOP", "Stopped recording", {})

        elif cmd_type == "list_replays":
            replays = [r.to_dict() for r in replay_repo.list_replays()]
            await ws_manager.send_to(websocket, {"type": "replay_list", "replays": replays})

        elif cmd_type == "toggle_paper_trading":
            session_state["paper_trading"] = not session_state["paper_trading"]
            signal_engine.set_paper_trading(session_state["paper_trading"])
            state = "ENABLED" if session_state["paper_trading"] else "DISABLED"
            logger.log_event("PAPER_TRADING", f"Paper trading {state}", {})

        elif cmd_type == "reset_pnl":
            paper_trader.reset_session()
            perf_engine.reset()
            signal_engine.reset_session()
            logger.log_event("PNL_RESET", "P&L reset", {})

        elif cmd_type == "export_trades":
            trades = [t.to_dict() for t in paper_trader.closed_trades]
            await ws_manager.send_to(websocket, {"type": "export_trades", "trades": trades})

        elif cmd_type == "export_logs":
            logs = logger.get_all()
            await ws_manager.send_to(websocket, {"type": "export_logs", "logs": logs})

    except Exception as e:
        logger.log_event("DATA_WARNING", f"Command error: {e}", {"raw": raw[:200]})


@app.get("/health")
async def health():
    return {"status": "ok", "engine": "BreadthFlow Engine", "version": "1.0.0"}


@app.get("/config")
async def get_config():
    return {"config": cfg.__dict__}


@app.get("/export/trades")
async def export_trades():
    return {"trades": [t.to_dict() for t in paper_trader.closed_trades]}


@app.get("/export/performance")
async def export_performance():
    return {"performance": perf_engine.get_summary().to_dict()}


# ---------------------------------------------------------------------------
# Research API
# ---------------------------------------------------------------------------
from app.research.experiment_runner import ExperimentRunner
from app.research.report_generator import generate_report
from app.research.parameter_sweep import ParameterSweepRunner

@app.post("/api/research/run")
async def run_experiment(payload: dict):
    """Run a single backtest experiment."""
    replay_id = payload.get("replay_id")
    profile = payload.get("profile", "REALISTIC")
    
    repo = ReplayRepository()
    manifest = repo.get_replay(replay_id)
    if not manifest:
        return {"error": "Replay not found"}
        
    runner = ExperimentRunner(cfg)
    raw_res = await runner.run(manifest.file_path, execution_profile=profile)
    report = generate_report(raw_res)
    
    return report

@app.post("/api/research/sweep")
async def run_sweep(payload: dict):
    """Run a parameter sweep."""
    replay_id = payload.get("replay_id")
    param_grid = payload.get("param_grid", {})
    
    repo = ReplayRepository()
    manifest = repo.get_replay(replay_id)
    if not manifest:
        return {"error": "Replay not found"}
        
    sweeper = ParameterSweepRunner(cfg)
    results = await sweeper.run_sweep(manifest.file_path, param_grid)
    
    return {"results": results}

@app.get("/api/research/replays")
async def list_replays():
    """List all available replay files."""
    repo = ReplayRepository()
    return {"replays": [r.to_dict() for r in repo.list_replays()]}
