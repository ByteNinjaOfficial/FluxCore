import unittest

import numpy as np

from fluxcore import CavityWalls, Grid2D, PeriodicChannel


class TestBoundaryConditions(unittest.TestCase):
    def setUp(self):
        self.g = Grid2D(nx=7, ny=5, lx=2.0, ly=1.0)
        rng = np.random.default_rng(1)
        self.u = rng.normal(size=(5, 8))
        self.v = rng.normal(size=(6, 7))

    def test_cavity_wall_averages(self):
        walls = CavityWalls(top=1.0, bottom=-0.5, left=0.25, right=2.0)
        walls.apply_normal(self.u, self.v)
        u_pad, v_pad = walls.pad(self.u, self.v)
        self.assertEqual(u_pad.shape, (7, 10))
        self.assertEqual(v_pad.shape, (8, 9))
        np.testing.assert_allclose((u_pad[-1, 1:-1] + u_pad[-2, 1:-1]) / 2, 1.0)
        np.testing.assert_allclose((u_pad[0, 1:-1] + u_pad[1, 1:-1]) / 2, -0.5)
        np.testing.assert_allclose((v_pad[1:-1, 0] + v_pad[1:-1, 1]) / 2, 0.25)
        np.testing.assert_allclose((v_pad[1:-1, -1] + v_pad[1:-1, -2]) / 2, 2.0)

    def test_no_flow_through_walls(self):
        CavityWalls().apply_normal(self.u, self.v)
        for wall in (self.u[:, 0], self.u[:, -1], self.v[0], self.v[-1]):
            np.testing.assert_array_equal(wall, 0.0)

    def test_periodic_edges_match(self):
        channel = PeriodicChannel(top=1.0)
        channel.apply_normal(self.u, self.v)
        u_pad, v_pad = channel.pad(self.u, self.v)
        np.testing.assert_array_equal(self.u[:, 0], self.u[:, -1])
        np.testing.assert_array_equal(u_pad[1:-1, 0], self.u[:, -2])
        np.testing.assert_array_equal(u_pad[1:-1, -1], self.u[:, 1])
        np.testing.assert_array_equal(v_pad[1:-1, 0], self.v[:, -1])

    def test_pad_does_not_change_the_flow(self):
        for boundary in (CavityWalls(), PeriodicChannel()):
            u, v = self.u.copy(), self.v.copy()
            boundary.pad(u, v)
            np.testing.assert_array_equal(u, self.u)
            np.testing.assert_array_equal(v, self.v)


if __name__ == "__main__":
    unittest.main()
