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

from .tunnel_grid import TunnelGrid
from .tunnel_pressure import TunnelPressure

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
    spare_rates: tuple | None = field(default=None, repr=False)  # arrays to write over


class MomentumRates:
    """Computes du/dt and dv/dt from convection and viscosity.

    This runs in every step, so it works in arrays that are made once and reused.
    Creating new ones each time took most of the run.
    """

    def __init__(self, grid: TunnelGrid, viscosity, mirror):
        """mirror: 1 if air slides past the side walls, -1 if it sticks to them."""
        g, nx, ny = grid, grid.nx, grid.ny
        dx, dy = g.cell_width, g.cell_height
        self._mirror = mirror
        self._per_dx, self._per_dy = 1 / dx, 1 / dy
        self._per_gap_x, self._per_gap_y = 1 / g.centre_gap_x, 1 / g.centre_gap_y
        # Viscosity divided by the distance between the two velocities compared.
        self._drag_dx = viscosity / np.r_[dx[0], dx, dx[-1]]
        self._drag_dy = viscosity / np.vstack((dy[:1], dy, dy[-1:]))
        self._drag_gap_x, self._drag_gap_y = viscosity / g.centre_gap_x, viscosity / g.centre_gap_y
        self._ub, self._vb = np.empty((ny + 2, nx + 3)), np.empty((ny + 3, nx + 2))
        self._uu, self._work_u = np.empty((ny, nx + 2)), np.empty((ny, nx + 2))
        self._vv, self._work_v = np.empty((ny + 2, nx)), np.empty((ny + 2, nx))
        self._uv, self._uv_x, self._uv_y = (np.empty((ny + 1, nx + 1)) for _ in range(3))
        self._part_u, self._part_v = np.empty((ny, nx + 1)), np.empty((ny + 1, nx))

    def _add_ghosts(self, u, v):
        """Copy u and v and add one layer: inlet, outlet (no change), and side walls."""
        ub, vb = self._ub, self._vb
        ub[1:-1, 1:-1] = u
        ub[0, 1:-1], ub[-1, 1:-1] = self._mirror * u[0], self._mirror * u[-1]
        ub[:, 0], ub[:, -1] = ub[:, 1], ub[:, -2]
        vb[1:-1, 1:-1] = v
        vb[0, 1:-1], vb[-1, 1:-1] = -v[1], -v[-2]
        vb[:, 0], vb[:, -1] = -vb[:, 1], vb[:, -2]
        return ub, vb

    @staticmethod
    def _square_flux(before, after, drag, flux, work):
        """flux = mean**2 - viscosity * slope, between neighbouring velocities."""
        np.add(before, after, out=flux)
        flux *= flux
        flux *= 0.25
        np.subtract(after, before, out=work)
        work *= drag
        flux -= work

    @staticmethod
    def _net_flow(flux, axis, per_length, out=None):
        """Return (flow in - flow out) / length for every cell of the velocity."""
        ends = (flux[:-1], flux[1:]) if axis == 0 else (flux[:, :-1], flux[:, 1:])
        out = np.subtract(*ends, out=out)
        out *= per_length
        return out

    def __call__(self, u, v, out=None):
        """Return du/dt (ny, nx+1) and dv/dt (ny+1, nx), written into `out` if given."""
        out_u, out_v = out or (None, None)
        ub, vb = self._add_ghosts(u, v)
        # Flux of momentum through each side: carried by the flow, less viscous.
        self._square_flux(ub[1:-1, :-1], ub[1:-1, 1:], self._drag_dx, self._uu, self._work_u)
        self._square_flux(vb[:-1, 1:-1], vb[1:, 1:-1], self._drag_dy, self._vv, self._work_v)
        below, above = ub[:-1, 1:-1], ub[1:, 1:-1]
        left, right = vb[1:-1, :-1], vb[1:-1, 1:]
        uv, uv_x, uv_y = self._uv, self._uv_x, self._uv_y
        np.add(below, above, out=uv)
        uv *= np.add(left, right, out=uv_x)
        uv *= 0.25
        np.subtract(above, below, out=uv_y)
        uv_y *= self._drag_gap_y
        np.subtract(uv, uv_y, out=uv_y)
        np.subtract(right, left, out=uv_x)
        uv_x *= self._drag_gap_x
        np.subtract(uv, uv_x, out=uv_x)
        rate_u = self._net_flow(self._uu, 1, self._per_gap_x, out_u)
        rate_u += self._net_flow(uv_y, 0, self._per_dy, self._part_u)
        rate_v = self._net_flow(self._vv, 0, self._per_gap_y, out_v)
        rate_v += self._net_flow(uv_x, 1, self._per_dx, self._part_v)
        return rate_u, rate_v


class TunnelSolver:
    """Advance the flow past an optional body."""

    def __init__(self, grid: TunnelGrid, settings: TunnelSettings, body=None):
        self.grid, self.settings, self.body = grid, settings, body
        self.time_step = settings.time_step or stable_time_step(grid, settings.reynolds)
        self.inlet = np.ones(grid.ny) if settings.inlet is None else np.asarray(settings.inlet)
        self._mirror = 1.0 if settings.walls == "slip" else -1.0
        # Arrays reused in every step, as in MomentumRates.
        self._work_u, self._work_v = np.empty((grid.ny, grid.nx + 1)), np.empty((grid.ny + 1, grid.nx))
        self._work_p, self._source = np.empty((grid.ny, grid.nx)), np.empty((grid.ny, grid.nx))
        self.pressure = TunnelPressure(grid)
        self._rates = MomentumRates(grid, 1 / settings.reynolds, self._mirror)
        self._slope_x = 1 / grid.centre_gap_x[1:-1]
        self._slope_y = 1 / grid.centre_gap_y[1:-1]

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

    def _subtract_gradient(self, u, v, p, dt):
        """Subtract dt * grad(p). Pressure is zero on the outlet itself."""
        along_x, along_y = self._work_u[:, 1:-1], self._work_v[1:-1]
        np.subtract(p[:, 1:], p[:, :-1], out=along_x)
        along_x *= dt * self._slope_x
        u[:, 1:-1] -= along_x
        np.subtract(p[1:], p[:-1], out=along_y)
        along_y *= dt * self._slope_y
        v[1:-1] -= along_y

    def _pressure_source(self, u, v, dt):
        """Return minus the mass error times cell area / dt."""
        source, along_y = self._source, self._work_p
        np.subtract(u[:, :-1], u[:, 1:], out=source)
        source *= self.grid.cell_height / dt
        np.subtract(v[:-1], v[1:], out=along_y)
        along_y *= self.grid.cell_width / dt
        source += along_y
        return source

    def _choose_time_step(self, state):
        """Return a shorter step when the flow is faster than expected."""
        if self.settings.time_step or state.step % STEPS_BETWEEN_CHECKS:
            return state.last_time_step or self.time_step
        fastest = max(TOP_SPEED, np.abs(state.u).max(), np.abs(state.v).max())
        return stable_time_step(self.grid, self.settings.reynolds, fastest)

    def advance(self, state: TunnelState):
        """Advance `state` by one time step, in place."""
        g, dt, u, v = self.grid, self._choose_time_step(state), state.u, state.v
        rates = self._rates(u, v, state.spare_rates)
        old = state.last_rates or tuple(rate.copy() for rate in rates)
        # Adams-Bashforth weight of the last rates; 1/2 when the step is unchanged.
        back = dt / (state.last_time_step or dt) / 2
        # The wake is carried out through the outlet at the mean speed.
        outlet = u[:, -1] - dt * self.inlet.mean() * (u[:, -1] - u[:, -2]) / g.cell_width[-1]
        # 1. Predict with the last pressure.
        for velocity, new, before, work in ((u, rates[0], old[0], self._work_u),
                                            (v, rates[1], old[1], self._work_v)):
            velocity += np.multiply(new, dt * (1 + back), out=work)
            velocity -= np.multiply(before, dt * back, out=work)
        self._subtract_gradient(u, v, state.p, dt)
        u[:, 0], u[:, -1] = self.inlet, outlet
        v[0] = v[-1] = 0.0
        # 2. Stop the fluid on the body.
        if self.body is not None:
            state.force = self.body.hold(u, v, dt)
        # 3. Solve for the pressure change that removes the mass error, and correct.
        change = self.pressure.solve(self._pressure_source(u, v, dt))
        self._subtract_gradient(u, v, change, dt)
        u[:, -1] += dt * change[:, -1] / (g.cell_width[-1] / 2)
        state.p += change
        state.last_rates, state.spare_rates, state.last_time_step = rates, old, dt
        state.time += dt
        state.step += 1
