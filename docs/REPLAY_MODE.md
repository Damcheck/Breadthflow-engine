# Replay Mode

The replay system allows deterministic replay of saved market sessions, ensuring the same file always produces the same signals and trades.

## File Format

Each `.jsonl` replay file begins with a **manifest line**, followed by **tick lines**.

### Manifest Line (first line)
```json
{
  "type": "manifest",
  "replay_id": "replay_1748627342_a1b2c3d4",
  "version": "1.0",
  "seed": 0,
  "start_time": 1748627342.1,
  "end_time": 1748627642.5,
  "universe_size": 100,
  "primary_index": "SPY",
  "tick_count": 15042
}
```

### Tick Lines (all subsequent lines)
```json
{
  "type": "tick",
  "tick": {
    "symbol": "AAPL",
    "price": 195.42,
    "bid": 195.40,
    "ask": 195.44,
    "volume": 1200,
    "timestamp": 1748627343.55,
    "prev_close": 194.10
  }
}
```

## Recording a Session

### Via UI
1. Open the **TERMINAL** view.
2. Click the **⏺ RECORD** button in the Research panel header.
3. Run the mock session.
4. Click **⏹ STOP** to finalize.

### Via WebSocket
```json
{"type": "start_recording"}
// ... session runs ...
{"type": "stop_recording"}
```

### Via CLI (standalone recorder)
```bash
cd backend
uv run python -c "from app.engines.replay_engine import generate_sample_session; generate_sample_session()"
```

## Replay Modes

### Real-Time Replay (Dashboard Mode)
Replays the session at configurable speed (0.1x – 32x), displaying the dashboard as if live.

```json
{"type": "set_mode", "payload": {"mode": "replay", "file": "data/replays/replay_xyz.jsonl"}}
{"type": "start"}
{"type": "set_speed", "payload": {"speed": 4.0}}
```

### Headless Replay (Research Mode)
Used by the experiment runner. Processes all ticks instantly with no sleep delays. Preserves original tick timestamps for accurate regime/breadth calculations.

## Status Labels

| Label      | Meaning                              |
|------------|--------------------------------------|
| MOCK LIVE  | Running on generated mock data       |
| REPLAY     | Running from a saved replay file     |
| PAUSED     | Session is stopped                   |

## Determinism Guarantee

The same `.jsonl` file will **always** produce the same signals, regime classifications, and trade outcomes — provided the `AppConfig` is identical between runs. Config diffs (cooldown, thresholds, etc.) intentionally change results.
