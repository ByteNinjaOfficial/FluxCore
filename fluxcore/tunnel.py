"""Projection method for a wind tunnel: flow enters on the left, leaves on the right.

Non-dimensional variables: the oncoming speed and the body length are 1.
Differences from the cavity solver:
- the grid is stretched, so spacings are arrays;
- convection and diffusion use the second-order Adams-Bashforth step;
- each step starts from the last pressure and solves only for its change, which
  keeps the fluid still on the body after the correction.
"""
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from .tunnel_grid import TunnelGrid

DIFFUSION_SAFETY = 0.7
CFL = 0.35  # fraction of a cell the fastest fluid may cross in one step
TOP_SPEED = 1.6  # flow speeds up around a body; used to choose the first step
STEPS_BETWEEN_CHECKS = 5  # how often the step is matched to the actual top speed


@dataclass(frozen=True)
class TunnelSettings:
    """reynolds: based on the oncoming speed and body length.
    walls: "slip" lets air slide past the side walls; "no-slip" makes a channel.
    inlet: oncoming u for each row of cells, or None for a uniform speed of 1.
    """

    reynolds: float
    walls: str = "slip"
    inlet: np.ndarray | None = None
    time_step: float | None = None

    def __post_init__(self):
        if not self.reynolds > 0:
            raise ValueError("reynolds must be positive")
        if self.walls not in ("slip", "no-slip"):
            raise ValueError('walls must be "slip" or "no-slip"')


def stable_time_step(grid: TunnelGrid, reynolds, speed=TOP_SPEED):
    """Return a time step inside the diffusion and convection limits."""
    h = min(grid.cell_width.min(), grid.cell_height.min())
    # Adams-Bashforth allows half the diffusion step of forward Euler.
    return min(DIFFUSION_SAFETY * reynolds * h**2 / 8, CFL * h / speed)


@dataclass
class TunnelState:
    """Pressure (ny, nx), u (ny, nx+1), v (ny+1, nx); force is (drag, lift)."""

    p: np.ndarray
    u: np.ndarray
    v: np.ndarray
    time: float = 0.0
    step: int = 0
    force: tuple = (0.0, 0.0)
    last_rates: tuple | None = field(default=None, repr=False)
    last_time_step: float | None = None


class TunnelSolver:
    """Advance the flow past an optional body."""

    def __init__(self, grid: TunnelGrid, settings: TunnelSettings, body=None):
        self.grid, self.settings, self.body = grid, settings, body
        self.time_step = settings.time_step or stable_time_step(grid, settings.reynolds)
        self.inlet = np.ones(grid.ny) if settings.inlet is None else np.asarray(settings.inlet)
        self._mirror = 1.0 if settings.walls == "slip" else -1.0
        self._area = grid.cell_height * grid.cell_width
        self._factor = splu(self._pressure_matrix(), permc_spec="MMD_AT_PLUS_A",
                            diag_pivot_thresh=0.0, options={"SymmetricMode": True})

    def _pressure_matrix(self):
        """Minus (divergence of gradient) times cell area, which is symmetric."""
        g = self.grid

        def one_way(gap, open_end):
            n = len(gap) - 1
            conduct = 1 / gap
            conduct[0] = 0.0
            conduct[-1] = 2 * conduct[-1] if open_end else 0.0
            return sp.diags([-conduct[1:-1], conduct[:-1] + conduct[1:], -conduct[1:-1]],
                            [-1, 0, 1], shape=(n, n))

        return (sp.kron(sp.diags(g.cell_height.ravel()), one_way(g.centre_gap_x, True))
                + sp.kron(one_way(g.centre_gap_y.ravel(), False), sp.diags(g.cell_width))).tocsc()

    def initial_state(self, disturbance=0.0):
        """Return the oncoming flow everywhere.

        disturbance: strength of a brief sideways swirl behind the body. It lets
        a symmetric wake start to swing sooner, and washes out of the tunnel.
        """
        g = self.grid
        u = np.repeat(self.inlet[:, None], g.nx + 1, axis=1).astype(float)
        x, y = np.meshgrid(g.x_centers, g.y_faces)
        v = disturbance * np.exp(-4 * ((x - 1.5)**2 + y**2))
        v[0] = v[-1] = 0.0
        return TunnelState(np.zeros((g.ny, g.nx)), u, v)

    def divergence(self, u, v):
        """Return the mass error in every cell."""
        return np.diff(u, axis=1) / self.grid.cell_width + np.diff(v, axis=0) / self.grid.cell_height

    def _rates(self, u, v):
        """Return du/dt and dv/dt from convection and viscosity."""
        g, m = self.grid, self._mirror
        # One layer of ghost values: inlet, outlet (no change), and side walls.
        ub = np.vstack((m * u[:1], u, m * u[-1:]))
        ub = np.hstack((ub[:, :1], ub, ub[:, -1:]))
        vb = np.vstack((-v[1:2], v, -v[-2:-1]))
        vb = np.hstack((-vb[:, :1], vb, vb[:, -1:]))
        dx, dy, gx, gy = g.cell_width, g.cell_height, g.centre_gap_x, g.centre_gap_y
        dx_wide = np.r_[dx[0], dx, dx[-1]]
        dy_wide = np.vstack((dy[:1], dy, dy[-1:]))
        u_mid = (ub[1:-1, 1:] + ub[1:-1, :-1]) / 2
        v_mid = (vb[1:, 1:-1] + vb[:-1, 1:-1]) / 2
        u_corner = (ub[1:, 1:-1] + ub[:-1, 1:-1]) / 2
        v_corner = (vb[1:-1, 1:] + vb[1:-1, :-1]) / 2
        nu = 1 / self.settings.reynolds
        # Flux of momentum through each side: carried by the flow, less viscous.
        uu = u_mid**2 - nu * np.diff(ub[1:-1], axis=1) / dx_wide
        uv_y = u_corner * v_corner - nu * np.diff(ub[:, 1:-1], axis=0) / gy
        uv_x = u_corner * v_corner - nu * np.diff(vb[1:-1], axis=1) / gx
        vv = v_mid**2 - nu * np.diff(vb[:, 1:-1], axis=0) / dy_wide
        return (-np.diff(uu, axis=1) / gx - np.diff(uv_y, axis=0) / dy,
                -np.diff(uv_x, axis=1) / dx - np.diff(vv, axis=0) / gy)

    def _subtract_gradient(self, u, v, p, dt):
        """Subtract dt * grad(p). Pressure is zero on the outlet itself."""
        g = self.grid
        u[:, 1:-1] -= dt * np.diff(p, axis=1) / g.centre_gap_x[1:-1]
        v[1:-1] -= dt * np.diff(p, axis=0) / g.centre_gap_y[1:-1]

    def _choose_time_step(self, state):
        """Return a shorter step when the flow is faster than expected."""
        if self.settings.time_step or state.step % STEPS_BETWEEN_CHECKS:
            return state.last_time_step or self.time_step
        fastest = max(TOP_SPEED, np.abs(state.u).max(), np.abs(state.v).max())
        return stable_time_step(self.grid, self.settings.reynolds, fastest)

    def advance(self, state: TunnelState):
        """Advance `state` by one time step, in place."""
        g, dt, u, v = self.grid, self._choose_time_step(state), state.u, state.v
        rates = self._rates(u, v)
        old = state.last_rates or rates
        # Adams-Bashforth weight of the last rates; 1/2 when the step is unchanged.
        back = dt / (state.last_time_step or dt) / 2
        # The wake is carried out through the outlet at the mean speed.
        outlet = u[:, -1] - dt * self.inlet.mean() * (u[:, -1] - u[:, -2]) / g.cell_width[-1]
        # 1. Predict with the last pressure.
        u += dt * ((1 + back) * rates[0] - back * old[0])
        v += dt * ((1 + back) * rates[1] - back * old[1])
        self._subtract_gradient(u, v, state.p, dt)
        u[:, 0], u[:, -1] = self.inlet, outlet
        v[0] = v[-1] = 0.0
        # 2. Stop the fluid on the body.
        if self.body is not None:
            state.force = self.body.hold(u, v, dt)
        # 3. Solve for the pressure change that removes the mass error, and correct.
        source = -self.divergence(u, v) * self._area / dt
        change = self._factor.solve(source.ravel()).reshape(state.p.shape)
        self._subtract_gradient(u, v, change, dt)
        u[:, -1] += dt * change[:, -1] / (g.cell_width[-1] / 2)
        state.p += change
        state.last_rates, state.last_time_step = rates, dt
        state.time += dt
        state.step += 1
