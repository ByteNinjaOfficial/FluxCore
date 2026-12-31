"""Read-only measurements of a flow field. Nothing here changes the flow."""
import numpy as np

from .grid import Grid2D
from .operators import divergence


def max_divergence(u, v, grid: Grid2D):
    """Return the largest mass-conservation error in any cell."""
    return float(np.abs(divergence(u, v, grid)).max())


def cfl_number(u, v, grid: Grid2D, time_step):
    """Return the convective CFL number of the current field."""
    return float(time_step * (np.abs(u).max() / grid.dx + np.abs(v).max() / grid.dy))


def cell_centre_velocity(u, v):
    """Return u and v averaged to cell centres, each (ny, nx)."""
    return (u[:, 1:] + u[:, :-1]) / 2, (v[1:] + v[:-1]) / 2


def _at_middle(face_values, face_positions, middle):
    """Interpolate rows of face values linearly to one position."""
    index = np.clip(np.searchsorted(face_positions, middle), 1, len(face_positions) - 1)
    left, right = face_positions[index - 1], face_positions[index]
    weight = (middle - left) / (right - left)
    return (1 - weight) * face_values[index - 1] + weight * face_values[index]


def vertical_centreline_u(u, grid: Grid2D, boundary):
    """Return y and u along x = lx/2, including both wall values."""
    profile = _at_middle(u.T, grid.x_faces, grid.lx / 2)
    return (np.r_[0.0, grid.y_centers, grid.ly],
            np.r_[boundary.bottom, profile, boundary.top])


def horizontal_centreline_v(v, grid: Grid2D, boundary):
    """Return x and v along y = ly/2, including both wall values."""
    profile = _at_middle(v, grid.y_faces, grid.ly / 2)
    return (np.r_[0.0, grid.x_centers, grid.lx],
            np.r_[boundary.left, profile, boundary.right])


def stream_function(u, grid: Grid2D):
    """Return the stream function at cell corners, (ny+1, nx+1), zero at y = 0."""
    return np.vstack((np.zeros(grid.nx + 1), np.cumsum(u * grid.dy, axis=0)))


def _parabola_minimum(values, index):
    """Return the minimum of a parabola through three points, and its offset."""
    before, middle, after = values[index - 1:index + 2]
    curvature = before - 2 * middle + after
    offset = (before - after) / (2 * curvature)
    return middle - (before - after)**2 / (8 * curvature), offset


def profile_minimum(values):
    """Return the interior minimum of a uniformly spaced profile.

    The wall values at both ends are half a cell away, so they are not used.
    """
    interior = values[1:-1]
    index = int(np.clip(interior.argmin(), 1, len(interior) - 2))
    return float(_parabola_minimum(interior, index)[0])


def primary_vortex(u, grid: Grid2D):
    """Return x, y and stream function at the centre of a clockwise vortex."""
    psi = stream_function(u, grid)
    j, i = np.unravel_index(psi.argmin(), psi.shape)
    if not (0 < j < grid.ny and 0 < i < grid.nx):
        raise ValueError("no clockwise vortex inside the domain")
    in_x, shift_x = _parabola_minimum(psi[j], i)
    in_y, shift_y = _parabola_minimum(psi[:, i], j)
    value = in_x + in_y - psi[j, i]
    return (float(grid.x_faces[i] + shift_x * grid.dx),
            float(grid.y_faces[j] + shift_y * grid.dy), float(value))
