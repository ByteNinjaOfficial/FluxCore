"""Couette flow: the top wall slides and drags the fluid along.

Run from the project folder with: python -m cases.couette
"""
import numpy as np

from fluxcore import Grid2D, PeriodicChannel, ProjectionSolver, SolverSettings

REYNOLDS = 10.0


def exact_start_up(y, time, reynolds, terms=200):
    """Return the exact u(y, t) after the top wall starts suddenly."""
    n = np.arange(1, terms + 1)[:, None]
    decay = np.exp(-(n * np.pi)**2 * time / reynolds)
    series = 2 * (-1.0)**n / (n * np.pi) * np.sin(n * np.pi * y) * decay
    return y + series.sum(axis=0)


def solve_couette(cells=32, stop_time=None):
    """Return (result, grid). Stops at stop_time, or when steady if None."""
    grid = Grid2D(nx=4, ny=cells)
    settings = SolverSettings(reynolds=REYNOLDS)
    solver = ProjectionSolver(grid, PeriodicChannel(top=1.0), settings)
    if stop_time is not None:
        steps = max(1, round(stop_time / solver.time_step))
        settings = SolverSettings(reynolds=REYNOLDS, max_steps=steps)
        solver = ProjectionSolver(grid, PeriodicChannel(top=1.0), settings)
    return solver.run(), grid


def main():
    result, grid = solve_couette()
    error = np.abs(result.state.u[:, 0] - grid.y_centers).max()
    print(f"Couette, {grid.ny} cells: {result.status}, largest error {error:.2e}")


if __name__ == "__main__":
    main()
