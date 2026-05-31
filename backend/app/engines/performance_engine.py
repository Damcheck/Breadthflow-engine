"""Performance Engine — trade statistics, equity curve, drawdown."""
from __future__ import annotations
import time
from app.models.trade import Trade
from app.models.performance import PerformanceSummary, EquityCurvePoint


class PerformanceEngine:
    """
    Computes all session performance metrics from closed trades.
    Maintains equity curve and running drawdown calculation.
    """

    def __init__(self, starting_balance: float) -> None:
        self._starting = starting_balance
        self._summary = PerformanceSummary(
            starting_cash=starting_balance,
            current_equity=starting_balance,
            peak_equity=starting_balance,
        )
        self._peak_equity = starting_balance
        self._long_wins = 0
        self._long_total = 0
        self._short_wins = 0
        self._short_total = 0
        self._total_commission = 0.0
        self._total_slippage = 0.0
        self._total_hold = 0.0

    def on_trade_close(self, trade: Trade, current_equity: float) -> PerformanceSummary:
        """Update all metrics after a trade closes."""
        s = self._summary
        s.total_trades += 1
        s.realized_pnl += trade.realized_pnl
        self._total_commission += trade.commission
        self._total_slippage += trade.slippage
        self._total_hold += trade.hold_seconds

        if trade.realized_pnl > 0:
            s.winning_trades += 1
            s.gross_profit += trade.realized_pnl
        else:
            s.losing_trades += 1
            s.gross_loss += abs(trade.realized_pnl)

        # Direction tracking
        if trade.direction == "LONG":
            self._long_total += 1
            if trade.realized_pnl > 0:
                self._long_wins += 1
        else:
            self._short_total += 1
            if trade.realized_pnl > 0:
                self._short_wins += 1

        # Update equity
        s.current_equity = current_equity
        s.return_pct = (current_equity - s.starting_cash) / s.starting_cash

        # Drawdown
        if current_equity > self._peak_equity:
            self._peak_equity = current_equity
            s.peak_equity = current_equity
        dd = self._peak_equity - current_equity
        dd_pct = dd / self._peak_equity if self._peak_equity > 0 else 0.0
        s.max_drawdown = max(s.max_drawdown, dd)
        s.max_drawdown_pct = max(s.max_drawdown_pct, dd_pct)

        # Rates
        s.win_rate = s.winning_trades / s.total_trades if s.total_trades > 0 else 0.0
        s.long_win_rate = self._long_wins / self._long_total if self._long_total > 0 else 0.0
        s.short_win_rate = self._short_wins / self._short_total if self._short_total > 0 else 0.0

        # Averages
        s.avg_win = s.gross_profit / max(s.winning_trades, 1)
        s.avg_loss = s.gross_loss / max(s.losing_trades, 1)
        s.avg_commission = self._total_commission / s.total_trades
        s.avg_slippage = self._total_slippage / s.total_trades
        s.avg_hold_seconds = self._total_hold / s.total_trades

        # Expectancy: (win_rate * avg_win) - (loss_rate * avg_loss)
        loss_rate = 1.0 - s.win_rate
        s.expectancy = (s.win_rate * s.avg_win) - (loss_rate * s.avg_loss)

        # Profit factor
        s.profit_factor = s.gross_profit / max(s.gross_loss, 0.0001)

        # Equity curve
        s.equity_curve.append(EquityCurvePoint(
            timestamp=time.time(),
            equity=current_equity,
            trade_count=s.total_trades,
        ))

        return s

    def update_unrealized(self, unrealized_pnl: float, current_equity: float) -> None:
        self._summary.unrealized_pnl = unrealized_pnl
        self._summary.current_equity = current_equity

    def get_summary(self) -> PerformanceSummary:
        return self._summary

    def reset(self, starting_balance: float | None = None) -> None:
        bal = starting_balance if starting_balance is not None else self._starting
        self._starting = bal
        self._summary = PerformanceSummary(
            starting_cash=bal,
            current_equity=bal,
            peak_equity=bal,
        )
        self._peak_equity = bal
        self._long_wins = self._long_total = 0
        self._short_wins = self._short_total = 0
        self._total_commission = self._total_slippage = self._total_hold = 0.0
