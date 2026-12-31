"""Reads a field at other positions, for pictures of a different size."""
import numpy as np


def _weights(known, wanted):
    i = np.clip(np.searchsorted(known, wanted) - 1, 0, len(known) - 2)
    return i, (wanted - known[i]) / (known[i + 1] - known[i])


def read_at(field, x_known, y_known, x, y):
    """Interpolate field[y, x] linearly to every pair of the new positions."""
    i, a = _weights(x_known, x)
    j, b = _weights(y_known, y)
    rows = field[j] * (1 - b)[:, None] + field[j + 1] * b[:, None]
    return rows[:, i] * (1 - a) + rows[:, i + 1] * a


def even_grid(low, high, count):
    """Return the edges and centres of `count` equal cells."""
    edges = np.linspace(low, high, count + 1)
    return edges, (edges[:-1] + edges[1:]) / 2
