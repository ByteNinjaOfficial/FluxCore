import unittest

import numpy as np

from fluxcore import shapes
from fluxcore.immersed_body import ImmersedBody, smooth_weight
from fluxcore.tunnel import TunnelSettings, TunnelSolver
from fluxcore.tunnel_diagnostics import force_summary, stream_function, vorticity
from fluxcore.tunnel_grid import TunnelGrid

UNIT_BOX = (-0.5, 0.5, -0.5, 0.5)


def cylinder(reynolds, cells, **domain):
    grid = TunnelGrid.around(UNIT_BOX, cells, **domain)
    return TunnelSolver(grid, TunnelSettings(reynolds), ImmersedBody(shapes.circle(), grid))


class TestTunnelGrid(unittest.TestCase):
    def test_uniform_near_the_body_and_gentle_outside(self):
        grid = TunnelGrid.around(UNIT_BOX, 20)
        for size, centres in ((grid.cell_width, grid.x_centers),
                              (grid.cell_height.ravel(), grid.y_centers)):
            np.testing.assert_allclose(size[np.abs(centres) < 0.7], 1 / 20)
            self.assertAlmostEqual(size.min(), 1 / 20)
            ratio = size[1:] / size[:-1]
            self.assertLess(np.maximum(ratio, 1 / ratio).max(), 1.25)

    def test_domain_reaches_the_requested_distance(self):
        grid = TunnelGrid.around(UNIT_BOX, 20, upstream=7, downstream=9, side=5)
        self.assertAlmostEqual(grid.x_faces[0], -0.75 - 7)
        self.assertAlmostEqual(grid.x_faces[-1], 1.5 + 9)
        self.assertAlmostEqual(grid.y_faces[-1], 0.75 + 5)


class TestEmptyTunnel(unittest.TestCase):
    def test_uniform_flow_stays_uniform(self):
        solver = TunnelSolver(TunnelGrid.around(UNIT_BOX, 10), TunnelSettings(100))
        state = solver.initial_state()
        for _ in range(50):
            solver.advance(state)
        np.testing.assert_allclose(state.u, 1.0, atol=1e-12)
        np.testing.assert_allclose(state.v, 0.0, atol=1e-12)

    def test_channel_flow_is_second_order(self):
        """Poiseuille flow between solid walls, starting from a uniform stream."""
        errors = []
        for cells in (8, 16):
            grid = TunnelGrid(np.linspace(0, 3, 3 * cells // 2 + 1), np.linspace(0, 1, cells + 1))
            y = grid.y_centers
            exact = 6 * y * (1 - y)
            solver = TunnelSolver(grid, TunnelSettings(10, "no-slip", exact))
            state = solver.initial_state()
            state.u[:] = 1.0
            while state.time < 6:
                solver.advance(state)
            middle = state.u[:, grid.nx // 2]
            errors.append(np.abs(middle - exact).max())
            # The exact pressure gradient is -12 / Re.
            slope = np.polyfit(grid.x_centers, state.p[cells // 2], 1)[0]
            self.assertAlmostEqual(slope, -1.2, delta=0.08)
        self.assertLess(errors[1], 0.01)
        self.assertGreater(errors[0] / errors[1], 3.0)


class TestPressure(unittest.TestCase):
    def test_solution_satisfies_the_equation(self):
        """Subtracting the gradient must remove any mass error, on a stretched grid."""
        solver = TunnelSolver(TunnelGrid.around(UNIT_BOX, 12), TunnelSettings(100))
        grid = solver.grid
        rng = np.random.default_rng(1)
        u, v = rng.normal(size=(grid.ny, grid.nx + 1)), rng.normal(size=(grid.ny + 1, grid.nx))
        v[0] = v[-1] = 0
        area = grid.cell_height * grid.cell_width
        pressure = solver.pressure.solve(-solver.divergence(u, v) * area).copy()
        solver._subtract_gradient(u, v, pressure, 1.0)
        u[:, -1] += pressure[:, -1] / (grid.cell_width[-1] / 2)
        self.assertLess(np.abs(solver.divergence(u, v)).max(), 1e-9)


class TestBody(unittest.TestCase):
    def test_weights_add_to_one(self):
        for shift in np.linspace(0, 1, 11):
            self.assertAlmostEqual(smooth_weight(np.arange(-3, 4) - shift).sum(), 1.0)

    def test_hold_stops_the_fluid_on_the_surface(self):
        grid = TunnelGrid.around(UNIT_BOX, 20)
        body = ImmersedBody(shapes.circle(), grid)
        u, v = np.ones((grid.ny, grid.nx + 1)), np.zeros((grid.ny + 1, grid.nx))
        for _ in range(20):
            body.hold(u, v, 0.01)
        self.assertLess(np.abs(body.surface_velocity(u, v)).max(), 1e-3)

    def test_body_outside_the_uniform_part_is_refused(self):
        grid = TunnelGrid.around(UNIT_BOX, 20)
        with self.assertRaises(ValueError):
            ImmersedBody(shapes.circle() + (0, 3), grid)


class TestSteadyCylinder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solver = cylinder(40, 12)
        cls.state = cls.solver.initial_state()
        while cls.state.time < 20:
            cls.solver.advance(cls.state)

    def test_mass_is_conserved_and_the_surface_is_still(self):
        self.assertLess(np.abs(self.solver.divergence(self.state.u, self.state.v)).max(), 1e-11)
        slip = self.solver.body.surface_velocity(self.state.u, self.state.v)
        self.assertLess(np.abs(slip).max(), 1e-3)

    def test_drag_is_near_published_values(self):
        """Published 1.52 to 1.66; this coarse grid is allowed a little more."""
        self.assertAlmostEqual(2 * self.state.force[0], 1.59, delta=0.12)
        self.assertAlmostEqual(self.state.force[1], 0.0, delta=1e-6)

    def test_flow_is_symmetric_with_opposite_spin(self):
        np.testing.assert_allclose(self.state.u, self.state.u[::-1], atol=1e-8)
        spin = vorticity(self.state.u, self.state.v, self.solver.grid)
        np.testing.assert_allclose(spin, -spin[::-1], atol=1e-6)
        psi = stream_function(self.state.u, self.solver.grid)
        np.testing.assert_allclose(np.diff(psi, axis=0),
                                   self.state.u * self.solver.grid.cell_height, atol=1e-12)


class TestFastFlow(unittest.TestCase):
    def test_time_step_shrinks_so_that_a_sharp_block_stays_stable(self):
        """On a 32-cell grid, a fixed step made this flow blow up before time 1."""
        grid = TunnelGrid.around(UNIT_BOX, 16, upstream=8, downstream=8, side=8)
        solver = TunnelSolver(grid, TunnelSettings(5000), ImmersedBody(shapes.square(), grid))
        state, steps = solver.initial_state(0.5), []
        while state.time < 4:
            solver.advance(state)
            steps.append(state.last_time_step)
        self.assertLess(min(steps), 0.9 * solver.time_step)
        self.assertLess(np.abs(state.u).max(), 5)
        self.assertLess(np.abs(solver.divergence(state.u, state.v)).max(), 1e-10)


class TestForceSummary(unittest.TestCase):
    def test_known_signal(self):
        times = np.linspace(0, 100, 5001)
        lift = 0.1 + 0.3 * np.sin(2 * np.pi * 0.2 * times)
        found = force_summary(times, np.full_like(times, 1.4), lift)
        self.assertAlmostEqual(found["strouhal"], 0.2, places=3)
        self.assertAlmostEqual(found["swing"], 0.3, places=3)
        self.assertAlmostEqual(found["lift"], 0.1, places=3)
        self.assertAlmostEqual(found["drag"], 1.4)

    def test_steady_flow_has_no_frequency(self):
        times = np.linspace(0, 10, 101)
        self.assertIsNone(force_summary(times, times * 0 + 1, times * 0)["strouhal"])


if __name__ == "__main__":
    unittest.main()
