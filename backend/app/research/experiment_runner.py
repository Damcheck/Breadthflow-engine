"""Experiment Runner — executes strategies over replay files headlessly."""
import asyncio
from typing import Dict, Any, List

from app.models.config import AppConfig
from app.models.signal import Signal
from app.models.trade import Trade
from app.engines.replay_engine import ReplayEngine
from app.engines.universe_manager import UniverseManager
from app.engines.high_low_detector import HighLowDetector
from app.engines.breadth_engine import BreadthEngine
from app.engines.ema_engine import EMAEngine
from app.engines.regime_engine import RegimeEngine
from app.engines.signal_engine import SignalEngine
from app.engines.paper_trader import PaperTrader
from app.core.logging import AuditLogger

class ExperimentRunner:
    def __init__(self, config: AppConfig):
        self._cfg = config
        
    async def run(self, replay_file: str, execution_profile: str = "REALISTIC") -> Dict[str, Any]:
        """Runs the simulation headless and returns raw collected data."""
        # 1. Setup isolated engines for this run
        self._cfg.replay.file = replay_file
        
        # Override execution profile
        if execution_profile == "IDEAL":
            self._cfg.paper_trading.slippage_bps = 0.0
            self._cfg.paper_trading.commission_per_trade = 0.0
            self._cfg.paper_trading.order_latency_ms = 0.0
        elif execution_profile == "STRESS":
            self._cfg.paper_trading.slippage_bps = self._cfg.paper_trading.slippage_bps * 3.0
            # Not fully implementing missed fills here, but increased slippage mimics bad execution

        logger = AuditLogger()
        universe = UniverseManager(self._cfg.universe)
        # Mock engine not needed, we use replay
        replay_engine = ReplayEngine(self._cfg.replay)
        
        hl_detector = HighLowDetector(self._cfg.breadth, logger)
        breadth_engine = BreadthEngine(self._cfg.breadth)
        ema_engine = EMAEngine(self._cfg.ema)
        regime_engine = RegimeEngine(self._cfg.regime)
        signal_engine = SignalEngine(self._cfg.signals, self._cfg.paper_trading, logger)
        paper_trader = PaperTrader(self._cfg.paper_trading, logger)

        # 2. State tracking
        all_signals: List[Signal] = []
        price_history: List[tuple[float, float]] = [] # (timestamp, price)
        
        # 3. Stream processing
        tick_count = 0
        stream = replay_engine.stream(headless=True)
        
        async for tick in stream:
            tick_count += 1
            
            # High/low
            event = hl_detector.on_tick(tick)
            if event:
                breadth_engine.on_event(event)

            # EMA & Price history
            if tick.symbol == universe.primary_index:
                price_history.append((tick.timestamp, tick.price))
                ema_engine.on_tick(tick.symbol, tick.price, tick.timestamp)

            # Regime & Signal
            if tick.symbol == universe.primary_index:
                # Approximate tick rate
                tick_rate = 100.0 # Just use a high fake tick rate so regime engine doesn't trip LOW_LIQ during headless speed
                
                ema_state = ema_engine.get_state(universe.primary_index)
                breadth_state = breadth_engine.get_state()
                breadth_engine.tick(tick.timestamp)
                
                regime_state = regime_engine.classify(breadth_state, ema_state, tick_rate)
                
                open_count = 1 if paper_trader.active_order else 0
                signal = signal_engine.evaluate(
                    breadth_state, ema_state, regime_state,
                    paper_trader.equity, open_count
                )
                
                if signal.direction != "NONE":
                    paper_trader.on_signal(signal)
                    all_signals.append(signal)

                # Paper trade update
                trade = paper_trader.on_price_update(tick.price, tick.timestamp)

        # Force close any open trade at end
        final_price = ema_engine.get_state(universe.primary_index).current_price
        if paper_trader.active_order and final_price > 0:
            final_ts = ema_engine.get_state(universe.primary_index).timestamp
            paper_trader._close_order(paper_trader.active_order, final_price, "END_OF_BACKTEST", final_ts)

        return {
            "tick_count": tick_count,
            "trades": paper_trader.closed_trades,
            "signals": all_signals,
            "price_history": price_history,
            "logs": logger.get_all(),
            "execution_profile": execution_profile,
            "initial_equity": self._cfg.paper_trading.starting_balance
        }
