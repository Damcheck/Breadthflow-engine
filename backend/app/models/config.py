"""Config model — validated configuration dataclass."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List
import yaml
import os


@dataclass
class UniverseConfig:
    size: int = 200
    index_symbol: str = "SPY"
    groups: List[str] = field(default_factory=lambda: ["SPY", "QQQ", "IWM"])


@dataclass
class MockDataConfig:
    simulation_speed: float = 1.0
    tick_rate_hz: float = 10.0
    symbols_per_tick: int = 5


@dataclass
class ReplayConfig:
    file: str = "data/replay/sample_session.jsonl"
    speed_multiplier: float = 1.0


@dataclass
class BreadthConfig:
    windows_seconds: List[int] = field(default_factory=lambda: [30, 60, 300, 1200])
    burst_threshold: float = 15.0
    min_price_move_for_new_hl: float = 0.05
    debounce_ticks: int = 3
    min_seconds_between_events: float = 5.0


@dataclass
class EMAConfig:
    period: int = 20
    timeframe: str = "5m"


@dataclass
class RegimeConfig:
    min_tick_rate_hz: float = 2.0
    bullish_pressure_enter: float = 30.0
    bullish_pressure_exit: float = 10.0
    bearish_pressure_enter: float = -30.0
    bearish_pressure_exit: float = -10.0
    choppy_pressure_band: float = 20.0
    regime_persistence_seconds: float = 5.0


@dataclass
class SignalConfig:
    pressure_score_long_threshold: float = 35.0
    pressure_score_short_threshold: float = -35.0
    min_high_low_ratio: float = 1.5
    cooldown_seconds: float = 60.0
    max_trades_per_day: int = 10


@dataclass
class PaperTradingConfig:
    starting_balance: float = 10_000.0
    risk_per_trade: float = 0.01
    slippage_bps: float = 5.0
    commission_per_trade: float = 1.50
    max_daily_loss: float = 500.0
    order_latency_ms: float = 150.0
    stop_loss_pct: float = 0.005     # 0.5%
    take_profit_pct: float = 0.01    # 1.0%
    trailing_stop_pct: float = 0.003 # 0.3%


@dataclass
class WebSocketConfig:
    broadcast_interval_ms: int = 100
    max_log_events: int = 500
    max_chart_bars: int = 300


@dataclass
class LiveDataConfig:
    live_market_data_enabled: bool = False
    live_broker_execution_enabled: bool = False
    provider: str = "mock"  # "mock" | "replay" | "polygon" | "tradier" | "alpaca"


@dataclass
class AppConfig:
    live: LiveDataConfig = field(default_factory=LiveDataConfig)
    universe: UniverseConfig = field(default_factory=UniverseConfig)
    mock_data: MockDataConfig = field(default_factory=MockDataConfig)
    replay: ReplayConfig = field(default_factory=ReplayConfig)
    breadth: BreadthConfig = field(default_factory=BreadthConfig)
    ema: EMAConfig = field(default_factory=EMAConfig)
    regime: RegimeConfig = field(default_factory=RegimeConfig)
    signals: SignalConfig = field(default_factory=SignalConfig)
    paper_trading: PaperTradingConfig = field(default_factory=PaperTradingConfig)
    websocket: WebSocketConfig = field(default_factory=WebSocketConfig)

    def validate(self) -> None:
        """Raise ValueError on invalid config values."""
        if self.live.live_broker_execution_enabled:
            raise ValueError("Live broker execution is disabled in this build.")
        if not (0.0 < self.signals.pressure_score_long_threshold <= 100.0):
            raise ValueError("pressure_score_long_threshold must be in (0, 100]")
        if not (-100.0 <= self.signals.pressure_score_short_threshold < 0.0):
            raise ValueError("pressure_score_short_threshold must be in [-100, 0)")
        if self.paper_trading.slippage_bps < 0:
            raise ValueError("slippage_bps must be >= 0")
        if self.paper_trading.max_daily_loss <= 0:
            raise ValueError("max_daily_loss must be > 0")
        if self.paper_trading.starting_balance <= 0:
            raise ValueError("starting_balance must be > 0")
        if self.signals.cooldown_seconds < 0:
            raise ValueError("cooldown_seconds must be >= 0")
        if self.ema.period < 2:
            raise ValueError("ema.period must be >= 2")
        if self.breadth.debounce_ticks < 0:
            raise ValueError("debounce_ticks must be >= 0")


def load_config(path: str | None = None) -> AppConfig:
    """Load config from YAML file or return defaults."""
    if path and os.path.exists(path):
        with open(path, "r") as f:
            data = yaml.safe_load(f) or {}
        cfg = AppConfig()
        # Live
        if l := data.get("live"):
            cfg.live = LiveDataConfig(**{k: v for k, v in l.items() if hasattr(LiveDataConfig, k)})
        # Universe
        if u := data.get("universe"):
            cfg.universe = UniverseConfig(**{k: v for k, v in u.items() if hasattr(UniverseConfig, k)})
        if m := data.get("mock_data"):
            cfg.mock_data = MockDataConfig(**{k: v for k, v in m.items() if hasattr(MockDataConfig, k)})
        if r := data.get("replay"):
            cfg.replay = ReplayConfig(**{k: v for k, v in r.items() if hasattr(ReplayConfig, k)})
        if b := data.get("breadth"):
            cfg.breadth = BreadthConfig(**{k: v for k, v in b.items() if hasattr(BreadthConfig, k)})
        if e := data.get("ema"):
            cfg.ema = EMAConfig(**{k: v for k, v in e.items() if hasattr(EMAConfig, k)})
        if rg := data.get("regime"):
            cfg.regime = RegimeConfig(**{k: v for k, v in rg.items() if hasattr(RegimeConfig, k)})
        if s := data.get("signals"):
            cfg.signals = SignalConfig(**{k: v for k, v in s.items() if hasattr(SignalConfig, k)})
        if pt := data.get("paper_trading"):
            cfg.paper_trading = PaperTradingConfig(**{k: v for k, v in pt.items() if hasattr(PaperTradingConfig, k)})
        if ws := data.get("websocket"):
            cfg.websocket = WebSocketConfig(**{k: v for k, v in ws.items() if hasattr(WebSocketConfig, k)})
    else:
        cfg = AppConfig()
    cfg.validate()
    return cfg
