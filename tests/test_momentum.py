import unittest

import numpy as np

from fluxcore import Grid2D
from fluxcore.momentum import convection, laplacian

PI = np.pi


def padded_coordinates(g):
    """Positions of the padded u and v arrays, including ghost points."""
    x_faces = (np.arange(g.nx + 3) - 1) * g.dx
    y_faces = (np.arange(g.ny + 3) - 1) * g.dy
    x_centres = (np.arange(g.nx + 2) - 0.5) * g.dx
    y_centres = (np.arange(g.ny + 2) - 0.5) * g.dy
    return np.meshgrid(x_faces, y_centres), np.meshgrid(x_centres, y_faces)


class TestMomentum(unittest.TestCase):
    def test_laplacian_of_y_squared(self):
        g = Grid2D(nx=9, ny=6, lx=2.0, ly=1.0)
        for _, y in padded_coordinates(g):
            np.testing.assert_allclose(laplacian(y**2, g), 2.0, atol=1e-11)

    def test_uniform_flow_has_no_convection(self):
        g = Grid2D(nx=5, ny=4)
        for part in convection(np.full((6, 8), 2.0), np.full((7, 7), 3.0), g):
            np.testing.assert_allclose(part, 0.0, atol=1e-12)

    def test_convection_and_diffusion_are_second_order(self):
        # Divergence-free field: u = sin(pi x) cos(pi y), v = -cos(pi x) sin(pi y).
        # Exact convection: pi/2 sin(2 pi x) and pi/2 sin(2 pi y).
        errors = []
        for n in (16, 32, 64):
            g = Grid2D(nx=n, ny=2 * n, lx=1.0, ly=1.0)
            (xu, yu), (xv, yv) = padded_coordinates(g)
            u = np.sin(PI * xu) * np.cos(PI * yu)
            v = -np.cos(PI * xv) * np.sin(PI * yv)
            on_u, on_v = convection(u, v, g)
            inside = np.s_[1:-1, 1:-1]
            errors.append([
                np.abs(on_u - PI / 2 * np.sin(2 * PI * xu[inside])).max(),
                np.abs(on_v - PI / 2 * np.sin(2 * PI * yv[inside])).max(),
                np.abs(laplacian(u, g) + 2 * PI**2 * u[inside]).max(),
                np.abs(laplacian(v, g) + 2 * PI**2 * v[inside]).max()])
        errors = np.array(errors)
        self.assertTrue((np.log2(errors[:-1] / errors[1:]) > 1.9).all())


if __name__ == "__main__":
    unittest.main()
