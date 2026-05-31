# Strategy Validation

This document explains how to use BreadthFlow's research tools to rigorously validate — or invalidate — a breadth-based trading strategy.

## The Validation Process

```
1. Record a mock session (or import real data)
     ↓
2. Run IDEAL experiment — does gross edge exist?
     ↓
3. Run REALISTIC experiment — does edge survive costs?
     ↓
4. Run STRESS experiment — is the edge robust?
     ↓
5. Run Lead/Lag analysis — does breadth lead or lag price?
     ↓
6. Check Overtrading metrics — is the bot over-fitting to noise?
     ↓
7. Run Parameter Sweep — are the settings robust or curve-fit?
     ↓
8. Make decision: Deploy, Tune, or Discard
```

---

## Step-by-Step Validation

### Step 1: Does Gross Edge Exist?

Run with `IDEAL` profile. If expectancy is negative here, the **signal itself has no edge**. No execution improvement will fix it. The signal logic needs to change.

- ✅ Expectancy > $0 → continue
- ❌ Expectancy ≤ $0 → fix the signal

### Step 2: Does Edge Survive Costs?

Run with `REALISTIC` profile. Compare to IDEAL.

- ✅ `REALISTIC expectancy > 0` → strategy is viable
- ⚠ `REALISTIC expectancy ≈ 0` → edge is thin; requires very tight cost control
- ❌ `REALISTIC expectancy < 0` → costs destroy the edge; try larger TP, fewer trades, or stricter signals

### Step 3: Lead/Lag Analysis

In the Research panel → **LEADLAG tab**.

| Horizon | Win Rate | Interpretation         |
|---------|----------|------------------------|
| 10s     | > 55%    | ✅ Strong predictor     |
| 30s     | > 52%    | ✅ Mild predictor       |
| 60s     | ≈ 50%    | ~ Noise               |
| 5min    | < 45%    | ❌ Signal lags price    |

If win rates peak at 30s–60s and decay by 5min: the signal has a **short-term predictive window**. TP/SL should be sized for that horizon.

### Step 4: Overtrading Check

Review warnings in the Overview tab:

| Warning | Fix |
|---------|-----|
| > 20 trades/hour | Increase `cooldown_seconds` |
| Avg hold time < 15s | Widen stops, reduce TP sensitivity |
| Consecutive losses > 5 | Add regime filter or pause after streak |

### Step 5: Parameter Sweep

Run the **SWEEP** tab. The sweep tests all combinations of `pressure_threshold` × `cooldown_seconds`.

**⚠ Warning: Do not blindly take the #1 ranked result.**

A result is **overfitted** if:
- Total trades < 10
- Win rate is exactly 100% (suspiciously too good)
- Only profitable at one specific configuration

A result is **robust** if:
- Performance is **similar across multiple nearby parameter values**
- Trade count is > 20
- Drawdown is stable

### Step 6: Final Decision Criteria

The strategy is ready to consider further if **all** of the following are true:

| Metric | Minimum Threshold |
|--------|-------------------|
| Expectancy (REALISTIC) | > $0 |
| Profit Factor | > 1.2 |
| Max Drawdown | < 20% |
| Win Rate | > 40% (with positive expectancy via larger wins) |
| Breadth Lead at 10s | > 52% directional win rate |
| No overtrading warnings | ✓ |

## Common Failure Modes

### "Expectancy is positive but Profit Factor is 0.9"
Your wins are too small to cover losses. Widen the take-profit target or tighten the stop.

### "Lead/Lag win rate is flat at 50% across all horizons"
The breadth signal is **not predictive**. It is measuring what already happened, not what will happen. Try:
- Using 30-second acceleration instead of 1-minute breadth
- Requiring a regime change before trading
- Filtering for high tick-rate environments only

### "The sweep shows one outlier setting far above the rest"
This is classic overfitting. The dataset is too short. Record a longer session (15+ minutes) and re-run. If the outlier disappears, it was noise.
