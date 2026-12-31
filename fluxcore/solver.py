"""Projection method and time loop."""
from dataclasses import dataclass, field

import numpy as np

from .diagnostics import cfl_number, max_divergence
from .grid import Grid2D
from .momentum import momentum_rate
from .operators import divergence
from .pressure import PressureSolver, face_gradient
from .settings import SolverSettings, choose_time_step

HISTORY_COLUMNS = ("step", "time", "change", "divergence", "pressure_residual", "cfl")


@dataclass
class FlowState:
    """Pressure (ny, nx), u (ny, nx+1), v (ny+1, nx), and the time reached."""

    p: np.ndarray
    u: np.ndarray
    v: np.ndarray
    time: float = 0.0
    step: int = 0
    last_rates: tuple | None = field(default=None, repr=False)


@dataclass
class RunResult:
    """Final state, how the run ended, and the history (HISTORY_COLUMNS)."""

    state: FlowState
    status: str
    time_step: float
    history: np.ndarray = field(repr=False)

    @property
    def converged(self):
        return self.status == "converged"


class ProjectionSolver:
    """Advance an incompressible flow in time: predict, solve, correct."""

    def __init__(self, grid: Grid2D, boundary, settings: SolverSettings):
        self.grid = grid
        self.boundary = boundary
        self.settings = settings
        self.time_step = choose_time_step(grid, settings)
        self.pressure = PressureSolver(grid, boundary.periodic_x)
        self._last_source = None

    def initial_state(self):
        """Return fluid at rest."""
        state = FlowState(*self.grid.zero_fields())
        self.boundary.apply_normal(state.u, state.v)
        return state

    def advance(self, state: FlowState):
        """Advance `state` by one time step, in place."""
        dt = self.time_step
        rate_u, rate_v = momentum_rate(state.u, state.v, self.grid, self.boundary,
                                       self.settings.reynolds, self.settings.body_force)
        # 1. Predict: convection, viscosity and body force, without pressure.
        if self.settings.scheme == "adams-bashforth":
            old_u, old_v = state.last_rates or (rate_u, rate_v)
            state.last_rates = rate_u, rate_v
            rate_u, rate_v = 1.5 * rate_u - 0.5 * old_u, 1.5 * rate_v - 0.5 * old_v
        state.u += dt * rate_u
        state.v += dt * rate_v
        self.boundary.apply_normal(state.u, state.v)
        # 2. Solve: find the pressure that removes the mass error.
        self._last_source = divergence(state.u, state.v, self.grid) / dt
        state.p = self.pressure.solve(self._last_source)
        # 3. Correct: subtract the pressure gradient.
        dpdx, dpdy = face_gradient(state.p, self.grid, self.boundary.periodic_x)
        state.u -= dt * dpdx
        state.v -= dt * dpdy
        self.boundary.apply_normal(state.u, state.v)
        state.time += dt
        state.step += 1

    def run(self, state: FlowState | None = None, on_check=None):
        """Advance until steady, unstable, stopped, or out of steps.

        on_check(state, row) is called after each convergence check, where row
        follows HISTORY_COLUMNS. It must not change the state. Returning True
        stops the run with the status "stopped".
        """
        state = state or self.initial_state()
        history, passed, status = [], 0, "not converged"
        while state.step < self.settings.max_steps:
            checking = (state.step + 1) % self.settings.check_interval == 0
            if checking:
                old_u, old_v = state.u.copy(), state.v.copy()
            self.advance(state)
            if not checking:
                continue
            change = max(np.abs(state.u - old_u).max(),
                         np.abs(state.v - old_v).max()) / self.time_step
            if not np.isfinite(change):
                status = "unstable"
                break
            history.append((state.step, state.time, change,
                            max_divergence(state.u, state.v, self.grid),
                            self.pressure.residual(state.p, self._last_source),
                            cfl_number(state.u, state.v, self.grid, self.time_step)))
            passed = passed + 1 if change < self.settings.tolerance else 0
            if passed >= self.settings.required_checks:
                status = "converged"
            stop_requested = on_check is not None and on_check(state, history[-1])
            if status == "converged":
                break
            if stop_requested:
                status = "stopped"
                break
        columns = len(HISTORY_COLUMNS)
        return RunResult(state, status, self.time_step,
                         np.array(history, dtype=float).reshape(-1, columns))
