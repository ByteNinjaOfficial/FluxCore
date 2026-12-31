"""Spatial finite differences; no flow boundary-condition model yet."""
import numpy as np
from .grid import Grid2D


def _array(field, shape, name):
    field = np.asarray(field, dtype=float)
    if field.shape != shape:
        raise ValueError(f"{name} shape must be {shape}; got {field.shape}")
    return field


def divergence(u, v, grid: Grid2D):
    """Return div(U) at all cell centers (1/s for SI velocity).
    The caller supplies the normal velocity at the physical boundary faces.
    """
    u = _array(u, (grid.ny, grid.nx + 1), "u")
    v = _array(v, (grid.ny + 1, grid.nx), "v")
    return np.diff(u, axis=1) / grid.dx + np.diff(v, axis=0) / grid.dy


def pressure_gradient(p, grid: Grid2D):
    """Return dp/dx, dp/dy on INTERIOR faces only, excluding wall faces.
    Shapes: (ny, nx-1), (ny-1, nx). Wall gradients depend on boundary conditions.
    """
    p = _array(p, (grid.ny, grid.nx), "p")
    return np.diff(p, axis=1) / grid.dx, np.diff(p, axis=0) / grid.dy


def laplacian_interior(phi, grid: Grid2D):
    """Return the central-difference Laplacian on interior cell centers.
    The first and last row and column are excluded until BCs are implemented.
    Shape: (ny-2, nx-2).
    """
    phi = _array(phi, (grid.ny, grid.nx), "phi")
    c = phi[1:-1, 1:-1]
    return ((phi[1:-1, 2:] - 2*c + phi[1:-1, :-2]) / grid.dx**2
            + (phi[2:, 1:-1] - 2*c + phi[:-2, 1:-1]) / grid.dy**2)
