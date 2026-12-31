"""Run one cavity case at a time in the background for the web page."""
import threading
import time
from dataclasses import asdict, dataclass

import numpy as np

from benchmarks.ghia import COLUMNS, compare_with_ghia, load_ghia, suspect_mask
from fluxcore import CavityWalls, Grid2D, ProjectionSolver, SolverSettings
from fluxcore.diagnostics import (cell_centre_velocity, horizontal_centreline_v,
                                  primary_vortex, stream_function,
                                  vertical_centreline_u)

# (lowest, highest) value accepted for each number typed on the page.
LIMITS = {"reynolds": (10, 1000), "cells": (16, 128), "width": (0.5, 2), "height": (0.5, 2),
          "top": (-1, 1), "bottom": (-1, 1), "left": (-1, 1), "right": (-1, 1)}
NAMES = {"reynolds": "Reynolds number", "cells": "Cells per unit length", "width": "Box width",
         "height": "Box height", "top": "Top wall speed", "bottom": "Bottom wall speed",
         "left": "Left wall speed", "right": "Right wall speed"}
MAX_CELLS = 128 * 128
SECONDS_BETWEEN_SNAPSHOTS = 0.4
MOST_FRAMES = 60  # frames kept for the replay
FINEST_FRAME = 32  # frames are averaged down while they stay at least this fine


@dataclass(frozen=True)
class CavityCase:
    """One case from the page. Lengths and speeds are non-dimensional.

    cells: number of cells per unit length. width, height: box size.
    top, bottom, left, right: sliding speed of each wall, from -1 to 1.
    """

    reynolds: float = 100
    cells: int = 32
    width: float = 1
    height: float = 1
    top: float = 1
    bottom: float = 0
    left: float = 0
    right: float = 0

    @classmethod
    def from_request(cls, values):
        """Check the values sent by the page. Raise ValueError if any is wrong."""
        if not isinstance(values, dict) or set(values) - set(LIMITS):
            raise ValueError("The request has unknown settings.")
        for name, value in values.items():
            low, high = LIMITS[name]
            number = isinstance(value, (int, float)) and not isinstance(value, bool)
            if not number or not low <= value <= high:
                raise ValueError(f"{NAMES[name]} must be from {low} to {high}.")
        if values.get("cells", 32) != int(values.get("cells", 32)):
            raise ValueError(f"{NAMES['cells']} must be a whole number.")
        case = cls(**values)
        if not any((case.top, case.bottom, case.left, case.right)):
            raise ValueError("Every wall is still. Give at least one wall a speed.")
        if case.grid().nx * case.grid().ny > MAX_CELLS:
            raise ValueError(f"This grid has more than {MAX_CELLS} cells. "
                             "Use fewer cells or a smaller box.")
        return case

    def grid(self):
        return Grid2D(nx=round(self.cells * self.width), ny=round(self.cells * self.height),
                      lx=self.width, ly=self.height)

    def walls(self):
        return CavityWalls(top=self.top, bottom=self.bottom, left=self.left, right=self.right)

    def has_benchmark(self):
        """True for the standard cavity at a Reynolds number in the Ghia data."""
        return (self.reynolds in COLUMNS and self.width == self.height == 1
                and (self.top, self.bottom, self.left, self.right) == (1, 0, 0, 0))


def _rounded(values, digits=5):
    return np.round(values, digits).tolist()


def _benchmark(case, state, grid, walls):
    if not case.has_benchmark():
        return None
    reynolds = int(case.reynolds)
    data = {"errors": compare_with_ghia(state, grid, walls, reynolds)}
    for component in "uv":
        positions, values = load_ghia(component, reynolds)
        data[component] = {"position": positions.tolist(), "value": values.tolist(),
                           "suspect": suspect_mask(component, reynolds, positions).tolist()}
    return data


def describe_flow(case, state, grid, walls):
    """Return everything the page draws, as plain lists. Rows run from y = 0 up."""
    u, v = cell_centre_velocity(state.u, state.v)
    y, u_line = vertical_centreline_u(state.u, grid, walls)
    x, v_line = horizontal_centreline_v(state.v, grid, walls)
    try:
        vortex = primary_vortex(state.u, grid)
    except ValueError:
        vortex = None
    return {"nx": grid.nx, "ny": grid.ny, "width": grid.lx, "height": grid.ly,
            "u": _rounded(u), "v": _rounded(v), "p": _rounded(state.p),
            "psi": _rounded(stream_function(state.u, grid), 7),
            "u_line": {"position": _rounded(y), "value": _rounded(u_line)},
            "v_line": {"position": _rounded(x), "value": _rounded(v_line)},
            "vortex": vortex, "benchmark": _benchmark(case, state, grid, walls)}


def _frame_factor(grid):
    """Return how many cells to average in each direction for a replay frame."""
    factor = 1
    while (grid.nx % (2 * factor) == 0 and grid.ny % (2 * factor) == 0
           and max(grid.nx, grid.ny) // (2 * factor) >= FINEST_FRAME):
        factor *= 2
    return factor


def _frame(state, grid, factor):
    """Return one coarse replay frame."""
    def average(values):
        blocks = values.reshape(grid.ny // factor, factor, grid.nx // factor, factor)
        return _rounded(blocks.mean(axis=(1, 3)), 4)

    u, v = cell_centre_velocity(state.u, state.v)
    return {"time": state.time, "u": average(u), "v": average(v), "p": average(state.p),
            "psi": _rounded(stream_function(state.u, grid)[::factor, ::factor], 6)}


class Recorder:
    """Keeps evenly spaced frames of a run, thinning them out as it gets longer."""

    def __init__(self, solver):
        self._grid = solver.grid
        self._factor = _frame_factor(self._grid)
        self._frames = [self._take(solver.initial_state())]
        self._every, self._seen = 1, 0

    def _take(self, state):
        return _frame(state, self._grid, self._factor)

    def add(self, state):
        """Keep this moment if it falls on the current spacing."""
        self._seen += 1
        if self._seen % self._every:
            return
        self._frames.append(self._take(state))
        if len(self._frames) > MOST_FRAMES:
            self._frames = self._frames[::2]
            self._every *= 2

    def recording(self, state):
        """Return everything the replay needs, ending with this state."""
        frames = self._frames
        if frames[-1]["time"] < state.time:
            frames = [*frames, self._take(state)]
        return {"nx": self._grid.nx // self._factor, "ny": self._grid.ny // self._factor,
                "width": self._grid.lx, "height": self._grid.ly, "frames": frames}


class Simulation:
    """Holds the current run. Safe to use from several request threads."""

    def __init__(self):
        self._lock = threading.Lock()  # guards the report
        self._control = threading.RLock()  # one start or stop at a time
        self._stop = threading.Event()
        self._thread = None
        self._report = {"version": 0, "status": "idle"}
        self._recording = None

    def start(self, case: CavityCase):
        """Stop any current run and start this one."""
        with self._control:
            self.stop()
            self._stop = threading.Event()
            with self._lock:
                self._report = {"version": self._report["version"] + 1, "status": "running",
                                "case": asdict(case), "history": []}
                self._recording = None
            self._thread = threading.Thread(target=self._work, args=(case, self._stop),
                                            daemon=True)
            self._thread.start()

    def stop(self):
        """Ask the current run to stop, and wait for it."""
        with self._control:
            self._stop.set()
            if self._thread is not None:
                self._thread.join()

    def report(self):
        """Return the latest snapshot. "version" rises with every change."""
        with self._lock:
            return dict(self._report)

    def recording(self):
        """Return the replay of the last finished run, or None."""
        with self._lock:
            return self._recording

    def _publish(self, **changes):
        with self._lock:
            self._report = {**self._report, **changes,
                            "version": self._report["version"] + 1}

    def _work(self, case, stop):
        grid, walls = case.grid(), case.walls()
        history, last = [], 0.0

        def snapshot(state, row):
            step, flow_time, change, divergence = row[:4]
            self._publish(step=int(step), time=flow_time, change=change, divergence=divergence,
                          history=history[::max(1, len(history) // 300)],
                          flow=describe_flow(case, state, grid, walls))

        def on_check(state, row):
            nonlocal last
            history.append([row[1], row[2]])
            recorder.add(state)
            if time.monotonic() - last > SECONDS_BETWEEN_SNAPSHOTS:
                snapshot(state, row)
                last = time.monotonic()
            return stop.is_set()

        try:
            solver = ProjectionSolver(grid, walls, SolverSettings(reynolds=case.reynolds))
            self._publish(time_step=solver.time_step)
            recorder = Recorder(solver)
            result = solver.run(on_check=on_check)
            if result.status != "unstable" and len(result.history):
                snapshot(result.state, result.history[-1])
                recording = recorder.recording(result.state)
                with self._lock:
                    self._recording = recording
            self._publish(status=result.status)
        except Exception as error:
            self._publish(status="failed", message=str(error))
            raise
