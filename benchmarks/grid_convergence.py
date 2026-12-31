"""Observed order of accuracy and Grid Convergence Index (GCI)."""
import math

SAFETY_FACTOR = 1.25


def grid_convergence(coarse, medium, fine, ratio=2.0):
    """Return (order, gci_percent), or (None, None) if not monotonic.

    The three values are one quantity on grids refined by `ratio` each time.
    """
    first, second = medium - coarse, fine - medium
    if second == 0 or first / second <= 1:
        return None, None
    order = math.log(first / second) / math.log(ratio)
    gci = SAFETY_FACTOR / (ratio**order - 1) * abs(second / fine) * 100
    return order, gci
