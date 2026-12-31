"""Fast exact solution of the wind tunnel's pressure equation.

The equation adds a part that only links cells along y to a part that only links
cells along x. Written in the natural patterns (eigenvectors) of the y part, each
pattern separates from the others, and leaves a simple chain of equations along x.
So one solve is: split into patterns, solve the chains, add the patterns up.
"""
import numpy as np
from scipy.linalg import eigh
from scipy.linalg.lapack import dpttrf, dpttrs

from .tunnel_grid import TunnelGrid


def _links(gap, open_end):
    """Return how strongly pressure links the cells on either side of each face."""
    link = 1 / np.ravel(gap)
    link[0] = 0.0
    link[-1] = 2 * link[-1] if open_end else 0.0
    return link


class TunnelPressure:
    """Solves minus (divergence of gradient) times cell area = source.

    The gradient is zero at the inlet and side walls; pressure is zero at the outlet.
    """

    def __init__(self, grid: TunnelGrid):
        width, height = grid.cell_width.ravel(), grid.cell_height.ravel()
        in_x, in_y = _links(grid.centre_gap_x, True), _links(grid.centre_gap_y, False)
        along_y = (np.diag(in_y[:-1] + in_y[1:]) - np.diag(in_y[1:-1], 1)
                   - np.diag(in_y[1:-1], -1))
        strength, self._patterns = eigh(along_y, np.diag(height))
        self._split = np.ascontiguousarray(self._patterns.T)
        # The chains of all patterns, laid end to end with no link between them.
        middle = in_x[:-1] + in_x[1:] + strength[:, None] * width
        beside = np.tile(np.append(-in_x[1:-1], 0.0), (grid.ny, 1))
        self._middle, self._beside, problem = dpttrf(middle.ravel(), beside.ravel()[:-1])
        if problem:
            raise ValueError("the pressure equation could not be prepared for this grid")

        self._work, self._pressure = np.empty((grid.ny, grid.nx)), np.empty((grid.ny, grid.nx))

    def solve(self, source):
        """Return the pressure, shape (ny, nx), for a source of the same shape.

        The returned array is written over by the next call.
        """
        np.matmul(self._split, source, out=self._work)
        chains, _ = dpttrs(self._middle, self._beside, self._work.ravel(), overwrite_b=True)
        return np.matmul(self._patterns, chains.reshape(source.shape), out=self._pressure)
