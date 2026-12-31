"""Compare the saved Re = 3200 and 5000 cavity runs with Ghia et al. (1982).

First run each case, for example:
    python -m cases.lid_driven_cavity --re 5000 --cells 128 --scheme adams-bashforth
Then: python -m benchmarks.high_reynolds
"""
from pathlib import Path

from benchmarks.ghia import compare_with_ghia
from cases.lid_driven_cavity import RESULTS, WALLS, run_name
from fluxcore.diagnostics import primary_vortex
from fluxcore.storage import load_run

REPORT = Path(__file__).resolve().parents[1] / "docs" / "high_reynolds_results.md"
CASES = [(3200, 64), (3200, 128), (5000, 64), (5000, 128)]


def main():
    lines = ["# Cavity results at Re = 3200 and 5000", "",
             "Written by `python -m benchmarks.high_reynolds`. Differences from Ghia, Ghia and",
             "Shin (1982) are fractions of the lid speed. The u value at y = 0.4531 for Re = 3200",
             "is a suspected misprint: the first number leaves it out, the number in brackets",
             "keeps it. Runs stop when the velocity changes by less than 1e-6 per unit time.", "",
             "| Re | Grid | Status | Flow time | Component | RMS difference | Largest difference | Vortex centre |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for reynolds, cells in CASES:
        result, grid, _ = load_run(RESULTS / run_name(reynolds, cells))
        errors = compare_with_ghia(result.state, grid, WALLS, reynolds)
        x, y, _ = primary_vortex(result.state.u, grid)
        for component, found in errors.items():
            largest, full = found["max"], found["all_points"]["max"]
            shown = f"{largest:.4f}" + (f" ({full:.4f})" if full != largest else "")
            lines.append(f"| {reynolds} | {cells} × {cells} | {result.status} | {result.state.time:.0f} "
                         f"| {component} | {found['rms']:.4f} | {shown} | {x:.4f}, {y:.4f} |")
    REPORT.write_text("\n".join([*lines, ""]), encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
