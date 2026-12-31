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


def _files(path):
    """Return the .npz and .json paths. Names may contain dots, as in dt0.5."""
    path = Path(path)
    return path.with_name(path.name + ".npz"), path.with_name(path.name + ".json")


def save_run(path, result: RunResult, grid: Grid2D, settings: SolverSettings,
             runtime_seconds):
    """Write the arrays to <path>.npz and a readable summary to <path>.json."""
    arrays, readable = _files(path)
    arrays.parent.mkdir(parents=True, exist_ok=True)
    state = result.state
    summary = {
        "status": result.status, "time_step": result.time_step,
        "steps": state.step, "time": state.time,
        "runtime_seconds": round(runtime_seconds, 1),
        "grid": asdict(grid), "settings": asdict(settings),
        "versions": {"python": platform.python_version(),
                     "numpy": np.__version__, "scipy": scipy.__version__},
    }
    np.savez_compressed(arrays, p=state.p, u=state.u, v=state.v,
                        history=result.history)
    readable.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def load_run(path):
    """Return (result, grid, summary) for a run written by save_run."""
    arrays, readable = _files(path)
    summary = json.loads(readable.read_text(encoding="utf-8"))
    with np.load(arrays) as data:
        state = FlowState(data["p"], data["u"], data["v"],
                          summary["time"], summary["steps"])
        result = RunResult(state, summary["status"], summary["time_step"],
                           data["history"])
    return result, Grid2D(**summary["grid"]), summary
