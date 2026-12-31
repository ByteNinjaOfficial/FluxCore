import unittest

import numpy as np

from fluxcore import CavityWalls, Grid2D, PeriodicChannel, divergence
from fluxcore.pressure import PressureSolver, face_gradient


class TestPressure(unittest.TestCase):
    def test_matrix_matches_divergence_of_gradient(self):
        g = Grid2D(nx=7, ny=5, lx=2.0, ly=1.0)
        p = np.random.default_rng(2).normal(size=(5, 7))
        for periodic in (False, True):
            direct = divergence(*face_gradient(p, g, periodic), g)
            matrix = PressureSolver(g, periodic).matrix
            np.testing.assert_allclose((matrix @ p.ravel()).reshape(5, 7), direct,
                                       atol=1e-10)

    def test_recovers_a_discrete_solution(self):
        g = Grid2D(nx=12, ny=9, lx=1.5, ly=1.0)
        p = np.random.default_rng(3).normal(size=(9, 12))
        p -= p.mean()
        for periodic in (False, True):
            solver = PressureSolver(g, periodic)
            source = divergence(*face_gradient(p, g, periodic), g)
            found = solver.solve(source)
            np.testing.assert_allclose(found, p, atol=1e-10)
            self.assertLess(solver.residual(found, source), 1e-9)

    def test_cosine_solution_is_second_order(self):
        errors = []
        for n in (16, 32, 64):
            g = Grid2D(nx=n, ny=n)
            x, y = g.pressure_coordinates()
            exact = np.cos(np.pi * x) * np.cos(np.pi * y)
            errors.append(np.abs(PressureSolver(g).solve(-2 * np.pi**2 * exact)
                                 - exact).max())
        for coarse, fine in zip(errors[:-1], errors[1:]):
            self.assertAlmostEqual(np.log2(coarse / fine), 2.0, delta=0.05)

    def test_unbalanced_source_is_rejected(self):
        with self.assertRaises(ValueError):
            PressureSolver(Grid2D(nx=4, ny=4)).solve(np.ones((4, 4)))

    def test_projection_removes_divergence_and_keeps_walls(self):
        g = Grid2D(nx=24, ny=16, lx=2.0, ly=1.0)
        rng = np.random.default_rng(4)
        for boundary in (CavityWalls(), PeriodicChannel()):
            u, v = rng.normal(size=(16, 25)), rng.normal(size=(17, 24))
            boundary.apply_normal(u, v)
            wall = u[:, 0].copy()
            p = PressureSolver(g, boundary.periodic_x).solve(divergence(u, v, g))
            dpdx, dpdy = face_gradient(p, g, boundary.periodic_x)
            u, v = u - dpdx, v - dpdy
            self.assertLess(np.abs(divergence(u, v, g)).max(), 1e-10)
            np.testing.assert_array_equal(v[0], 0.0)
            np.testing.assert_array_equal(v[-1], 0.0)
            if not boundary.periodic_x:
                np.testing.assert_array_equal(u[:, 0], wall)


if __name__ == "__main__":
    unittest.main()
