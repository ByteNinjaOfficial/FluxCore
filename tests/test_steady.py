import unittest

import numpy as np

from fluxcore import CavityWalls, Grid2D, ProjectionSolver, SolverSettings
from fluxcore.diagnostics import max_divergence
from fluxcore.steady import SteadySolver


class TestSteadySolver(unittest.TestCase):
    def test_same_flow_as_time_stepping(self):
        """Every wall moves and the box is not square, so no term can hide."""
        grid = Grid2D(nx=16, ny=24, lx=1.0, ly=1.4)
        walls = CavityWalls(top=1.0, bottom=-0.3, left=0.5, right=0.2)
        stepped = ProjectionSolver(grid, walls, SolverSettings(100, tolerance=1e-9)).run()
        self.assertTrue(stepped.converged)
        u, v = SteadySolver(grid, walls).solve(100)
        np.testing.assert_allclose(u, stepped.state.u, atol=1e-8)
        np.testing.assert_allclose(v, stepped.state.v, atol=1e-8)
        self.assertLess(max_divergence(u, v, grid), 1e-12)

    def test_time_steps_leave_a_fast_flow_unchanged(self):
        grid, walls = Grid2D(nx=48, ny=48), CavityWalls(top=1.0)
        solver = ProjectionSolver(grid, walls, SolverSettings(3200, scheme="adams-bashforth"))
        state = solver.initial_state()
        state.u[:], state.v[:] = SteadySolver(grid, walls).solve(3200)
        before = state.u.copy()
        for _ in range(50):
            solver.advance(state)
        self.assertLess(np.abs(state.u - before).max(), 1e-9)

    def test_failure_and_stopping_are_reported(self):
        solver = SteadySolver(Grid2D(nx=16, ny=16), CavityWalls(top=1.0))
        self.assertIsNone(solver.solve(100, should_stop=lambda: True))
        coarse = SteadySolver(Grid2D(nx=32, ny=32), CavityWalls(top=1.0))
        self.assertIsNone(coarse.solve(8000))


if __name__ == "__main__":
    unittest.main()
