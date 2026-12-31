"""Draw flow fields and histories on Matplotlib axes. The data is only read."""
import numpy as np

from .diagnostics import cell_centre_velocity, stream_function
from .grid import Grid2D
from .solver import HISTORY_COLUMNS


def _format_domain(ax, grid: Grid2D, title):
    ax.set(xlabel="x / L", ylabel="y / L", title=title, aspect="equal",
           xlim=(0, grid.lx), ylim=(0, grid.ly))


def plot_speed(ax, state, grid: Grid2D, title="", arrows=16):
    """Draw filled contours of speed with velocity arrows. Return the contours."""
    u, v = cell_centre_velocity(state.u, state.v)
    contours = ax.contourf(grid.x_centers, grid.y_centers, np.hypot(u, v),
                           levels=np.linspace(0, 1, 21), cmap="viridis")
    skip_x, skip_y = max(1, grid.nx // arrows), max(1, grid.ny // arrows)
    at = np.s_[skip_y // 2::skip_y, skip_x // 2::skip_x]
    ax.quiver(grid.x_centers[at[1]], grid.y_centers[at[0]], u[at], v[at],
              color="white", scale=8, width=0.004)
    _format_domain(ax, grid, title)
    return contours


def plot_pressure(ax, state, grid: Grid2D, title="", limit=0.12):
    """Draw relative pressure (zero mean). Values beyond +-limit are capped.

    The pressure is singular at the two lid corners, so an uncapped scale would
    hide the rest of the field. Return the contours.
    """
    contours = ax.contourf(grid.x_centers, grid.y_centers, state.p,
                           levels=np.linspace(-limit, limit, 25), cmap="RdBu_r",
                           extend="both")
    _format_domain(ax, grid, title)
    return contours


def plot_streamlines(ax, state, grid: Grid2D, title=""):
    """Draw stream-function contours, with extra levels for corner vortices."""
    psi = stream_function(state.u, grid)
    main = np.linspace(psi.min(), 0, 12)[:-1]
    ax.contour(grid.x_faces, grid.y_faces, psi, levels=np.r_[main, -1e-3, -1e-4],
               colors="#1f5fa8", linestyles="solid", linewidths=0.9)
    corner = [level for level in (1e-6, 1e-5, 1e-4, 5e-4, 1e-3) if level < psi.max()]
    if corner:
        ax.contour(grid.x_faces, grid.y_faces, psi, levels=corner,
                   colors="#c4501b", linewidths=0.9)
    _format_domain(ax, grid, title)


def plot_history(ax, result, title=""):
    """Draw velocity change, divergence and pressure residual against time."""
    history = dict(zip(HISTORY_COLUMNS, result.history.T))
    for name, label in (("change", "velocity change per unit time"),
                        ("pressure_residual", "pressure equation residual"),
                        ("divergence", "largest divergence")):
        ax.semilogy(history["time"], history[name], label=label, lw=1.4)
    ax.set(xlabel="time, t U / L", title=title)
    ax.grid(alpha=0.3)
