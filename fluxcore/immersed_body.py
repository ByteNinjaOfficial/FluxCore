"""A solid body inside the flow, held by forces at points on its surface.

The grid does not follow the body. Each surface point reads the fluid velocity
around it and pushes back just enough to stop it (immersed boundary method,
direct forcing). The pushes also give the lift and drag.
"""
import numpy as np
import scipy.sparse as sp

from .shapes import evenly_spaced
from .tunnel_grid import TunnelGrid

POINT_SPACING = 1.3  # distance between surface points, in cells
WEAKEST_MODE = 1e-3  # patterns of force this weak are dropped, relative to the largest


def smooth_weight(distance):
    """Three-cell weight of Roma, Peskin and Berger (1999); distance in cells."""
    r = np.abs(distance)
    inner = (1 + np.sqrt(np.maximum(0, 1 - 3 * r**2))) / 3
    outer = (5 - 3 * r - np.sqrt(np.maximum(0, 1 - 3 * (1 - r)**2))) / 6
    return np.where(r <= 0.5, inner, np.where(r <= 1.5, outer, 0.0))


def _reading_matrix(points, x, y, h):
    """Return the matrix that averages a field at positions (y, x) onto the points."""
    rows, columns, values = [], [], []
    for k, (px, py) in enumerate(points):
        i = np.flatnonzero(np.abs(x - px) < 1.5 * h)
        j = np.flatnonzero(np.abs(y - py) < 1.5 * h)
        weight = np.outer(smooth_weight((y[j] - py) / h), smooth_weight((x[i] - px) / h))
        rows.append(np.full(weight.size, k))
        columns.append((j[:, None] * len(x) + i).ravel())
        values.append(weight.ravel())
    shape = (len(points), len(x) * len(y))
    return sp.csr_matrix((np.concatenate(values),
                          (np.concatenate(rows), np.concatenate(columns))), shape=shape)


class ImmersedBody:
    """A fixed body given by a closed outline inside the uniform part of the grid."""

    def __init__(self, outline, grid: TunnelGrid):
        self.outline = np.asarray(outline, dtype=float)
        self.h = float(grid.cell_width.min())
        self.points = evenly_spaced(self.outline, POINT_SPACING * self.h)
        self._read_u = _reading_matrix(self.points, grid.x_faces, grid.y_centers, self.h)
        self._read_v = _reading_matrix(self.points, grid.x_centers, grid.y_faces, self.h)
        for read in (self._read_u, self._read_v):
            if not np.allclose(read.sum(axis=1), 1):
                raise ValueError("the body must lie inside the uniform part of the grid")
        # Only the few faces near the surface feel the body.
        self._near_u, self._spread_u = self._spreading(self._read_u)
        self._near_v, self._spread_v = self._spreading(self._read_v)
        self._solve_u = self._force_solver(self._read_u)
        self._solve_v = self._force_solver(self._read_v)

    def _spreading(self, read):
        """Return the faces next to the body, and the matrix from pushes to their change."""
        near = np.unique(read.indices)
        return near, (read[:, near].T / self.h**2).tocsr()

    def _force_solver(self, read):
        """Return the matrix from surface velocities to the pushes that cancel them."""
        response = (read @ read.T).toarray() / self.h**2
        return np.linalg.pinv(response, rcond=WEAKEST_MODE, hermitian=True)

    def surface_velocity(self, u, v):
        """Return u and v of the fluid at the surface points; zero is ideal."""
        return self._read_u @ u.ravel(), self._read_v @ v.ravel()

    def hold(self, u, v, dt):
        """Stop the fluid at the surface, in place. Return the force on the body (x, y)."""
        at_u, at_v = self.surface_velocity(u, v)
        push_u, push_v = -self._solve_u @ at_u, -self._solve_v @ at_v
        u.flat[self._near_u] += self._spread_u @ push_u
        v.flat[self._near_v] += self._spread_v @ push_v
        return -push_u.sum() / dt, -push_v.sum() / dt
