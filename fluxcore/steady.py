"""Solve directly for the steady flow in a closed box, without stepping through time.

Setting du/dt = 0 in the solver's own difference equations leaves one set of
nonlinear equations. Newton's method solves it: treat the equations as linear
around the current guess, solve, and repeat. A few repeats replace many
thousands of time steps, and the answer is the same discrete steady flow.

Two steps make the equations small:
- velocities are written as differences of the stream function psi at the cell
  corners, so mass is conserved exactly;
- taking the curl of the momentum equations removes the pressure.
"""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from .grid import Grid2D

FIRST_REYNOLDS = 400.0  # Newton's method reaches this from fluid at rest
REYNOLDS_GROWTH = 2.0  # then climb by this factor, starting from the last answer
ROUGH, EXACT = 1e-3, 1e-10  # last correction to psi at each stage, and at the end
MOST_REPEATS = 15
SMALLEST_FRACTION = 0.02  # give up when even this part of a Newton step does not help


def _between_cells(n, spacing):
    """Return the (n-1, n) matrices for the slope and mean of neighbouring cells."""
    ones = np.ones(n - 1)
    slope = sp.diags([-ones / spacing, ones / spacing], [0, 1], shape=(n - 1, n))
    mean = sp.diags([ones / 2, ones / 2], [0, 1], shape=(n - 1, n))
    return slope, mean


def _along_wall(slope, n, spacing):
    """Second difference of a velocity half a cell from the wall at each end."""
    ghosts = np.zeros(n)
    ghosts[[0, -1]] = 2 / spacing**2  # from ghost = 2 * wall - inside
    return -(slope.T @ slope) - sp.diags(ghosts)


class SteadySolver:
    """Finds the steady flow for a box with sliding walls (CavityWalls)."""

    def __init__(self, grid: Grid2D, walls):
        self.grid = grid
        nx, ny = grid.nx, grid.ny
        slope_x, mean_x = _between_cells(nx, grid.dx)
        slope_y, mean_y = _between_cells(ny, grid.dy)

        def both(in_y, in_x):
            return sp.kron(in_y, in_x, format="csr")

        def every(n):
            return sp.identity(n)

        # u = d(psi)/dy on the inner u faces, v = -d(psi)/dx on the inner v faces.
        self._u = both(-slope_y.T, every(nx - 1))
        self._v = both(every(ny - 1), slope_x.T)

        def curl(on_u, on_v):
            return self._u.T @ on_u + self._v.T @ on_v

        # Velocities that carry momentum, as in momentum.convection.
        self._u_centre = both(every(ny), mean_x.T) @ self._u
        self._v_centre = both(mean_y.T, every(nx)) @ self._v
        self._u_corner = both(mean_y, every(nx - 1)) @ self._u
        self._v_corner = both(every(ny - 1), mean_x) @ self._v
        # Curl of the slopes of uu, uv and vv.
        self._from_uu = (self._u.T @ both(every(ny), slope_x)).tocsr()
        self._from_uv = curl(both(-slope_y.T, every(nx - 1)),
                             both(every(ny - 1), -slope_x.T)).tocsr()
        self._from_vv = (self._v.T @ both(slope_y, every(nx))).tocsr()
        # Viscosity, and the pull of the sliding walls.
        on_u = (both(every(ny), -(slope_x @ slope_x.T))
                + both(_along_wall(slope_y, ny, grid.dy), every(nx - 1)))
        on_v = (both(-(slope_y @ slope_y.T), every(nx))
                + both(every(ny - 1), _along_wall(slope_x, nx, grid.dx)))
        self._viscous = curl(on_u @ self._u, on_v @ self._v).tocsr()
        pull_u, pull_v = np.zeros((ny, nx - 1)), np.zeros((ny - 1, nx))
        pull_u[0] += 2 * walls.bottom / grid.dy**2
        pull_u[-1] += 2 * walls.top / grid.dy**2
        pull_v[:, 0] += 2 * walls.left / grid.dx**2
        pull_v[:, -1] += 2 * walls.right / grid.dx**2
        self._pull = curl(pull_u.ravel(), pull_v.ravel())

    def _imbalance(self, psi, reynolds):
        """Return the curl of du/dt. It is zero in steady flow."""
        return ((self._viscous @ psi + self._pull) / reynolds
                - self._from_uu @ (self._u_centre @ psi)**2
                - self._from_uv @ ((self._u_corner @ psi) * (self._v_corner @ psi))
                - self._from_vv @ (self._v_centre @ psi)**2)

    def _slope(self, psi, reynolds):
        """Return the matrix of changes in the imbalance for small changes in psi."""
        def times(values, matrix):
            return sp.diags(values) @ matrix

        return (self._viscous / reynolds
                - self._from_uu @ times(2 * (self._u_centre @ psi), self._u_centre)
                - self._from_uv @ (times(self._v_corner @ psi, self._u_corner)
                                   + times(self._u_corner @ psi, self._v_corner))
                - self._from_vv @ times(2 * (self._v_centre @ psi), self._v_centre)).tocsc()

    def _newton(self, psi, reynolds, target, should_stop):
        """Return psi once the next correction to it is below `target`, or None."""
        for _ in range(MOST_REPEATS):
            if should_stop():
                return None
            factor = splu(self._slope(psi, reynolds), permc_spec="MMD_AT_PLUS_A",
                          diag_pivot_thresh=0.01, options={"SymmetricMode": True})
            step, fraction = -factor.solve(self._imbalance(psi, reynolds)), 1.0
            size = np.abs(step).max()
            if not np.isfinite(size):
                return None
            if size <= target:
                return psi + step
            # Take the whole step, or a part of it if that would overshoot. A good
            # step leaves less to correct, judged with the same matrix.
            while True:
                trial = psi + fraction * step
                if np.abs(factor.solve(self._imbalance(trial, reynolds))).max() < size:
                    break
                fraction /= 2
                if fraction < SMALLEST_FRACTION:
                    return None
            psi = trial
        return None

    def solve(self, reynolds, should_stop=lambda: False):
        """Return the steady u (ny, nx+1) and v (ny+1, nx), or None if not found.

        should_stop: called between repeats; return True to give up early.
        """
        grid = self.grid
        psi, now = np.zeros((grid.ny - 1) * (grid.nx - 1)), min(reynolds, FIRST_REYNOLDS)
        while True:
            last = now == reynolds
            psi = self._newton(psi, now, EXACT if last else ROUGH, should_stop)
            if psi is None or last:
                break
            now = min(reynolds, now * REYNOLDS_GROWTH)
        if psi is None:
            return None
        _, u, v = grid.zero_fields()
        u[:, 1:-1] = (self._u @ psi).reshape(grid.ny, grid.nx - 1)
        v[1:-1] = (self._v @ psi).reshape(grid.ny - 1, grid.nx)
        return u, v
