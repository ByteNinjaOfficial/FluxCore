"""Lid-driven cavity: run one case and save it in results/.

Example, from the project folder:
    python -m cases.lid_driven_cavity --re 100 --cells 64
"""
import argparse
import time
from pathlib import Path

from fluxcore import CavityWalls, Grid2D, ProjectionSolver, SolverSettings
from fluxcore.settings import choose_time_step
from fluxcore.storage import save_run

RESULTS = Path(__file__).resolve().parents[1] / "results" / "cavity"
WALLS = CavityWalls(top=1.0)
TOLERANCE = 1e-6
MAX_STEPS = 500_000


def run_name(reynolds, cells, step_factor=1.0, tolerance=TOLERANCE):
    """Return the file name used for a run."""
    suffix = "" if step_factor == 1 else f"_dt{step_factor:g}"
    suffix += "" if tolerance == TOLERANCE else f"_tol{tolerance:g}"
    return f"re{reynolds:g}_n{cells}{suffix}"


def run_case(reynolds, cells, step_factor=1.0, tolerance=TOLERANCE, scheme="euler"):
    """Solve one cavity case, save it, and return (result, grid)."""
    grid = Grid2D(nx=cells, ny=cells)
    automatic = choose_time_step(grid, SolverSettings(reynolds, scheme=scheme))
    settings = SolverSettings(reynolds, time_step=automatic * step_factor,
                              tolerance=tolerance, scheme=scheme, max_steps=MAX_STEPS)
    start = time.perf_counter()
    result = ProjectionSolver(grid, WALLS, settings).run()
    seconds = time.perf_counter() - start
    name = run_name(reynolds, cells, step_factor, tolerance)
    save_run(RESULTS / name, result, grid, settings, seconds)
    print(f"{name}: {result.status} after {result.state.step} steps, "
          f"t = {result.state.time:.1f}, {seconds:.0f} s", flush=True)
    return result, grid


def main():
    parser = argparse.ArgumentParser(description="Lid-driven cavity flow")
    parser.add_argument("--re", type=float, default=100, help="Reynolds number")
    parser.add_argument("--cells", type=int, default=64, help="cells per side")
    parser.add_argument("--step-factor", type=float, default=1.0,
                        help="multiply the automatic time step by this")
    parser.add_argument("--tolerance", type=float, default=TOLERANCE,
                        help="velocity change per unit time counted as steady")
    parser.add_argument("--scheme", choices=("euler", "adams-bashforth"), default="euler",
                        help="time stepping; adams-bashforth is faster above Re = 400")
    options = parser.parse_args()
    run_case(options.re, options.cells, options.step_factor, options.tolerance, options.scheme)


if __name__ == "__main__":
    main()
