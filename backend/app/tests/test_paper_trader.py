"""Tests for PaperTrader and PerformanceEngine."""
import time
import pytest
from app.engines.paper_trader import PaperTrader
from app.engines.performance_engine import PerformanceEngine
from app.models.signal import Signal, BreadthSnapshot, EMASnapshot
from app.models.config import PaperTradingConfig


def make_long_signal(price: float = 100.0) -> Signal:
    return Signal(
        timestamp=time.time(),
        direction="LONG",
        entry_reason="test_long",
        confidence_score=0.8,
        risk_estimate=100.0,
        ema_snapshot=EMASnapshot(
            symbol="SPY", ema_value=99.0, current_price=price, bias="ABOVE"
        ),
        breadth_snapshot=BreadthSnapshot(
            pressure_score_30s=50.0, pressure_score_1m=55.0,
            pressure_score_5m=40.0, highs_1m=20, lows_1m=5,
            hl_ratio_1m=4.0, acceleration_30s=2.0, acceleration_1m=1.5,
            burst_detected=False,
        ),
        regime="BULLISH",
    )


def make_short_signal(price: float = 100.0) -> Signal:
    s = make_long_signal(price)
    s.direction = "SHORT"
    s.entry_reason = "test_short"
    s.ema_snapshot = EMASnapshot(symbol="SPY", ema_value=101.0, current_price=price, bias="BELOW")
    s.regime = "BEARISH"
    return s


class TestPaperTrader:

    def test_long_trade_opens_correctly(self, logger, pt_cfg):
        trader = PaperTrader(pt_cfg, logger)
        signal = make_long_signal(100.0)
        order = trader.on_signal(signal)
        assert order is not None
        assert order.direction == "LONG"
        assert order.entry_price == 100.0  # clean price
        assert order.slippage > 0  # slippage decoupled into cost
        assert order.stop_loss < order.entry_price
        assert order.take_profit > order.entry_price

    def test_short_trade_opens_correctly(self, logger, pt_cfg):
        trader = PaperTrader(pt_cfg, logger)
        signal = make_short_signal(100.0)
        order = trader.on_signal(signal)
        assert order is not None
        assert order.direction == "SHORT"
        assert order.entry_price == 100.0
        assert order.slippage > 0
        assert order.stop_loss > order.entry_price
        assert order.take_profit < order.entry_price

    def test_stop_loss_closes_long(self, logger, pt_cfg):
        trader = PaperTrader(pt_cfg, logger)
        order = trader.on_signal(make_long_signal(100.0))
        entry = order.entry_price
        stop = order.stop_loss
        # Simulate price hitting stop
        trade = trader.on_price_update(stop - 0.50, time.time())
        assert trade is not None
        assert "STOP" in trade.exit_reason
        assert trade.realized_pnl < 0

    def test_take_profit_closes_long(self, logger, pt_cfg):
        trader = PaperTrader(pt_cfg, logger)
        order = trader.on_signal(make_long_signal(100.0))
        tp = order.take_profit
        trade = trader.on_price_update(tp + 0.50, time.time())
        assert trade is not None
        assert trade.exit_reason == "TAKE_PROFIT"
        assert trade.realized_pnl > 0

    def test_stop_loss_closes_short(self, logger, pt_cfg):
        trader = PaperTrader(pt_cfg, logger)
        order = trader.on_signal(make_short_signal(100.0))
        stop = order.stop_loss
        trade = trader.on_price_update(stop + 0.50, time.time())
        assert trade is not None
        assert "STOP" in trade.exit_reason
        assert trade.realized_pnl < 0

    def test_pnl_math_long(self, logger, pt_cfg):
        """Long P&L = (exit - entry) * shares - commission - slippage."""
        pt_cfg.slippage_bps = 0.0
        pt_cfg.commission_per_trade = 0.0
        pt_cfg.stop_loss_pct = 0.10   # wide stop to avoid early close
        pt_cfg.take_profit_pct = 0.20
        pt_cfg.risk_per_trade = 0.01
        trader = PaperTrader(pt_cfg, logger)
        order = trader.on_signal(make_long_signal(100.0))
        entry = order.entry_price
        shares = order.shares
        exit_price = order.take_profit + 0.01
        trade = trader.on_price_update(exit_price, time.time())
        expected = (exit_price - entry) * shares
        assert trade is not None
        assert trade.gross_pnl == pytest.approx(expected, rel=0.01)

    def test_pnl_math_short(self, logger, pt_cfg):
        """Short P&L = (entry - exit) * shares."""
        pt_cfg.slippage_bps = 0.0
        pt_cfg.commission_per_trade = 0.0
        pt_cfg.stop_loss_pct = 0.10
        pt_cfg.take_profit_pct = 0.20
        pt_cfg.risk_per_trade = 0.01
        trader = PaperTrader(pt_cfg, logger)
        order = trader.on_signal(make_short_signal(100.0))
        entry = order.entry_price
        shares = order.shares
        exit_price = order.take_profit - 0.01
        trade = trader.on_price_update(exit_price, time.time())
        expected = (entry - exit_price) * shares
        assert trade is not None
        assert trade.gross_pnl == pytest.approx(expected, rel=0.01)

    def test_slippage_reduces_pnl(self, logger, pt_cfg):
        pt_cfg.slippage_bps = 20.0
        pt_cfg.commission_per_trade = 0.0
        pt_cfg.stop_loss_pct = 0.10
        pt_cfg.take_profit_pct = 0.20
        pt_cfg.risk_per_trade = 0.01
        trader = PaperTrader(pt_cfg, logger)
        order = trader.on_signal(make_long_signal(100.0))
        trade = trader.on_price_update(order.take_profit + 0.01, time.time())
        assert trade is not None
        assert trade.slippage > 0
        assert trade.realized_pnl < trade.gross_pnl

    def test_max_daily_loss_triggers_kill_switch(self, logger, pt_cfg):
        killed = []
        pt_cfg.max_daily_loss = 5.0   # very low threshold
        pt_cfg.stop_loss_pct = 0.50   # big stop so trade closes with large loss
        trader = PaperTrader(pt_cfg, logger)
        trader.set_kill_switch_callback(lambda: killed.append(True))
        order = trader.on_signal(make_long_signal(100.0))
        # Drive price to stop
        trader.on_price_update(order.stop_loss - 1.0, time.time())
        assert len(killed) > 0

    def test_trailing_stop_updates_on_favorable_move(self, logger, pt_cfg):
        pt_cfg.trailing_stop_pct = 0.01  # 1%
        pt_cfg.stop_loss_pct = 0.10      # wide initial stop
        pt_cfg.take_profit_pct = 0.20
        pt_cfg.risk_per_trade = 0.01
        trader = PaperTrader(pt_cfg, logger)
        order = trader.on_signal(make_long_signal(100.0))
        # Price rises: trailing stop should move up
        trader.on_price_update(110.0, time.time())
        assert order.best_price == pytest.approx(110.0)

    def test_reset_clears_all_state(self, logger, pt_cfg):
        trader = PaperTrader(pt_cfg, logger)
        trader.on_signal(make_long_signal(100.0))
        trader.reset_session()
        assert trader.active_order is None
        assert trader.closed_trades == []
        assert trader.equity == pytest.approx(pt_cfg.starting_balance)


class TestPerformanceEngine:

    def _make_trade(self, direction: str = "LONG", pnl: float = 100.0):
        from app.models.trade import Trade
        t = Trade(
            direction=direction,
            entry_price=100.0,
            exit_price=101.0 if pnl > 0 else 99.0,
            entry_ts=time.time() - 60,
            exit_ts=time.time(),
            shares=100,
            gross_pnl=pnl,
            commission=1.5,
            slippage=0.5,
            realized_pnl=pnl - 2.0,
            exit_reason="TAKE_PROFIT" if pnl > 0 else "STOP_LOSS",
            hold_seconds=60.0,
        )
        return t

    def test_win_rate_100_percent(self):
        eng = PerformanceEngine(10_000.0)
        for _ in range(5):
            eng.on_trade_close(self._make_trade(pnl=100.0), 10_000.0 + _ * 100)
        assert eng.get_summary().win_rate == pytest.approx(1.0)

    def test_win_rate_zero(self):
        eng = PerformanceEngine(10_000.0)
        for i in range(5):
            eng.on_trade_close(self._make_trade(pnl=-100.0), 10_000.0 - i * 100)
        assert eng.get_summary().win_rate == pytest.approx(0.0)

    def test_expectancy_formula(self):
        """expectancy = (win_rate * avg_win) - (loss_rate * avg_loss)."""
        eng = PerformanceEngine(10_000.0)
        eng.on_trade_close(self._make_trade(pnl=200.0), 10_200.0)
        eng.on_trade_close(self._make_trade(pnl=-100.0), 10_100.0)
        s = eng.get_summary()
        win_rate = 0.5
        avg_win = 200.0 - 2.0   # pnl - commission - slippage
        avg_loss = 100.0 + 2.0   # abs(pnl) + costs
        expected = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)
        assert s.expectancy == pytest.approx(expected, rel=0.05)

    def test_profit_factor(self):
        eng = PerformanceEngine(10_000.0)
        eng.on_trade_close(self._make_trade(pnl=300.0), 10_300.0)
        eng.on_trade_close(self._make_trade(pnl=-100.0), 10_200.0)
        s = eng.get_summary()
        # profit_factor = gross_profit / gross_loss
        assert s.profit_factor == pytest.approx(s.gross_profit / s.gross_loss, rel=0.01)

    def test_max_drawdown(self):
        eng = PerformanceEngine(10_000.0)
        eng.on_trade_close(self._make_trade(pnl=500.0), 10_500.0)   # peak
        eng.on_trade_close(self._make_trade(pnl=-300.0), 10_200.0)  # drawdown
        eng.on_trade_close(self._make_trade(pnl=-100.0), 10_100.0)  # deeper
        s = eng.get_summary()
        assert s.max_drawdown == pytest.approx(400.0, rel=0.1)

    def test_equity_curve_length(self):
        eng = PerformanceEngine(10_000.0)
        for i in range(5):
            eng.on_trade_close(self._make_trade(pnl=100.0), 10_000.0 + i * 100)
        s = eng.get_summary()
        assert len(s.equity_curve) == 5

    def test_long_short_win_rates_independent(self):
        eng = PerformanceEngine(10_000.0)
        eng.on_trade_close(self._make_trade("LONG", 100.0), 10_100.0)
        eng.on_trade_close(self._make_trade("LONG", -50.0), 10_050.0)
        eng.on_trade_close(self._make_trade("SHORT", 200.0), 10_250.0)
        s = eng.get_summary()
        assert s.long_win_rate == pytest.approx(0.5)
        assert s.short_win_rate == pytest.approx(1.0)
