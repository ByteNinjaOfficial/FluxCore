"""Read-only measurements of a wind-tunnel flow."""
import numpy as np

from .tunnel_grid import TunnelGrid

SHEDDING_AMPLITUDE = 0.01  # smallest swing in the lift coefficient called shedding


def coefficients(force):
    """Return the drag and lift coefficients: force / (half rho U^2 L)."""
    return 2 * force[0], 2 * force[1]


def vorticity(u, v, grid: TunnelGrid):
    """Return dv/dx - du/dy at the inner cell corners, (ny-1, nx-1)."""
    return (np.diff(v[1:-1], axis=1) / grid.centre_gap_x[1:-1]
            - np.diff(u[:, 1:-1], axis=0) / grid.centre_gap_y[1:-1])


def stream_function(u, grid: TunnelGrid):
    """Return the stream function at the cell corners, zero midway up the tunnel."""
    psi = np.vstack((np.zeros(grid.nx + 1), np.cumsum(u * grid.cell_height, axis=0)))
    middle = np.searchsorted(grid.y_faces, 0.0)
    return psi - psi[middle, 0]


def force_summary(times, drag, lift):
    """Return mean drag and lift, the lift swing and the shedding frequency.

    The last 40% of the run is used, cut to whole shedding cycles when there are
    at least three. The frequency is the Strouhal number fL/U, or None.
    """
    times, drag, lift = map(np.asarray, (times, drag, lift))
    late = times >= 0.6 * times[-1]
    times, drag, lift = times[late], drag[late], lift[late]
    swing = float(np.ptp(lift)) / 2
    strouhal = None
    if swing > SHEDDING_AMPLITUDE:
        side = lift - (lift.max() + lift.min()) / 2
        rising = np.flatnonzero((side[:-1] <= 0) & (side[1:] > 0))
        if len(rising) >= 4:
            first, last = rising[0], rising[-1]
            strouhal = float((len(rising) - 1) / (times[last] - times[first]))
            drag, lift = drag[first:last], lift[first:last]
    return {"drag": float(drag.mean()), "lift": float(lift.mean()),
            "swing": swing, "strouhal": strouhal}
