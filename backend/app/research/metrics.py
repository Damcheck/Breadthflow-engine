"""Advanced performance metrics for research engine."""
from typing import List, Dict, Any
from app.models.trade import Trade
import numpy as np

def calculate_advanced_metrics(trades: List[Trade], initial_equity: float) -> Dict[str, Any]:
    if not trades:
        return {
            "total_trades": 0,
            "win_rate": 0.0,
            "profit_factor": 0.0,
            "expectancy": 0.0,
            "max_drawdown_pct": 0.0,
            "sharpe_ratio": 0.0,
            "avg_win": 0.0,
            "avg_loss": 0.0,
            "avg_hold_time": 0.0,
            "total_commission": 0.0,
            "total_slippage": 0.0,
            "largest_win": 0.0,
            "largest_loss": 0.0,
            "consecutive_wins": 0,
            "consecutive_losses": 0,
        }

    wins = [t for t in trades if t.realized_pnl > 0]
    losses = [t for t in trades if t.realized_pnl <= 0]
    
    total_trades = len(trades)
    win_rate = len(wins) / total_trades if total_trades > 0 else 0.0
    
    avg_win = sum(t.realized_pnl for t in wins) / len(wins) if wins else 0.0
    avg_loss = sum(t.realized_pnl for t in losses) / len(losses) if losses else 0.0
    
    gross_profit = sum(t.realized_pnl for t in wins)
    gross_loss = abs(sum(t.realized_pnl for t in losses))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else (99.0 if gross_profit > 0 else 0.0)
    
    expectancy = (win_rate * avg_win) + ((1 - win_rate) * avg_loss)
    
    avg_hold_time = sum(t.hold_seconds for t in trades) / total_trades
    
    total_commission = sum(t.commission for t in trades)
    total_slippage = sum(t.slippage for t in trades)
    
    largest_win = max([t.realized_pnl for t in trades]) if trades else 0.0
    largest_loss = min([t.realized_pnl for t in trades]) if trades else 0.0

    # Drawdown and Sharpe
    equity = initial_equity
    equity_curve = [equity]
    returns = []
    
    for t in trades:
        prev_equity = equity
        equity += t.realized_pnl
        equity_curve.append(equity)
        if prev_equity > 0:
            returns.append(t.realized_pnl / prev_equity)

    peak = initial_equity
    max_dd = 0.0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak if peak > 0 else 0.0
        if dd > max_dd:
            max_dd = dd

    # Simple annualized sharpe estimation (assuming return per trade)
    # This is a proxy since we don't have daily returns in a small mock window
    returns_arr = np.array(returns)
    sharpe_ratio = 0.0
    if len(returns_arr) > 1 and np.std(returns_arr) > 0:
        # Assuming ~ 252 trades a year for annualization scaling just as a baseline
        sharpe_ratio = (np.mean(returns_arr) / np.std(returns_arr)) * np.sqrt(252)

    # Consecutive
    max_consec_wins = 0
    max_consec_losses = 0
    curr_wins = 0
    curr_losses = 0
    
    for t in trades:
        if t.realized_pnl > 0:
            curr_wins += 1
            curr_losses = 0
            if curr_wins > max_consec_wins: max_consec_wins = curr_wins
        else:
            curr_losses += 1
            curr_wins = 0
            if curr_losses > max_consec_losses: max_consec_losses = curr_losses

    return {
        "total_trades": total_trades,
        "win_rate": round(win_rate, 4),
        "profit_factor": round(profit_factor, 2),
        "expectancy": round(expectancy, 2),
        "max_drawdown_pct": round(max_dd * 100, 2),
        "sharpe_ratio": round(sharpe_ratio, 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "avg_hold_time": round(avg_hold_time, 1),
        "total_commission": round(total_commission, 2),
        "total_slippage": round(total_slippage, 2),
        "largest_win": round(largest_win, 2),
        "largest_loss": round(largest_loss, 2),
        "consecutive_wins": max_consec_wins,
        "consecutive_losses": max_consec_losses,
        "equity_curve": [round(e, 2) for e in equity_curve],
    }
