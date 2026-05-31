"""Unit tests for Research Engine: metrics, report generator, determinism."""
import asyncio
import json
import os
import tempfile
import pytest
from app.research.metrics import calculate_advanced_metrics
from app.research.report_generator import generate_report
from app.models.trade import Trade


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_trade(pnl: float, hold: float = 30.0, direction: str = "LONG") -> Trade:
    entry = 100.0
    exit_price = entry + pnl if direction == "LONG" else entry - pnl
    return Trade(
        order_id="test",
        signal_id="SIG_test",
        direction=direction,
        entry_price=entry,
        exit_price=exit_price,
        entry_ts=0.0,
        exit_ts=hold,
        shares=1,
        gross_pnl=pnl,
        commission=0.50,
        slippage=0.20,
        realized_pnl=pnl - 0.70,
        exit_reason="TAKE_PROFIT",
        regime_at_entry="BULLISH",
        hold_seconds=hold,
    )


def _make_replay_file(num_ticks: int = 200) -> str:
    """Creates a minimal temp replay file for testing."""
    fd, path = tempfile.mkstemp(suffix=".jsonl")
    with os.fdopen(fd, 'w') as f:
        # Write manifest
        manifest = {
            "type": "manifest",
            "replay_id": "test_replay_001",
            "version": "1.0",
            "seed": 42,
            "start_time": 1000.0,
            "end_time": 1000.0 + num_ticks * 0.1,
            "universe_size": 10,
            "primary_index": "SPY",
            "tick_count": num_ticks,
        }
        f.write(json.dumps(manifest) + "\n")

        # Write ticks alternating SPY and members
        symbols = ["SPY", "AAPL", "MSFT", "GOOG", "AMZN"]
        base_px = {"SPY": 450.0, "AAPL": 195.0, "MSFT": 380.0, "GOOG": 175.0, "AMZN": 185.0}
        ts = 1000.0
        for i in range(num_ticks):
            sym = symbols[i % len(symbols)]
            px = base_px[sym] + (i * 0.01)
            tick_data = {
                "type": "tick",
                "tick": {
                    "symbol": sym,
                    "price": round(px, 4),
                    "bid": round(px - 0.01, 4),
                    "ask": round(px + 0.01, 4),
                    "volume": 100,
                    "timestamp": round(ts, 4),
                    "prev_close": round(px - 0.5, 4),
                }
            }
            f.write(json.dumps(tick_data) + "\n")
            ts += 0.1

    return path


# ---------------------------------------------------------------------------
# TestAdvancedMetrics
# ---------------------------------------------------------------------------

class TestAdvancedMetrics:
    def test_empty_trades_returns_zeroes(self):
        m = calculate_advanced_metrics([], 10000.0)
        assert m["total_trades"] == 0
        assert m["win_rate"] == 0.0
        assert m["expectancy"] == 0.0

    def test_all_wins_win_rate_100(self):
        trades = [_make_trade(10.0), _make_trade(5.0)]
        m = calculate_advanced_metrics(trades, 10000.0)
        assert m["win_rate"] == 1.0  # gross_pnl = 10, 5 → realized = 9.30, 4.30

    def test_all_losses_win_rate_zero(self):
        trades = [_make_trade(-5.0), _make_trade(-8.0)]
        m = calculate_advanced_metrics(trades, 10000.0)
        assert m["win_rate"] == 0.0

    def test_expectancy_positive_for_winning_trades(self):
        trades = [_make_trade(10.0)] * 7 + [_make_trade(-2.0)] * 3
        m = calculate_advanced_metrics(trades, 10000.0)
        assert m["expectancy"] > 0

    def test_profit_factor_correct(self):
        wins = [_make_trade(10.0)] * 2    # realized = 9.30 each
        losses = [_make_trade(-5.0)] * 1  # realized = -5.70
        m = calculate_advanced_metrics(wins + losses, 10000.0)
        gross_profit = 9.30 * 2
        gross_loss = 5.70
        expected_pf = gross_profit / gross_loss
        assert abs(m["profit_factor"] - expected_pf) < 0.1

    def test_max_drawdown_non_negative(self):
        trades = [_make_trade(-5.0)] * 5
        m = calculate_advanced_metrics(trades, 10000.0)
        assert m["max_drawdown_pct"] >= 0.0

    def test_equity_curve_length_matches_trades(self):
        trades = [_make_trade(5.0) for _ in range(10)]
        m = calculate_advanced_metrics(trades, 10000.0)
        # equity_curve has len = initial + one per trade = trades+1
        assert len(m["equity_curve"]) == 11

    def test_commission_and_slippage_totals(self):
        trades = [_make_trade(10.0) for _ in range(5)]
        m = calculate_advanced_metrics(trades, 10000.0)
        assert abs(m["total_commission"] - 5 * 0.50) < 0.001
        assert abs(m["total_slippage"] - 5 * 0.20) < 0.001

    def test_consecutive_wins_detected(self):
        trades = [_make_trade(5.0)] * 4 + [_make_trade(-3.0)]
        m = calculate_advanced_metrics(trades, 10000.0)
        assert m["consecutive_wins"] == 4
        assert m["consecutive_losses"] == 1

    def test_largest_win_and_loss(self):
        trades = [_make_trade(10.0), _make_trade(5.0), _make_trade(-8.0)]
        m = calculate_advanced_metrics(trades, 10000.0)
        # realized = 9.30, 4.30, -8.70
        assert abs(m["largest_win"] - 9.30) < 0.1
        assert abs(m["largest_loss"] - (-8.70)) < 0.1


# ---------------------------------------------------------------------------
# TestReportGenerator
# ---------------------------------------------------------------------------

class TestReportGenerator:
    def test_report_has_required_keys(self):
        trades = [_make_trade(5.0), _make_trade(-2.0)]
        results = {
            "trades": trades, "signals": [], "price_history": [],
            "initial_equity": 10000.0, "execution_profile": "REALISTIC",
            "tick_count": 100, "logs": []
        }
        report = generate_report(results)
        assert "metrics" in report
        assert "overtrading_warnings" in report
        assert "pnl_by_regime" in report
        assert "lead_lag_analysis" in report
        assert "trades" in report

    def test_empty_session_no_crash(self):
        results = {
            "trades": [], "signals": [], "price_history": [],
            "initial_equity": 10000.0, "execution_profile": "IDEAL",
            "tick_count": 0, "logs": []
        }
        report = generate_report(results)
        assert report["metrics"]["total_trades"] == 0


# ---------------------------------------------------------------------------
# TestExperimentDeterminism
# ---------------------------------------------------------------------------

class TestExperimentDeterminism:
    """Two runs on the same replay file must produce identical results."""

    def test_same_file_same_results(self):
        path = _make_replay_file(500)
        try:
            from app.models.config import load_config
            import os
            cfg_path = os.path.join(os.path.dirname(__file__), "../config/default_config.yaml")
            cfg1 = load_config(cfg_path)
            cfg2 = load_config(cfg_path)
            cfg1.replay.file = path
            cfg2.replay.file = path

            from app.research.experiment_runner import ExperimentRunner
            r1 = asyncio.run(ExperimentRunner(cfg1).run(path, "IDEAL"))
            r2 = asyncio.run(ExperimentRunner(cfg2).run(path, "IDEAL"))

            assert len(r1["trades"]) == len(r2["trades"])
            for t1, t2 in zip(r1["trades"], r2["trades"]):
                assert t1.realized_pnl == t2.realized_pnl
                assert t1.direction == t2.direction
        finally:
            os.unlink(path)
