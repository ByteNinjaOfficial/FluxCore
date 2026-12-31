import unittest
import numpy as np
from fluxcore import Grid2D, divergence, pressure_gradient, laplacian_interior


class TestGrid(unittest.TestCase):
    def setUp(self):
        self.g = Grid2D(nx=9, ny=6, lx=2.0, ly=1.0)

    def test_shapes_and_spacing(self):
        g = self.g
        self.assertAlmostEqual(g.dx, 2/9)
        self.assertAlmostEqual(g.dy, 1/6)
        p, u, v = g.zero_fields()
        self.assertEqual(p.shape, (6, 9))
        self.assertEqual(u.shape, (6, 10))
        self.assertEqual(v.shape, (7, 9))
        self.assertAlmostEqual(g.x_centers[0], g.dx/2)
        self.assertAlmostEqual(g.y_centers[-1], g.ly-g.dy/2)

    def test_invalid_grid(self):
        for args in ({"nx": 0}, {"ny": 3.5}, {"lx": -1}, {"ly": float("nan")}):
            with self.assertRaises(ValueError):
                Grid2D(**args)

    def test_divergence_linear(self):
        g = self.g
        Xu, Yu = g.u_coordinates()
        Xv, Yv = g.v_coordinates()
        u = 2*Xu + 3*Yu
        v = 4*Xv - Yv
        np.testing.assert_allclose(divergence(u, v, g), 1.0, atol=1e-13)

    def test_divergence_convergence(self):
        errors = []
        for n in (20, 40, 80):
            g = Grid2D(nx=n, ny=n)
            Xu, _ = g.u_coordinates()
            _, Yv = g.v_coordinates()
            X, Y = g.pressure_coordinates()
            d = divergence(np.sin(np.pi*Xu), np.sin(np.pi*Yv), g)
            errors.append(np.sqrt(np.mean((d-np.pi*(np.cos(np.pi*X)+np.cos(np.pi*Y)))**2)))
        for a, b in zip(errors[:-1], errors[1:]):
            self.assertGreater(np.log2(a/b), 1.95)

    def test_quadratic_pressure_gradient(self):
        g = self.g
        X, Y = g.pressure_coordinates()
        Xu, _ = g.u_coordinates()
        _, Yv = g.v_coordinates()
        gx, gy = pressure_gradient(X**2 + 3*Y**2, g)
        np.testing.assert_allclose(gx, 2*Xu[:, 1:-1], atol=1e-13)
        np.testing.assert_allclose(gy, 6*Yv[1:-1, :], atol=1e-13)

    def test_quadratic_laplacian(self):
        g = self.g
        X, Y = g.pressure_coordinates()
        np.testing.assert_allclose(laplacian_interior(X**2+3*Y**2, g), 8, atol=1e-12)

    def test_bad_field_shape(self):
        with self.assertRaises(ValueError):
            divergence(np.zeros((6, 9)), np.zeros((7, 9)), self.g)


if __name__ == "__main__":
    unittest.main()
