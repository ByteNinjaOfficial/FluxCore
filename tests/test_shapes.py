import unittest

import numpy as np

from fluxcore import shapes


class TestShapes(unittest.TestCase):
    def test_known_areas(self):
        self.assertAlmostEqual(shapes.area(shapes.circle()), np.pi / 4, places=3)
        self.assertAlmostEqual(shapes.area(shapes.square()), 1.0)
        self.assertAlmostEqual(shapes.area(shapes.ellipse(0.25)), np.pi / 16, places=3)
        # Integral of the NACA thickness formula, 0.6851 t for a closed trailing edge.
        self.assertAlmostEqual(shapes.area(shapes.naca4("0012")), 0.0815, places=3)

    def test_naca_thickness_and_camber(self):
        symmetric = shapes.naca4("0012")
        self.assertAlmostEqual(np.ptp(symmetric[:, 1]), 0.12, places=3)
        self.assertAlmostEqual(np.ptp(symmetric[:, 0]), 1.0, places=6)
        cambered = shapes.naca4("4412")
        self.assertGreater(cambered[:, 1].max(), -2 * cambered[:, 1].min())

    def test_bad_naca_codes(self):
        for code in ("12", "0000", "abcd", "4012", "0412", "٠٠١٢"):
            with self.assertRaises(ValueError):
                shapes.naca4(code)

    def test_positive_angle_lifts_the_nose(self):
        turned = shapes.rotate(shapes.naca4(), 10)
        self.assertGreater(turned[turned[:, 0].argmin(), 1], 0.05)
        self.assertAlmostEqual(shapes.area(turned), shapes.area(shapes.naca4()))

    def test_custom_outline_is_centred_and_scaled(self):
        outline = shapes.custom([(10, 5), (14, 5), (14, 7), (10, 7), (10, 5)])
        self.assertEqual(len(outline), 4)
        np.testing.assert_allclose(outline.max(axis=0), (0.5, 0.25))
        np.testing.assert_allclose(outline.min(axis=0), (-0.5, -0.25))

    def test_bad_custom_outlines(self):
        bow_tie = [(0, 0), (1, 1), (1, 0), (0, 1)]
        for bad in ([(0, 0), (1, 1)], [(0, 0), (1, 0), (2, 0)], bow_tie,
                    [(0, 0), (1, np.nan), (1, 1)], [1, 2, 3]):
            with self.assertRaises(ValueError):
                shapes.custom(bad)


if __name__ == "__main__":
    unittest.main()
