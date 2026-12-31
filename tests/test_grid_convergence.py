import unittest

from benchmarks.grid_convergence import grid_convergence


class TestGridConvergence(unittest.TestCase):
    def test_second_order_sequence(self):
        order, gci = grid_convergence(*(2.0 + 3.0 * h**2 for h in (0.4, 0.2, 0.1)))
        self.assertAlmostEqual(order, 2.0)
        self.assertAlmostEqual(gci, 125 * 0.03 / 2.03)

    def test_non_monotonic_sequence_is_not_judged(self):
        self.assertEqual(grid_convergence(1.0, 1.2, 1.1), (None, None))


if __name__ == "__main__":
    unittest.main()
