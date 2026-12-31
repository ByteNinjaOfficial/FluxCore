"""Pressure equation, built from the solver's own gradient and divergence."""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from .grid import Grid2D
from .operators import divergence

# Largest net boundary flux accepted, relative to the size of the source term.
COMPATIBILITY_TOLERANCE = 1e-8


def face_gradient(p, grid: Grid2D, periodic_x=False):
    """Return dp/dx on all u faces and dp/dy on all v faces.

    Solid boundary faces get zero gradient. In a periodic direction the first
    and last faces both use the difference across the joined edge.
    """
    dpdx = np.zeros((grid.ny, grid.nx + 1))
    dpdy = np.zeros((grid.ny + 1, grid.nx))
    dpdx[:, 1:-1] = np.diff(p, axis=1) / grid.dx
    dpdy[1:-1] = np.diff(p, axis=0) / grid.dy
    if periodic_x:
        dpdx[:, 0] = dpdx[:, -1] = (p[:, 0] - p[:, -1]) / grid.dx
    return dpdx, dpdy


def _second_difference(n, spacing, periodic):
    """Return the 1D matrix (divergence of gradient) for n cells."""
    gradient = sp.diags([-np.ones(n), np.ones(n)], [-1, 0], shape=(n + 1, n)).tolil()
    gradient[0, 0] = 0
    gradient[n, n - 1] = 0
    if periodic:
        gradient[0, 0] = gradient[n, 0] = 1
        gradient[0, n - 1] = gradient[n, n - 1] = -1
    divergence_1d = sp.diags([-np.ones(n), np.ones(n)], [0, 1], shape=(n, n + 1))
    return (divergence_1d @ gradient.tocsr()) / spacing**2


class PressureSolver:
    """Solve div(grad p) = source with zero normal gradient at solid walls.

    Only pressure differences matter, so one cell is fixed during the solve and
    the result is then shifted to zero mean. The matrix is factorised once.
    """

    def __init__(self, grid: Grid2D, periodic_x=False):
        self.grid = grid
        self.periodic_x = periodic_x
        in_x = _second_difference(grid.nx, grid.dx, periodic_x)
        in_y = _second_difference(grid.ny, grid.dy, False)
        self.matrix = (sp.kron(sp.identity(grid.ny), in_x)
                       + sp.kron(in_y, sp.identity(grid.nx))).tocsc()
        # Fixing the first cell at zero removes its row and column. The rest is
        # symmetric, which lets SciPy use a faster ordering.
        self._factor = splu(self.matrix[1:, 1:], permc_spec="MMD_AT_PLUS_A",
                            diag_pivot_thresh=0.0,
                            options={"SymmetricMode": True})

    def solve(self, source):
        """Return the zero-mean pressure, shape (ny, nx)."""
        scale = np.abs(source).sum()
        # Rounding leaves a tiny net source even when the flow is balanced.
        if abs(source.sum()) > COMPATIBILITY_TOLERANCE * scale + 1e-9 * source.size:
            raise ValueError("net flow through the boundary is not zero, "
                             "so the pressure equation has no solution")
        pressure = np.zeros(source.size)
        pressure[1:] = self._factor.solve(source.ravel()[1:])
        pressure -= pressure.mean()
        return pressure.reshape(source.shape)

    def residual(self, pressure, source):
        """Return the largest error left in the original equations."""
        gradient = face_gradient(pressure, self.grid, self.periodic_x)
        return float(np.abs(divergence(*gradient, self.grid) - source).max())
