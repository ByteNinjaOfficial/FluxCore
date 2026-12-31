import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fluxcore import CavityWalls, Grid2D, ProjectionSolver, SolverSettings
from fluxcore.postprocessing import (plot_history, plot_pressure, plot_speed,
                                     plot_streamlines)


class TestPostprocessing(unittest.TestCase):
    def test_plots_draw_without_changing_the_flow(self):
        grid = Grid2D(nx=16, ny=12, lx=1.5)
        settings = SolverSettings(reynolds=50, max_steps=100)
        result = ProjectionSolver(grid, CavityWalls(), settings).run()
        before = [result.state.p.copy(), result.state.u.copy(), result.state.v.copy()]
        fig, axes = plt.subplots(1, 4)
        for draw, ax in zip((plot_speed, plot_pressure, plot_streamlines), axes):
            draw(ax, result.state, grid)
            self.assertEqual(ax.get_xlim(), (0, 1.5))
        plot_history(axes[3], result)
        fig.canvas.draw()
        plt.close(fig)
        for old, new in zip(before, (result.state.p, result.state.u, result.state.v)):
            np.testing.assert_array_equal(old, new)


if __name__ == "__main__":
    unittest.main()
