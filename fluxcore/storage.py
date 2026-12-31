"""Save and load finished runs, so plots never need a new simulation."""
import json
import platform
from dataclasses import asdict
from pathlib import Path

import numpy as np
import scipy

from .grid import Grid2D
from .settings import SolverSettings
from .solver import FlowState, RunResult


def save_run(path, result: RunResult, grid: Grid2D, settings: SolverSettings,
             runtime_seconds):
    """Write the arrays to <path>.npz and a readable summary to <path>.json."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    state = result.state
    summary = {
        "status": result.status, "time_step": result.time_step,
        "steps": state.step, "time": state.time,
        "runtime_seconds": round(runtime_seconds, 1),
        "grid": asdict(grid), "settings": asdict(settings),
        "versions": {"python": platform.python_version(),
                     "numpy": np.__version__, "scipy": scipy.__version__},
    }
    np.savez_compressed(path.with_suffix(".npz"), p=state.p, u=state.u, v=state.v,
                        history=result.history)
    path.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n",
                                         encoding="utf-8")


def load_run(path):
    """Return (result, grid, summary) for a run written by save_run."""
    path = Path(path)
    summary = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    with np.load(path.with_suffix(".npz")) as data:
        state = FlowState(data["p"], data["u"], data["v"],
                          summary["time"], summary["steps"])
        result = RunResult(state, summary["status"], summary["time_step"],
                           data["history"])
    return result, Grid2D(**summary["grid"]), summary
