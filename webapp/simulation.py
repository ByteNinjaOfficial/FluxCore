"""Run one cavity case at a time in the background for the web page."""
import time
from dataclasses import dataclass

import numpy as np

from benchmarks.ghia import COLUMNS, compare_with_ghia, load_ghia, suspect_mask
from fluxcore import CavityWalls, Grid2D, ProjectionSolver, SolverSettings
from fluxcore.diagnostics import (cell_centre_velocity, horizontal_centreline_v,
                                  primary_vortex, stream_function,
                                  vertical_centreline_u)
from fluxcore.settings import faster_scheme
from fluxcore.steady import SteadySolver

from .runner import Runner
from .sampling import even_grid, read_at

# (lowest, highest) value accepted for each number typed on the page.
LIMITS = {"reynolds": (10, 10_000), "cells": (8, 256), "width": (0.5, 2), "height": (0.5, 2),
          "top": (-1, 1), "bottom": (-1, 1), "left": (-1, 1), "right": (-1, 1)}
NAMES = {"reynolds": "Reynolds number", "cells": "Cells across the width", "width": "Box width",
         "height": "Box height divided by its width", "top": "Top wall speed", "bottom": "Bottom wall speed",
         "left": "Left wall speed", "right": "Right wall speed"}
MAX_CELLS = 256 * 256
MAX_STEPS = 500_000
LAYER_CELLS = 1.5  # cells wanted across the estimated wall-layer scale, 1 / sqrt(Re)
UNSTEADY_REYNOLDS = 8000  # about where the standard cavity stops settling
SECONDS_BETWEEN_SNAPSHOTS = 0.4
SECONDS_TO_WATCH = 3.0  # then the app solves directly for the steady flow
MOST_FRAMES = 60  # frames kept for the replay
FRAME_CELLS = 40  # most cells along the longer side of a replay frame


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
            raise ValueError("Every wall is stationary. Set at least one to moving.")
        if case.grid().nx * case.grid().ny > MAX_CELLS:
            raise ValueError(f"This grid has more than {MAX_CELLS} cells. "
                             "Use fewer cells or a smaller box.")
        return case

    def grid(self):
        return Grid2D(nx=round(self.cells * self.width), ny=round(self.cells * self.height),
                      lx=self.width, ly=self.height)

    def walls(self):
        return CavityWalls(top=self.top, bottom=self.bottom, left=self.left, right=self.right)

    def warnings(self):
        """Return plain-language notes about what limits this case."""
        notes = []
        if self.cells / np.sqrt(self.reynolds) < LAYER_CELLS:
            notes.append("The grid is coarse for this Reynolds number, so the vortex will be "
                         "too weak. Use more cells.")
        if self.reynolds > UNSTEADY_REYNOLDS:
            notes.append("Near Re 8000 and above, the real cavity flow keeps swinging and "
                         "never settles. A steady result here comes from the coarse grid.")
        return notes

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


class FrameMaker:
    """Makes small replay frames of a flow, on any grid."""

    def __init__(self, grid):
        self._grid = grid
        shrink = min(1, FRAME_CELLS / max(grid.nx, grid.ny))
        self.nx, self.ny = max(2, round(grid.nx * shrink)), max(2, round(grid.ny * shrink))
        self._x_edges, self._x = even_grid(0, grid.lx, self.nx)
        self._y_edges, self._y = even_grid(0, grid.ly, self.ny)

    def frame(self, state):
        grid = self._grid

        def small(values):
            return _rounded(read_at(values, grid.x_centers, grid.y_centers, self._x, self._y), 4)

        u, v = cell_centre_velocity(state.u, state.v)
        psi = read_at(stream_function(state.u, grid), grid.x_faces, grid.y_faces,
                      self._x_edges, self._y_edges)
        return {"time": state.time, "u": small(u), "v": small(v), "p": small(state.p),
                "psi": _rounded(psi, 6)}


class Recorder:
    """Keeps evenly spaced frames of a run, thinning them out as it gets longer."""

    def __init__(self, solver):
        self._grid = solver.grid
        self._maker = FrameMaker(self._grid)
        self._frames = [self._maker.frame(solver.initial_state())]
        self._every, self._seen = 1, 0

    def add(self, state):
        """Keep this moment if it falls on the current spacing."""
        self._seen += 1
        if self._seen % self._every:
            return
        self._frames.append(self._maker.frame(state))
        if len(self._frames) > MOST_FRAMES:
            self._frames = self._frames[::2]
            self._every *= 2

    def recording(self, state):
        """Return everything the replay needs, ending with this state."""
        frames = self._frames
        if frames[-1]["time"] < state.time:
            frames = [*frames, self._maker.frame(state)]
        return {"nx": self._maker.nx, "ny": self._maker.ny,
                "width": self._grid.lx, "height": self._grid.ly, "frames": frames}


class Simulation(Runner):
    """Runs cavity cases."""

    def _solve(self, case, stop):
        """Show the flow start from rest, then go straight to the steady flow.

        The normal time steps then have to confirm that the flow is steady. If no
        steady flow is found directly, they simply carry on until it settles.
        """
        grid, walls = case.grid(), case.walls()
        history, last = [], 0.0
        began = time.monotonic()
        may_jump = case.reynolds <= UNSTEADY_REYNOLDS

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
            return stop.is_set() or (may_jump and time.monotonic() - began > SECONDS_TO_WATCH)

        solver = ProjectionSolver(grid, walls, SolverSettings(
            reynolds=case.reynolds, max_steps=MAX_STEPS,
            scheme=faster_scheme(grid, case.reynolds)))
        self._publish(time_step=solver.time_step, warnings=case.warnings())
        recorder = Recorder(solver)
        result = solver.run(on_check=on_check)
        if result.status == "stopped" and not stop.is_set():
            may_jump = False
            state = result.state
            self._publish(jumping=True)
            steady = SteadySolver(grid, walls).solve(case.reynolds, stop.is_set)
            if steady is not None:
                state.u[:], state.v[:] = steady
                state.last_rates = None
            self._publish(jumping=False)
            result = solver.run(state, on_check)
        if result.status != "unstable" and len(result.history):
            snapshot(result.state, result.history[-1])
            self._keep_recording(recorder.recording(result.state))
        return result.status
