"""Run the wind-tunnel checks and write docs/wind_tunnel_results.md.

Run with: python -m benchmarks.tunnel_report   (several minutes, in parallel)
"""
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from benchmarks.external_flow import published

REPORT = Path(__file__).resolve().parents[1] / "docs" / "wind_tunnel_results.md"
WORKERS = 8
START_UP = 2.0
# shape, Reynolds number, angle, cells per body length, flow time
CASES = [("circle", 20, 0, 16, 25), ("circle", 20, 0, 24, 25),
         ("circle", 40, 0, 16, 40), ("circle", 40, 0, 32, 40),
         ("circle", 100, 0, 24, 110), ("circle", 100, 0, 32, 110),
         ("naca", 1000, 0, 32, 20), ("naca", 1000, 0, 64, 20),
         ("naca", 2000, 0, 64, 15), ("naca", 5000, 0, 64, 15),
         ("naca", 10000, 0, 64, 15), ("naca", 10000, 0, 96, 12),
         ("naca", 1000, 10, 32, 60), ("naca", 1000, 10, 48, 70),
         ("naca", 1000, 10, 64, 70)]
NAMES = {"circle": "Cylinder", "naca": "NACA 0012"}


def run_case(case):
    """Run one case and return its force summary."""
    from fluxcore import shapes
    from fluxcore.immersed_body import ImmersedBody
    from fluxcore.tunnel import TunnelSettings, TunnelSolver
    from fluxcore.tunnel_diagnostics import coefficients, force_summary
    from fluxcore.tunnel_grid import TunnelGrid

    shape, reynolds, angle, cells, duration = case
    outline = shapes.rotate(shapes.circle() if shape == "circle" else shapes.naca4(), angle)
    low, high = outline.min(axis=0), outline.max(axis=0)
    grid = TunnelGrid.around((low[0], high[0], low[1], high[1]), cells)
    solver = TunnelSolver(grid, TunnelSettings(reynolds), ImmersedBody(outline, grid))
    state = solver.initial_state(disturbance=0.5)
    rows = []
    while state.time < duration:
        solver.advance(state)
        if state.time > START_UP:
            rows.append((state.time, *coefficients(state.force)))
    return force_summary(*zip(*rows))


def _range(values, key):
    if key not in values:
        return "–"
    low, high = values[key]
    return f"{low}" if low == high else f"{low} to {high}"


def main():
    # One thread each, so the parallel runs do not compete.
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    with ProcessPoolExecutor(WORKERS) as pool:
        results = list(pool.map(run_case, CASES))
    lines = ["# Wind tunnel results", "",
             "Written by `python -m benchmarks.tunnel_report`. Each cell shows the FluxCore",
             "value, then the published value in brackets. Coefficients use the body length",
             "and the oncoming speed. The tunnel walls are 30 body lengths away on each side.", "",
             "| Body | Re | Angle | Cells | Flow time | Drag | Lift | Lift swing | Strouhal |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    sources = []
    for (shape, reynolds, angle, cells, duration), found in zip(CASES, results):
        data = published(shape, "0012", reynolds, angle)
        cell = {key: ("none" if found[key] is None else f"{found[key]:z.3f}")
                + f" ({_range(data['values'], key)})" for key in found}
        lines.append(f"| {NAMES[shape]} | {reynolds} | {angle}° | {cells} | {duration} | {cell['drag']} "
                     f"| {cell['lift']} | {cell['swing']} | {cell['strouhal']} |")
        source = f"- {NAMES[shape]}, Re {reynolds}, {angle}°: {data['source']}"
        if source not in sources:
            sources.append(source)
    lines += ["", "## Sources", "", *sources, ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
