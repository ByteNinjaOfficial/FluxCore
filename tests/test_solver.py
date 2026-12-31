import tempfile
import unittest
from pathlib import Path

import numpy as np

from benchmarks.ghia import compare_with_ghia
from cases.couette import exact_start_up, solve_couette
from cases.poiseuille import exact_profile, solve_poiseuille
from fluxcore import CavityWalls, Grid2D, ProjectionSolver, SolverSettings
from fluxcore.diagnostics import max_divergence, primary_vortex
from fluxcore.settings import choose_time_step, faster_scheme, time_step_limits
from fluxcore.storage import load_run, save_run


class TestSettings(unittest.TestCase):
    def test_smallest_limit_is_used(self):
        g = Grid2D(nx=32, ny=32)
        limits = time_step_limits(g, 400)
        self.assertAlmostEqual(limits["convection"], 0.005)
        self.assertAlmostEqual(choose_time_step(g, SolverSettings(400)), 0.004)

    def test_both_schemes_reach_the_same_steady_flow(self):
        grid, walls = Grid2D(nx=16, ny=16), CavityWalls()
        euler, second = (ProjectionSolver(grid, walls, SolverSettings(400, scheme=name)).run()
                         for name in ("euler", "adams-bashforth"))
        self.assertTrue(euler.converged and second.converged)
        self.assertLess(second.state.step, euler.state.step)
        np.testing.assert_allclose(second.state.u, euler.state.u, atol=5e-5)

    def test_faster_scheme_depends_on_the_reynolds_number(self):
        grid = Grid2D(nx=64, ny=64)
        self.assertEqual(faster_scheme(grid, 20), "euler")
        self.assertEqual(faster_scheme(grid, 5000), "adams-bashforth")

    def test_invalid_settings(self):
        for bad in ({"reynolds": 0}, {"reynolds": 100, "time_step": -1},
                    {"reynolds": 100, "tolerance": 0}, {"reynolds": 100, "scheme": "magic"}):
            with self.assertRaises(ValueError):
                SolverSettings(**bad)


class TestExactFlows(unittest.TestCase):
    def test_couette_steady_profile(self):
        result, grid = solve_couette(cells=16)
        self.assertTrue(result.converged)
        expected = np.repeat(grid.y_centers[:, None], grid.nx + 1, axis=1)
        np.testing.assert_allclose(result.state.u, expected, atol=1e-5)
        np.testing.assert_allclose(result.state.v, 0.0, atol=1e-12)

    def test_couette_start_up(self):
        result, grid = solve_couette(cells=32, stop_time=0.5)
        exact = exact_start_up(grid.y_centers, result.state.time, reynolds=10.0)
        np.testing.assert_allclose(result.state.u[:, 0], exact, atol=2e-3)

    def test_poiseuille_is_second_order(self):
        errors = []
        for cells in (8, 16, 32):
            result, grid = solve_poiseuille(cells)
            self.assertTrue(result.converged)
            errors.append(np.abs(result.state.u[:, 0]
                                 - exact_profile(grid.y_centers)).max())
        for coarse, fine in zip(errors[:-1], errors[1:]):
            self.assertAlmostEqual(np.log2(coarse / fine), 2.0, delta=0.05)


class TestCavity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = Grid2D(nx=32, ny=32)
        cls.settings = SolverSettings(reynolds=100)
        cls.walls = CavityWalls()
        cls.result = ProjectionSolver(cls.grid, cls.walls, cls.settings).run()

    def test_converges_and_conserves_mass(self):
        self.assertTrue(self.result.converged)
        state = self.result.state
        self.assertLess(max_divergence(state.u, state.v, self.grid), 1e-10)

    def test_agrees_with_ghia(self):
        report = compare_with_ghia(self.result.state, self.grid, self.walls, 100)
        self.assertLess(report["u"]["max"], 0.01)
        self.assertLess(report["v"]["max"], 0.01)

    def test_clockwise_vortex_in_upper_half(self):
        x, y, psi = primary_vortex(self.result.state.u, self.grid)
        self.assertLess(psi, 0)
        self.assertTrue(0.5 < x < 0.7 and 0.65 < y < 0.8)

    def test_reversed_lid_gives_mirror_image(self):
        settings = SolverSettings(reynolds=100, max_steps=300)
        right = ProjectionSolver(self.grid, CavityWalls(top=1), settings).run().state
        left = ProjectionSolver(self.grid, CavityWalls(top=-1), settings).run().state
        np.testing.assert_allclose(left.u, -right.u[:, ::-1], atol=1e-11)
        np.testing.assert_allclose(left.v, right.v[:, ::-1], atol=1e-11)

    def test_step_limit_is_reported(self):
        settings = SolverSettings(reynolds=100, max_steps=100)
        result = ProjectionSolver(self.grid, self.walls, settings).run()
        self.assertEqual(result.status, "not converged")

    def test_run_can_be_watched_and_stopped(self):
        seen = []

        def watch(state, row):
            seen.append((state.step, row[0]))
            return len(seen) == 2

        result = ProjectionSolver(self.grid, self.walls, self.settings).run(on_check=watch)
        self.assertEqual(result.status, "stopped")
        self.assertEqual(seen, [(50, 50), (100, 100)])

    def test_blow_up_is_reported(self):
        settings = SolverSettings(reynolds=100, time_step=0.2, max_steps=2000)
        with np.errstate(all="ignore"):
            result = ProjectionSolver(self.grid, self.walls, settings).run()
        self.assertEqual(result.status, "unstable")

    def test_saved_run_loads_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run_dt0.5"
            save_run(path, self.result, self.grid, self.settings, 1.0)
            self.assertTrue((Path(folder) / "run_dt0.5.npz").exists())
            loaded, grid, summary = load_run(path)
        np.testing.assert_array_equal(loaded.state.u, self.result.state.u)
        self.assertEqual(grid, self.grid)
        self.assertEqual(summary["status"], "converged")


if __name__ == "__main__":
    unittest.main()
