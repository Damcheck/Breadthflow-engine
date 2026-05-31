"""Performance models — session statistics."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List


@dataclass
class EquityCurvePoint:
    timestamp: float
    equity: float
    trade_count: int

    def to_dict(self) -> dict:
        return {"timestamp": self.timestamp, "equity": round(self.equity, 2), "trade_count": self.trade_count}


@dataclass
class PerformanceSummary:
    starting_cash: float = 10_000.0
    current_equity: float = 10_000.0
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    expectancy: float = 0.0
    profit_factor: float = 0.0
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    avg_hold_seconds: float = 0.0
    avg_commission: float = 0.0
    avg_slippage: float = 0.0
    long_win_rate: float = 0.0
    short_win_rate: float = 0.0
    return_pct: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    peak_equity: float = 10_000.0
    equity_curve: List[EquityCurvePoint] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "starting_cash": round(self.starting_cash, 2),
            "current_equity": round(self.current_equity, 2),
            "realized_pnl": round(self.realized_pnl, 2),
            "unrealized_pnl": round(self.unrealized_pnl, 2),
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": round(self.win_rate, 4),
            "avg_win": round(self.avg_win, 2),
            "avg_loss": round(self.avg_loss, 2),
            "expectancy": round(self.expectancy, 2),
            "profit_factor": round(self.profit_factor, 4),
            "max_drawdown": round(self.max_drawdown, 2),
            "max_drawdown_pct": round(self.max_drawdown_pct, 4),
            "avg_hold_seconds": round(self.avg_hold_seconds, 1),
            "avg_commission": round(self.avg_commission, 4),
            "avg_slippage": round(self.avg_slippage, 4),
            "long_win_rate": round(self.long_win_rate, 4),
            "short_win_rate": round(self.short_win_rate, 4),
            "return_pct": round(self.return_pct, 4),
            "gross_profit": round(self.gross_profit, 2),
            "gross_loss": round(self.gross_loss, 2),
            "equity_curve": [p.to_dict() for p in self.equity_curve[-100:]],  # last 100 points
        }
