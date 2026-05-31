"""Paper Trading Engine — simulates realistic order execution."""
from __future__ import annotations
import time
from typing import Optional
from app.models.trade import Order, Trade
from app.models.signal import Signal
from app.models.config import PaperTradingConfig
from app.core.logging import AuditLogger


class PaperTrader:
    """
    Simulates paper trading with:
    - Slippage model (bps per side)
    - Spread cost
    - Commission
    - Stop loss / take profit / trailing stop
    - Max daily loss kill-switch
    """

    def __init__(self, config: PaperTradingConfig, logger: AuditLogger) -> None:
        self._config = config
        self._logger = logger
        self._equity = config.starting_balance
        self._cash = config.starting_balance
        self._active_order: Optional[Order] = None
        self._closed_trades: list[Trade] = []
        self._daily_pnl: float = 0.0
        self._kill_switch_cb = None  # callback to notify signal engine

    def set_kill_switch_callback(self, cb) -> None:
        self._kill_switch_cb = cb

    def on_signal(self, signal: Signal) -> Optional[Order]:
        """Open a new paper order from a signal. Returns Order or None."""
        if signal.direction == "NONE":
            return None
        if self._active_order is not None:
            return None  # only one trade at a time

        # Use clean raw prices for entry/exit tracking
        entry_raw = signal.ema_snapshot.current_price if signal.ema_snapshot else 100.0
        slippage_per_side = entry_raw * (self._config.slippage_bps / 10_000)

        # Calculate position size from risk using raw price
        risk_dollars = self._equity * self._config.risk_per_trade
        stop_distance = entry_raw * self._config.stop_loss_pct
        shares = max(1, int(risk_dollars / max(stop_distance, 0.01)))

        # Set exit levels on raw price
        if signal.direction == "LONG":
            stop_loss = round(entry_raw * (1 - self._config.stop_loss_pct), 4)
            take_profit = round(entry_raw * (1 + self._config.take_profit_pct), 4)
        else:
            stop_loss = round(entry_raw * (1 + self._config.stop_loss_pct), 4)
            take_profit = round(entry_raw * (1 - self._config.take_profit_pct), 4)

        order = Order(
            signal_id=signal.signal_id,
            direction=signal.direction,
            entry_price=entry_raw,  # Clean raw price
            entry_ts=signal.timestamp,
            stop_loss=stop_loss,
            take_profit=take_profit,
            trailing_stop_pct=self._config.trailing_stop_pct,
            shares=shares,
            commission=self._config.commission_per_trade,
            slippage=slippage_per_side * shares * 2,  # total round-trip slippage estimate
            status="OPEN",
            best_price=entry_raw,
        )
        self._active_order = order
        self._logger.log_event(
            f"OPEN_{signal.direction}",
            f"OPEN {signal.direction} {shares}sh @ ${entry_raw:.2f} SL={stop_loss:.2f} TP={take_profit:.2f}",
            order.to_dict(),
        )
        return order

    def on_price_update(self, current_price: float, timestamp: float) -> Optional[Trade]:
        """Check if active order should be closed. Returns closed Trade or None."""
        if not self._active_order:
            return None

        order = self._active_order
        exit_reason = None
        exit_price = current_price

        # Update trailing stop (best price tracking)
        if order.direction == "LONG":
            order.best_price = max(order.best_price, current_price)
            trailing_sl = order.best_price * (1 - order.trailing_stop_pct)
            effective_sl = max(order.stop_loss, trailing_sl)
            if current_price <= effective_sl:
                exit_reason = "TRAILING_STOP" if trailing_sl > order.stop_loss else "STOP_LOSS"
            elif current_price >= order.take_profit:
                exit_reason = "TAKE_PROFIT"
        else:  # SHORT
            order.best_price = min(order.best_price, current_price)
            trailing_sl = order.best_price * (1 + order.trailing_stop_pct)
            effective_sl = min(order.stop_loss, trailing_sl)
            if current_price >= effective_sl:
                exit_reason = "TRAILING_STOP" if trailing_sl < order.stop_loss else "STOP_LOSS"
            elif current_price <= order.take_profit:
                exit_reason = "TAKE_PROFIT"

        if exit_reason:
            return self._close_order(order, exit_price, exit_reason, timestamp)
        return None

    def _close_order(self, order: Order, exit_price: float, exit_reason: str, timestamp: float) -> Trade:
        order.status = "CLOSED"
        self._active_order = None

        if order.direction == "LONG":
            gross_pnl = (exit_price - order.entry_price) * order.shares
        else:
            gross_pnl = (order.entry_price - exit_price) * order.shares

        # Now subtract costs to get realized
        total_cost = order.commission + order.slippage
        realized_pnl = gross_pnl - total_cost
        hold_seconds = timestamp - order.entry_ts

        trade = Trade(
            order_id=order.order_id,
            signal_id=order.signal_id,
            direction=order.direction,
            entry_price=order.entry_price,
            exit_price=exit_price,
            entry_ts=order.entry_ts,
            exit_ts=timestamp,
            shares=order.shares,
            gross_pnl=gross_pnl,
            commission=order.commission,
            slippage=order.slippage,
            realized_pnl=realized_pnl,
            exit_reason=exit_reason,
            hold_seconds=hold_seconds,
        )
        self._closed_trades.append(trade)
        self._equity += realized_pnl
        self._daily_pnl += realized_pnl

        self._logger.log_event(
            f"CLOSE_{order.direction}",
            f"CLOSE {order.direction} @ ${exit_price:.2f} PnL=${realized_pnl:+.2f} [{exit_reason}]",
            trade.to_dict(),
        )

        # Check kill switch
        if abs(self._daily_pnl) >= self._config.max_daily_loss and self._daily_pnl < 0:
            self._logger.log_event("KILL_SWITCH", f"MAX DAILY LOSS HIT: ${self._daily_pnl:.2f}", {})
            if self._kill_switch_cb:
                self._kill_switch_cb()

        return trade

    def get_unrealized_pnl(self, current_index_price: float) -> float:
        if not self._active_order:
            return 0.0
        o = self._active_order
        if o.direction == "LONG":
            return (current_index_price - o.entry_price) * o.shares
        else:
            return (o.entry_price - current_index_price) * o.shares

    def reset_session(self) -> None:
        self._active_order = None
        self._closed_trades.clear()
        self._equity = self._config.starting_balance
        self._cash = self._config.starting_balance
        self._daily_pnl = 0.0

    @property
    def equity(self) -> float:
        return self._equity

    @property
    def closed_trades(self) -> list[Trade]:
        return self._closed_trades

    @property
    def active_order(self) -> Optional[Order]:
        return self._active_order

    @property
    def daily_pnl(self) -> float:
        return self._daily_pnl
