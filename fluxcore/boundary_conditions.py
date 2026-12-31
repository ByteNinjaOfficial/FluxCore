"""Boundary conditions for the staggered grid.

Normal velocities lie exactly on the boundary faces, so they are set directly.
Tangential velocities lie half a cell away, so they are set through a ghost
value outside the domain: ghost = 2 * wall - inside.

Every boundary class offers the same three operations, so the solver works
with any of them:
    apply_normal(u, v)  set the velocities that lie on the boundary (in place)
    pad(u, v)           return copies with one layer of ghost values
    periodic_x          True when the left and right edges are joined
"""
from dataclasses import dataclass

import numpy as np


def _pad_u_y(u, bottom, top):
    """Add ghost rows so that u averages to the wall speed at each wall."""
    return np.vstack((2 * bottom - u[:1], u, 2 * top - u[-1:]))


def _pad_v_y(v):
    """Mirror v about the horizontal walls, where v = 0 on the face itself."""
    return np.vstack((-v[1:2], v, -v[-2:-1]))


@dataclass(frozen=True)
class CavityWalls:
    """Four solid walls. Each may slide along its own length."""

    top: float = 1.0
    bottom: float = 0.0
    left: float = 0.0
    right: float = 0.0
    periodic_x = False

    def apply_normal(self, u, v):
        """Allow no flow through any wall."""
        u[:, 0] = u[:, -1] = 0.0
        v[0] = v[-1] = 0.0

    def pad(self, u, v):
        """Return u as (ny+2, nx+3) and v as (ny+3, nx+2) with ghosts."""
        u_wide = np.hstack((-u[:, 1:2], u, -u[:, -2:-1]))
        v_wide = np.hstack((2 * self.left - v[:, :1], v,
                            2 * self.right - v[:, -1:]))
        return _pad_u_y(u_wide, self.bottom, self.top), _pad_v_y(v_wide)


@dataclass(frozen=True)
class PeriodicChannel:
    """Solid bottom and top walls that may slide; flow repeats in x."""

    top: float = 0.0
    bottom: float = 0.0
    periodic_x = True

    def apply_normal(self, u, v):
        """No flow through the walls; the first and last u faces are the same."""
        u[:, -1] = u[:, 0]
        v[0] = v[-1] = 0.0

    def pad(self, u, v):
        """Return u as (ny+2, nx+3) and v as (ny+3, nx+2) with ghosts."""
        u_wide = np.hstack((u[:, -2:-1], u, u[:, 1:2]))
        v_wide = np.hstack((v[:, -1:], v, v[:, :1]))
        return _pad_u_y(u_wide, self.bottom, self.top), _pad_v_y(v_wide)
