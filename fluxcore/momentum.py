"""Convection and diffusion of momentum on the staggered grid."""
import numpy as np

from .grid import Grid2D


def convection(u_pad, v_pad, grid: Grid2D):
    """Return d(uu)/dx + d(uv)/dy on u faces and d(uv)/dx + d(vv)/dy on v faces.

    Inputs are the padded velocities (ny+2, nx+3) and (ny+3, nx+2).
    Outputs have the shapes of u (ny, nx+1) and v (ny+1, nx).
    """
    u_centre = (u_pad[1:-1, 1:] + u_pad[1:-1, :-1]) / 2
    v_centre = (v_pad[1:, 1:-1] + v_pad[:-1, 1:-1]) / 2
    u_corner = (u_pad[1:, 1:-1] + u_pad[:-1, 1:-1]) / 2
    v_corner = (v_pad[1:-1, 1:] + v_pad[1:-1, :-1]) / 2
    uv = u_corner * v_corner
    on_u = np.diff(u_centre**2, axis=1) / grid.dx + np.diff(uv, axis=0) / grid.dy
    on_v = np.diff(uv, axis=1) / grid.dx + np.diff(v_centre**2, axis=0) / grid.dy
    return on_u, on_v


def laplacian(padded, grid: Grid2D):
    """Return the five-point Laplacian of a padded field, without its padding."""
    centre = padded[1:-1, 1:-1]
    return ((padded[1:-1, 2:] - 2 * centre + padded[1:-1, :-2]) / grid.dx**2
            + (padded[2:, 1:-1] - 2 * centre + padded[:-2, 1:-1]) / grid.dy**2)


def momentum_rate(u, v, grid: Grid2D, boundary, reynolds, body_force=(0.0, 0.0)):
    """Return du/dt and dv/dt from convection, viscosity and body force.

    Pressure is left out; the projection step adds its effect. Values on solid
    boundary faces have no meaning and are overwritten by the boundary.
    """
    u_pad, v_pad = boundary.pad(u, v)
    convection_u, convection_v = convection(u_pad, v_pad, grid)
    return (laplacian(u_pad, grid) / reynolds - convection_u + body_force[0],
            laplacian(v_pad, grid) / reynolds - convection_v + body_force[1])
