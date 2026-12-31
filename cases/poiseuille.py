"""Poiseuille flow: a constant force drives fluid between two fixed walls.

The force plays the part of a constant pressure gradient. Its size is chosen so
that the exact peak velocity is 1.
Run from the project folder with: python -m cases.poiseuille
"""
import numpy as np

from fluxcore import Grid2D, PeriodicChannel, ProjectionSolver, SolverSettings

REYNOLDS = 10.0
FORCE = 8 / REYNOLDS


def exact_profile(y):
    """Return the exact steady velocity, a parabola with peak 1."""
    return 4 * y * (1 - y)


def solve_poiseuille(cells=32):
    """Return (result, grid) at steady state."""
    grid = Grid2D(nx=4, ny=cells)
    settings = SolverSettings(reynolds=REYNOLDS, body_force=(FORCE, 0.0))
    return ProjectionSolver(grid, PeriodicChannel(), settings).run(), grid


def main():
    previous = None
    for cells in (8, 16, 32):
        result, grid = solve_poiseuille(cells)
        error = np.abs(result.state.u[:, 0] - exact_profile(grid.y_centers)).max()
        order = "" if previous is None else f", order {np.log2(previous / error):.2f}"
        print(f"Poiseuille, {cells} cells: {result.status}, "
              f"largest error {error:.2e}{order}")
        previous = error


if __name__ == "__main__":
    main()
