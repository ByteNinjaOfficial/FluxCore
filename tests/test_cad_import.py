import unittest
from pathlib import Path

import numpy as np

from fluxcore import shapes
from fluxcore.cad_import import load_shape, section

DATA = Path(__file__).parent / "data"
# The files hold a NACA 2412 aerofoil with a 200 mm chord. See tests/data/README.md.
CHORD = 200.0
AREA = shapes.area(shapes.naca4("2412")) * CHORD**2


class TestCadImport(unittest.TestCase):
    def read(self, name, **options):
        return section(load_shape(DATA / name), **options)

    def test_flat_drawings(self):
        for name in ("aerofoil.step", "aerofoil_inches.stp", "aerofoil.igs"):
            found = self.read(name)
            self.assertTrue(found.flat, name)
            self.assertAlmostEqual(np.ptp(found.points, axis=0)[0], CHORD, delta=0.1)
            self.assertAlmostEqual(shapes.area(found.points), AREA, delta=0.005 * AREA)
            shapes.custom(found.points)

    def test_open_drawing_is_closed_and_reported(self):
        found = self.read("open_aerofoil.iges")
        self.assertIn("gap", found.notes[0])
        self.assertAlmostEqual(shapes.area(found.points), AREA, delta=0.005 * AREA)

    def test_tapered_wing_is_cut_across_its_span(self):
        """The chord falls evenly from 200 mm at the root to 100 mm at the tip."""
        for position in (0.25, 0.5, 0.75):
            found = self.read("tapered_wing.step", position=position)
            self.assertEqual(found.axis, "z")
            self.assertAlmostEqual(np.ptp(found.points, axis=0)[0], 200 - 100 * position, delta=0.5)

    def test_hole_and_second_body_are_reported(self):
        found = self.read("tube_and_block.step", axis="z")
        self.assertAlmostEqual(shapes.area(found.points), 600, places=3)
        self.assertEqual(len(found.notes), 2)

    def test_bad_requests(self):
        shape = load_shape(DATA / "tube_and_block.step")
        for options in ({"axis": "w"}, {"position": 2}):
            with self.assertRaises(ValueError):
                section(shape, **options)
        with self.assertRaises(ValueError):
            load_shape(DATA / "README.md")


if __name__ == "__main__":
    unittest.main()
