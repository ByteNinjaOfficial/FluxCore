"""Build the benchmark tables and figures from saved cavity runs.

Run from the project folder, after the cavity cases, with:
    python -m benchmarks.report
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from benchmarks.ghia import compare_with_ghia, load_ghia, suspect_mask
from benchmarks.grid_convergence import grid_convergence
from cases.lid_driven_cavity import RESULTS, WALLS, run_name
from fluxcore.diagnostics import (horizontal_centreline_v, max_divergence,
                                  primary_vortex, profile_minimum,
                                  vertical_centreline_u)
from fluxcore.postprocessing import (plot_history, plot_pressure, plot_speed,
                                     plot_streamlines)
from fluxcore.storage import load_run

DOCS = Path(__file__).resolve().parents[1] / "docs"
FIGURES = DOCS / "figures"
REYNOLDS = (100, 400, 1000)
CELLS = (32, 64, 128)
GRID_COLOURS = {32: "#b9c6d6", 64: "#6f9bc8", 128: "#1f5fa8"}


def load_converged(name):
    """Load a run, refusing any that did not reach steady state."""
    result, grid, summary = load_run(RESULTS / name)
    if not result.converged:
        raise RuntimeError(f"{name} is {result.status}; it cannot be reported")
    return result, grid, summary


def monitored(result, grid):
    """Return the quantities followed in the grid and time-step studies."""
    y, u = vertical_centreline_u(result.state.u, grid, WALLS)
    x, v = horizontal_centreline_v(result.state.v, grid, WALLS)
    return {"lowest u on the vertical centreline": profile_minimum(u),
            "u at the cavity centre": float(np.interp(0.5, y, u)),
            "lowest v on the horizontal centreline": profile_minimum(v),
            "stream function at the vortex centre": primary_vortex(result.state.u, grid)[2]}


def markdown_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(map(str, row)) + " |" for row in rows])


def field_figure(runs, draw, name, colour_label=None):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), layout="constrained")
    for ax, reynolds in zip(axes, REYNOLDS):
        result, grid, _ = runs[reynolds, CELLS[-1]]
        drawn = draw(ax, result.state, grid, f"Re = {reynolds}, {grid.nx} × {grid.ny}")
    if colour_label:
        fig.colorbar(drawn, ax=axes, label=colour_label, shrink=0.85)
    save(fig, name)


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", dpi=130)
    plt.close(fig)


def centreline_figure(runs):
    fig, axes = plt.subplots(2, 3, figsize=(13, 8.4), layout="constrained")
    for column, reynolds in enumerate(REYNOLDS):
        top, bottom = axes[:, column]
        for cells in CELLS:
            result, grid, _ = runs[reynolds, cells]
            style = {"color": GRID_COLOURS[cells], "label": f"FluxCore {cells} × {cells}"}
            y, u = vertical_centreline_u(result.state.u, grid, WALLS)
            x, v = horizontal_centreline_v(result.state.v, grid, WALLS)
            top.plot(u, y, **style)
            bottom.plot(x, v, **style)
        y, u = load_ghia("u", reynolds)
        x, v = load_ghia("v", reynolds)
        suspect = suspect_mask("v", reynolds, x)
        marker = {"ls": "", "marker": "o", "ms": 5, "mfc": "white", "mec": "black"}
        top.plot(u, y, label="Ghia et al. (1982)", **marker)
        bottom.plot(x[~suspect], v[~suspect], label="Ghia et al. (1982)", **marker)
        if suspect.any():
            bottom.plot(x[suspect], v[suspect], "x", color="#c4501b", ms=8,
                        label="suspected misprint")
        top.set(title=f"Re = {reynolds}", xlabel="u / U at x = L/2", ylabel="y / L")
        bottom.set(xlabel="x / L", ylabel="v / U at y = L/2")
        for ax in (top, bottom):
            ax.grid(alpha=0.3)
            ax.legend(fontsize=8)
    save(fig, "centreline_profiles")


def history_figure(runs):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), layout="constrained", sharey=True)
    for ax, reynolds in zip(axes, REYNOLDS):
        plot_history(ax, runs[reynolds, CELLS[-1]][0], f"Re = {reynolds}, 128 × 128")
    axes[0].legend(fontsize=8, loc="lower left", bbox_to_anchor=(0.02, 0.32))
    save(fig, "convergence_history")


def error_figure(runs):
    fig, ax = plt.subplots(figsize=(6.2, 4.6), layout="constrained")
    spacing = [1 / cells for cells in CELLS]
    for reynolds, colour in zip(REYNOLDS, ("#1f5fa8", "#c4501b", "#3c8d5a")):
        errors = [compare_with_ghia(runs[reynolds, cells][0].state,
                                    runs[reynolds, cells][1], WALLS, reynolds)["u"]["rms"]
                  for cells in CELLS]
        ax.loglog(spacing, errors, "o-", color=colour, label=f"Re = {reynolds}")
    ax.set_xticks(spacing, [f"1/{cells}" for cells in CELLS])
    ax.minorticks_off()
    ax.set(xlabel="cell size h / L", ylabel="RMS difference in u from Ghia et al.",
           title="Difference from the benchmark")
    ax.grid(alpha=0.3)
    ax.legend()
    save(fig, "benchmark_difference")


def run_table(runs):
    rows = []
    for (reynolds, cells), (result, grid, summary) in runs.items():
        state = result.state
        rows.append([reynolds, f"{cells} × {cells}", f"{result.time_step:.4g}", state.step,
                     f"{state.time:.1f}", f"{max_divergence(state.u, state.v, grid):.0e}",
                     f"{summary['runtime_seconds']:.0f}"])
    return markdown_table(["Re", "Grid", "Time step", "Steps", "Time to steady",
                           "Largest divergence", "Run time (s)"], rows)


def benchmark_table(runs):
    rows = []
    for (reynolds, cells), (result, grid, _) in runs.items():
        report = compare_with_ghia(result.state, grid, WALLS, reynolds)
        for component in "uv":
            part = report[component]
            everything = part["all_points"]
            rows.append([reynolds, f"{cells} × {cells}", component, f"{part['rms']:.4f}",
                         f"{part['max']:.4f}", part["points"], f"{everything['rms']:.4f}",
                         f"{everything['max']:.4f}"])
    return markdown_table(["Re", "Grid", "Velocity", "RMS", "Largest", "Points used",
                           "RMS, all 17", "Largest, all 17"], rows)


def vortex_table(runs):
    rows = []
    for reynolds in REYNOLDS:
        result, grid, _ = runs[reynolds, CELLS[-1]]
        x, y, psi = primary_vortex(result.state.u, grid)
        rows.append([reynolds, f"{x:.4f}", f"{y:.4f}", f"{psi:.5f}"])
    return markdown_table(["Re", "x / L", "y / L", "Stream function"], rows)


def convergence_table(runs):
    rows = []
    for reynolds in REYNOLDS:
        values = [monitored(*runs[reynolds, cells][:2]) for cells in CELLS]
        for quantity in values[0]:
            three = [value[quantity] for value in values]
            order, gci = grid_convergence(*three)
            judged = ["not monotonic", "-"] if order is None else [f"{order:.2f}", f"{gci:.2f}%"]
            rows.append([reynolds, quantity, *(f"{value:.5f}" for value in three), *judged])
    return markdown_table(["Re", "Quantity", "32", "64", "128", "Observed order", "GCI (fine)"], rows)


def sensitivity_table(runs):
    base = monitored(*runs[100, 64][:2])
    half = monitored(*load_converged(run_name(100, 64, step_factor=0.5))[:2])
    tight = monitored(*load_converged(run_name(100, 64, tolerance=1e-8))[:2])
    rows = [[name, f"{base[name]:.6f}", f"{half[name]:.6f}", f"{tight[name]:.6f}"] for name in base]
    return markdown_table(["Quantity", "Standard run", "Half the time step", "Tolerance 1e-8"], rows)


def main():
    runs = {(reynolds, cells): load_converged(run_name(reynolds, cells))
            for reynolds in REYNOLDS for cells in CELLS}
    field_figure(runs, plot_speed, "speed", "speed / U")
    field_figure(runs, plot_pressure, "pressure", "relative pressure, p / (ρU²)")
    field_figure(runs, plot_streamlines, "streamlines")
    centreline_figure(runs)
    history_figure(runs)
    error_figure(runs)
    sections = [
        ("Runs", "Every run reached a velocity change below 1e-6 per unit time.", run_table(runs)),
        ("Difference from Ghia et al. (1982)",
         "Values are fractions of the lid speed. The first columns leave out one suspected "
         "misprint (Re = 400, v at x = 0.9063); the last two use all 17 points.",
         benchmark_table(runs)),
        ("Main vortex centre, 128 × 128", "", vortex_table(runs)),
        ("Grid convergence", "", convergence_table(runs)),
        ("Time step and tolerance, Re = 100, 64 × 64", "", sensitivity_table(runs)),
    ]
    text = "# Benchmark results\n\nThis file is written by `python -m benchmarks.report`. Do not edit it by hand.\n"
    for title, note, table in sections:
        text += f"\n## {title}\n\n" + (note + "\n\n" if note else "") + table + "\n"
    (DOCS / "benchmark_results.md").write_text(text, encoding="utf-8", newline="\n")
    print("Wrote docs/benchmark_results.md and docs/figures/")


if __name__ == "__main__":
    main()
