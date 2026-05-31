"""CLI entry point for running headless experiments.

Usage:
    uv run python -m app.research.run_experiment \
        --replay data/replays/replay_abc123.jsonl \
        --profile REALISTIC \
        --output report.json
"""
import argparse
import asyncio
import json
import os
import sys


def main():
    parser = argparse.ArgumentParser(description="BreadthFlow Headless Experiment Runner")
    parser.add_argument("--replay", required=True, help="Path to replay .jsonl file")
    parser.add_argument(
        "--profile",
        choices=["IDEAL", "REALISTIC", "STRESS"],
        default="REALISTIC",
        help="Execution simulation profile",
    )
    parser.add_argument("--output", default=None, help="Output JSON path (default: stdout)")
    parser.add_argument("--sweep", action="store_true", help="Run parameter sweep instead of single experiment")
    args = parser.parse_args()

    if not os.path.exists(args.replay):
        print(f"[ERROR] Replay file not found: {args.replay}", file=sys.stderr)
        sys.exit(1)

    # Load config
    cfg_path = os.path.join(os.path.dirname(__file__), "../config/default_config.yaml")
    from app.models.config import load_config
    cfg = load_config(cfg_path)

    if args.sweep:
        from app.research.parameter_sweep import ParameterSweepRunner
        sweeper = ParameterSweepRunner(cfg)
        param_grid = {
            "signals.pressure_long_threshold": [40, 50, 60, 70],
            "signals.cooldown_seconds": [10, 20, 30],
        }
        results = asyncio.run(sweeper.run_sweep(args.replay, param_grid))
        output = {"sweep_results": results}
    else:
        from app.research.experiment_runner import ExperimentRunner
        from app.research.report_generator import generate_report
        runner = ExperimentRunner(cfg)
        raw = asyncio.run(runner.run(args.replay, args.profile))
        output = generate_report(raw)

    if args.output:
        with open(args.output, "w") as f:
            json.dump(output, f, indent=2, default=str)
        print(f"[DONE] Report written to {args.output}")
    else:
        print(json.dumps(output, indent=2, default=str))


if __name__ == "__main__":
    main()
