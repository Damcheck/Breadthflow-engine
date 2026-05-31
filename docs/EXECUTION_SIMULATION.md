# Execution Simulation

Execution simulation profiles allow BreadthFlow to test whether a strategy's edge survives real-world trading costs.

## The Problem

A strategy may appear profitable in ideal conditions but become unprofitable once:
1. Broker commissions are deducted
2. Bid-ask spread is paid at every entry and exit
3. Slippage is applied due to market impact or latency
4. Fill quality degrades under volatile conditions

## Profiles

### IDEAL
Simulates a frictionless market. No commissions, no slippage, instant fills.
**Purpose:** Establishes the theoretical upper bound of the strategy.

```
Entry price = exact signal price
Exit price = exact trigger price
Commission = $0.00
Slippage = 0 bps
```

### REALISTIC
Simulates a standard retail broker with competitive pricing.
**Purpose:** Closest representation of real-world expected performance.

```
Commission = $1.00 per trade (configurable in config.yaml)
Slippage = 2 bps per side (0.02% of notional) → 4 bps round-trip
Spread cost = embedded in slippage estimate
```

### STRESS
Simulates poor execution conditions: high volatility, wide spreads, delayed routing.
**Purpose:** Downside scenario stress test. If the strategy is profitable here, it is robust.

```
Commission = $1.00 per trade
Slippage = 3× baseline (6 bps per side → 12 bps round-trip)
Occasional degraded fills (conceptual — modeled via higher slippage)
```

## P&L Breakdown

For every trade, the engine separately tracks:

| Field        | Description                                  |
|--------------|----------------------------------------------|
| `gross_pnl`  | Raw price move × shares (no costs)           |
| `commission` | Flat fee per trade                           |
| `slippage`   | Estimated execution drag (round-trip)        |
| `realized_pnl` | `gross_pnl - commission - slippage`        |

## Comparing Profiles

Run the "COMPARE PROFILES" function in the Research panel. This executes all 3 profiles over the same replay file and displays:
- Side-by-side equity curves
- Return % per profile
- Commission and slippage totals

**Interpretation:**
- If `IDEAL > 0` but `REALISTIC < 0`: costs destroy the edge. The signal needs to be stronger.
- If `REALISTIC > 0` but `STRESS < 0`: the strategy works but is fragile under poor execution.
- If `STRESS > 0`: the strategy is robust to execution drag.

## Configuring Execution Parameters

```yaml
paper_trading:
  commission_per_trade: 1.00   # USD per round-trip
  slippage_bps: 2.0            # bps per side
  order_latency_ms: 0.0        # future: simulate delayed fills
```
