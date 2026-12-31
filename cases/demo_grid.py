"""Visualize the staggered grid and verify the divergence operator."""
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from fluxcore import Grid2D, divergence

OUTPUT = Path(__file__).resolve().parents[1] / "results" / "grid.png"


def main():
    grid = Grid2D(nx=10, ny=8)
    p, u, v = grid.zero_fields()
    print(f"Grid: {grid.nx} x {grid.ny}; dx={grid.dx:.3f}, dy={grid.dy:.3f} m")
    print(f"Array shapes: p={p.shape}, u={u.shape}, v={v.shape}")

    fig, ax = plt.subplots(figsize=(8, 7), layout="constrained")
    for x in grid.x_faces:
        ax.axvline(x, color="0.8", lw=0.8)
    for y in grid.y_faces:
        ax.axhline(y, color="0.8", lw=0.8)
    for coordinate, marker, color, label in [
        (grid.pressure_coordinates, "o", "#243C5A", "p: cell centers"),
        (grid.u_coordinates, ">", "#2588BF", "u: vertical faces"),
        (grid.v_coordinates, "^", "#169979", "v: horizontal faces"),
    ]:
        X, Y = coordinate()
        ax.scatter(X, Y, marker=marker, s=22, color=color, label=label, zorder=2)
    ax.set(xlabel="x (m)", ylabel="y (m)", title="FluxCore — staggered grid (MAC)",
           aspect="equal", xlim=(-0.06, 1.06), ylim=(-0.06, 1.06))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=3, fontsize=9)
    OUTPUT.parent.mkdir(exist_ok=True)
    fig.savefig(OUTPUT, dpi=180)
    print(f"Saved {OUTPUT.name} in {OUTPUT.parent.name}/")

    # Analytic test: divergence of U=(sin(pi*x), sin(pi*y))
    # is pi*cos(pi*x)+pi*cos(pi*y). This is not a flow solution.
    print("\nGrid refinement: manufactured divergence test")
    previous = None
    for n in (20, 40, 80, 160):
        g = Grid2D(nx=n, ny=n)
        Xu, Yu = g.u_coordinates()
        Xv, Yv = g.v_coordinates()
        Xp, Yp = g.pressure_coordinates()
        numerical = divergence(np.sin(np.pi * Xu), np.sin(np.pi * Yv), g)
        exact = np.pi*(np.cos(np.pi*Xp) + np.cos(np.pi*Yp))
        error = np.sqrt(np.mean((numerical-exact)**2))
        order = "-" if previous is None else f"{np.log2(previous/error):.3f}"
        print(f"{n:3d} x {n:3d} | RMS error {error:.6e} | order {order}")
        previous = error


if __name__ == "__main__":
    main()
