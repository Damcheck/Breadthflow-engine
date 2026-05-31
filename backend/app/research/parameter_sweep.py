"""Parameter Sweep Runner — runs experiments over a grid of parameters to find best settings."""
import asyncio
from typing import Dict, Any, List
import copy

from app.models.config import AppConfig
from app.research.experiment_runner import ExperimentRunner
from app.research.report_generator import generate_report

class ParameterSweepRunner:
    def __init__(self, base_config: AppConfig):
        self._base_config = base_config

    async def run_sweep(self, replay_file: str, param_grid: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
        """
        Runs a grid search over param_grid.
        Example param_grid:
        {
            "breadth.pressure_threshold": [40, 50, 60],
            "ema.period": [60, 120]
        }
        """
        keys = list(param_grid.keys())
        combinations = []
        
        # Simple recursive cartesian product
        def _build_combos(idx, current_combo):
            if idx == len(keys):
                combinations.append(copy.deepcopy(current_combo))
                return
            key = keys[idx]
            for val in param_grid[key]:
                current_combo[key] = val
                _build_combos(idx + 1, current_combo)
                
        _build_combos(0, {})

        results = []
        
        for combo in combinations:
            # Clone config
            cfg = copy.deepcopy(self._base_config)
            
            # Apply combo
            for k, v in combo.items():
                parts = k.split('.')
                # Only supports 1 level deep for now (e.g. breadth.burst_threshold)
                if len(parts) == 2:
                    section = getattr(cfg, parts[0])
                    setattr(section, parts[1], v)
            
            # Run experiment
            runner = ExperimentRunner(cfg)
            raw_res = await runner.run(replay_file, "REALISTIC")
            report = generate_report(raw_res)
            
            # Check for overfitting
            is_overfitted = False
            total_trades = report["metrics"]["total_trades"]
            if total_trades < 10:
                is_overfitted = True
                
            results.append({
                "params": combo,
                "metrics": report["metrics"],
                "is_overfitted": is_overfitted,
                "score": report["metrics"]["expectancy"] if not is_overfitted else -999.0
            })
            
        # Sort by best expectancy
        results.sort(key=lambda x: x["score"], reverse=True)
        return results
