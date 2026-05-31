"""Report Generator — compiles experiment results, advanced metrics, and Lead/Lag analytics."""
from typing import Dict, Any, List
from app.models.trade import Trade
from app.models.signal import Signal
from app.research.metrics import calculate_advanced_metrics
import numpy as np

def _find_price_at(history: List[tuple[float, float]], target_ts: float) -> float:
    """Finds the price closest to (but not after) the target timestamp."""
    # Assuming history is sorted by timestamp
    # Could use bisect for performance, but simple search is fine for small arrays
    best_price = None
    for ts, px in history:
        if ts > target_ts:
            break
        best_price = px
    return best_price

def generate_report(results: Dict[str, Any]) -> Dict[str, Any]:
    trades: List[Trade] = results["trades"]
    signals: List[Signal] = results["signals"]
    price_history = results.get("price_history", [])
    initial_equity = results["initial_equity"]

    # 1. Advanced Metrics
    metrics = calculate_advanced_metrics(trades, initial_equity)
    
    # 2. Overtrading Detection
    overtrading_warnings = []
    if metrics["total_trades"] > 0:
        session_length_hours = (price_history[-1][0] - price_history[0][0]) / 3600 if price_history else 0
        trades_per_hour = metrics["total_trades"] / session_length_hours if session_length_hours > 0 else 0
        
        if trades_per_hour > 20:
            overtrading_warnings.append(f"High trade rate: {trades_per_hour:.1f} trades/hour. Suggest increasing cooldown.")
        
        if metrics["avg_hold_time"] < 15:
            overtrading_warnings.append(f"Churn detected: Avg hold time is {metrics['avg_hold_time']}s. Suggest wider TP/SL or filtering choppy regimes.")

    # 3. Regime & Reason Breakdown
    pnl_by_regime = {}
    for t in trades:
        # Find signal
        sig = next((s for s in signals if s.signal_id == t.signal_id), None)
        if sig:
            reg = sig.regime
            if reg not in pnl_by_regime:
                pnl_by_regime[reg] = {"trades": 0, "pnl": 0.0, "wins": 0}
            pnl_by_regime[reg]["trades"] += 1
            pnl_by_regime[reg]["pnl"] += t.realized_pnl
            if t.realized_pnl > 0: pnl_by_regime[reg]["wins"] += 1

    for reg in pnl_by_regime:
        pnl_by_regime[reg]["win_rate"] = pnl_by_regime[reg]["wins"] / pnl_by_regime[reg]["trades"]
        pnl_by_regime[reg]["pnl"] = round(pnl_by_regime[reg]["pnl"], 2)

    # 4. Lead/Lag Analysis
    lead_lag = {}
    if price_history and signals:
        horizons_sec = [10, 30, 60, 180, 300]
        for hz in horizons_sec:
            favorable_moves = []
            for s in signals:
                start_px = _find_price_at(price_history, s.timestamp)
                future_px = _find_price_at(price_history, s.timestamp + hz)
                if start_px and future_px:
                    move = (future_px - start_px) / start_px
                    if s.direction == "SHORT":
                        move = -move
                    favorable_moves.append(move * 100) # pct move
            
            if favorable_moves:
                lead_lag[f"{hz}s"] = {
                    "avg_excursion_pct": round(float(np.mean(favorable_moves)), 3),
                    "win_rate": round(float(np.sum(np.array(favorable_moves) > 0) / len(favorable_moves)), 2)
                }

    return {
        "execution_profile": results["execution_profile"],
        "tick_count": results["tick_count"],
        "metrics": metrics,
        "overtrading_warnings": overtrading_warnings,
        "pnl_by_regime": pnl_by_regime,
        "lead_lag_analysis": lead_lag,
        "trades": [t.to_dict() for t in trades],
    }
