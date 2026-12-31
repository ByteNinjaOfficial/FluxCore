"""Staggered grid that is fine around a body and stretches away from it."""
from dataclasses import dataclass

import numpy as np

GROWTH_SIDE = 1.08  # each cell is at most this much larger than its inner neighbour
GROWTH_WAKE = 1.04  # gentler behind the body, where the wake must be followed


def stretched_spacing(first, length, growth):
    """Return growing cell sizes that fill `length`, none smaller than `first`."""
    # Rounding down the count means the sizes are scaled up to fit, never down.
    count = max(1, int(np.floor(np.log1p(length * (growth - 1) / first) / np.log(growth))))
    sizes = first * growth ** np.arange(1, count + 1)
    return sizes * length / sizes.sum()


@dataclass(frozen=True)
class TunnelGrid:
    """Cell faces along x and y. Arrays are ordered [y, x], as in Grid2D."""

    x_faces: np.ndarray
    y_faces: np.ndarray

    def __post_init__(self):
        for faces in (self.x_faces, self.y_faces):
            if len(faces) < 4 or not np.all(np.diff(faces) > 0):
                raise ValueError("faces must increase and give at least three cells")

    @classmethod
    def around(cls, box, cells, upstream=20.0, downstream=30.0, side=30.0,
               margin=0.25, wake=0.75):
        """Return a grid with `cells` cells per unit length around `box`.

        box: (x_low, x_high, y_low, y_high) of the body. The uniform part covers
        the box plus `margin`, and plus `wake` behind it. The distances to the
        outer boundaries are measured from the uniform part.
        """
        h = 1 / cells
        x_low, x_high, y_low, y_high = box

        def uniform(low, high):
            first, last = np.floor(low / h), np.ceil(high / h)
            return h * np.arange(first, last + 1)

        def join(before, middle, after):
            return np.r_[middle[0] - np.cumsum(before)[::-1], middle,
                         middle[-1] + np.cumsum(after)]

        beside = stretched_spacing(h, side, GROWTH_SIDE)
        return cls(join(stretched_spacing(h, upstream, GROWTH_SIDE),
                        uniform(x_low - margin, x_high + margin + wake),
                        stretched_spacing(h, downstream, GROWTH_WAKE)),
                   join(beside, uniform(y_low - margin, y_high + margin), beside))

    @property
    def nx(self):
        return len(self.x_faces) - 1

    @property
    def ny(self):
        return len(self.y_faces) - 1

    @property
    def x_centers(self):
        return (self.x_faces[:-1] + self.x_faces[1:]) / 2

    @property
    def y_centers(self):
        return (self.y_faces[:-1] + self.y_faces[1:]) / 2

    @property
    def cell_width(self):
        """Width of each cell, shape (nx,)."""
        return np.diff(self.x_faces)

    @property
    def cell_height(self):
        """Height of each cell, shape (ny, 1)."""
        return np.diff(self.y_faces)[:, None]

    @property
    def centre_gap_x(self):
        """Distance between cell centres across each x face, shape (nx+1,).

        At the two ends it is the distance from the boundary to a mirrored cell.
        """
        size = np.diff(self.x_faces)
        return np.r_[size[0], (size[1:] + size[:-1]) / 2, size[-1]]

    @property
    def centre_gap_y(self):
        """Distance between cell centres across each y face, shape (ny+1, 1)."""
        size = np.diff(self.y_faces)
        return np.r_[size[0], (size[1:] + size[:-1]) / 2, size[-1]][:, None]
