"""Compare cavity results with Ghia, Ghia and Shin (1982)."""
from pathlib import Path

import numpy as np

from fluxcore.diagnostics import horizontal_centreline_v, vertical_centreline_u

DATA = Path(__file__).resolve().parent / "data"
COLUMNS = {100: 1, 400: 2, 1000: 3, 3200: 4, 5000: 5}
# (component, Reynolds number): position of a value believed to be a misprint.
SUSPECT = {("v", 400): 0.9063, ("u", 3200): 0.4531}


def load_ghia(component, reynolds):
    """Return positions and velocities for component "u" or "v"."""
    table = np.loadtxt(DATA / f"ghia_1982_{component}.csv", delimiter=",", skiprows=1)
    return table[:, 0], table[:, COLUMNS[int(reynolds)]]


def suspect_mask(component, reynolds, positions):
    """Return True where the reference value is believed to be a misprint."""
    suspect = SUSPECT.get((component, int(reynolds)))
    if suspect is None:
        return np.zeros(len(positions), dtype=bool)
    return np.isclose(positions, suspect)


def _errors(difference):
    return {"rms": float(np.sqrt(np.mean(difference**2))),
            "max": float(np.abs(difference).max()), "points": len(difference)}


def compare_with_ghia(state, grid, boundary, reynolds):
    """Return errors for u and v as fractions of the lid speed.

    Each entry has rms, max and points without suspect values, and the same
    numbers under "all_points" with nothing left out.
    """
    profiles = {"u": vertical_centreline_u(state.u, grid, boundary),
                "v": horizontal_centreline_v(state.v, grid, boundary)}
    report = {}
    for component, (positions, values) in profiles.items():
        reference_positions, reference = load_ghia(component, reynolds)
        difference = np.interp(reference_positions, positions, values) - reference
        keep = ~suspect_mask(component, reynolds, reference_positions)
        report[component] = {**_errors(difference[keep]),
                             "all_points": _errors(difference)}
    return report
