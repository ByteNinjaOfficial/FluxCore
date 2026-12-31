# FluxCore user guide

This guide covers installing FluxCore, using the web app, running cases from Python, reading the results, and finding your way around the code.

## 1. Install and start

**The easy way on Windows**

1. Install Python 3.12 from [python.org](https://www.python.org/downloads/).
2. Download the project from GitHub (**Code**, then **Download ZIP**) and extract it, or clone it with Git.
3. Double-click `start_fluxcore.bat`.

The first start installs what FluxCore needs and takes a few minutes. After that the app opens in your browser straight away. Keep the black window open while you use the app, and close it to stop.

**From the command line**

The [README](../README.md) has the setup commands. Then start the app with:

```powershell
.\.venv\Scripts\python.exe -m webapp
```

The app runs only on your own computer. Nothing is sent over the internet.

## 2. Use the web app

![The FluxCore web app](figures/web_app.jpg)

1. Pick one of the ready-made cases, or set the Reynolds number, grid and box size yourself. Re = 100, 400 and 1000 have published data to compare with.
2. Set wall speeds with the sliders around the box. Amber marks a moving wall.
3. Press **Run** and watch the flow develop. **Stop** ends a run early.
4. Switch between speed, pressure and streamlines, and point at the flow or a plot to read exact values. When a run ends, **Replay** shows how the flow developed from rest. The moving particles follow the calculated velocity.

The **Docs** page inside the app explains the physics, the method and the results, and has links that run each example.

| Setting | Meaning |
| --- | --- |
| Reynolds number | Ratio of inertia to viscosity, based on unit speed and unit length |
| Cells per unit length | Grid fineness. A box 1.5 wide with 32 cells has 48 cells across. |
| Wall speeds | How fast each wall slides along itself. Positive is right or up. |
| Box size | Width and height as multiples of the reference length |

### Cases worth trying

| Case | Settings | What to look for |
| --- | --- | --- |
| Standard cavity | Top 1, Re = 100, then 400 and 1000 | The vortex centre moves towards the middle, and the corner vortices grow |
| Opposite walls | Top 1, bottom −1 | One symmetric vortex, exactly in the centre |
| Walls moving together | Top 1, bottom 1 | Two vortices turning in opposite directions |
| Tall box | Height 2, top 1 | A second, much weaker vortex below the first |
| Too coarse a grid | Re = 1000 with 16 or 32 cells | The curves miss the benchmark points: this is grid error |

### Compare with your own data

Under **Compare with your own data**, choose a CSV file with two columns, position and velocity. A heading row is optional:

```csv
y,u
0,0
0.25,-0.17
0.5,-0.21
1,1
```

This works for results from ANSYS Fluent, OpenFOAM, a paper or an experiment. Divide lengths by the reference length and velocities by the lid speed first. **Save curves** and **Save picture** keep the current result. **Pin curves** keeps this run on the plots while you run another, which is the quickest way to compare two grids.

## 3. Read the results

- **Speed** shows where the fluid moves fast. The arrows show its direction.
- **Pressure** is relative, because only pressure differences matter in incompressible flow. It is low in the vortex core and high where the lid pushes fluid into a wall.
- **Streamlines** are paths followed by the steady flow. Blue vortices turn clockwise and orange ones anticlockwise.
- **Velocity change** should fall steadily. The flow counts as steady below 10⁻⁶.
- **Largest divergence** is the mass-conservation error. It should be tiny, about 10⁻¹² or smaller. The app calls it the mass error.

Before trusting a new case, run it on two grids. If the profiles barely change, the grid is fine enough.

### From a real problem to a Reynolds number

FluxCore works without units. For a real case, choose the length L and wall speed U, then calculate Re = UL/ν.

Example: a 1 cm box of oil with ν = 10⁻⁴ m²/s and a lid moving at 1 m/s has Re = 1 × 0.01 / 10⁻⁴ = 100. A result of 0.21 then means 0.21 m/s. Multiply lengths by L, velocities by U, times by L/U and pressures by ρU².

## 4. Run cases from the command line

| Command (after `.\.venv\Scripts\python.exe`) | What it does |
| --- | --- |
| `-m cases.couette` | Couette flow against its exact solution |
| `-m cases.poiseuille` | Poiseuille flow against its exact solution, on three grids |
| `-m cases.lid_driven_cavity --re 400 --cells 64` | One cavity case, saved in `results/cavity/` |
| `-m benchmarks.report` | Rebuilds every table and figure in the report from saved runs |
| `-m unittest discover -s tests` | All automated tests |

## 5. Write your own case

Save this as `cases/my_case.py` and run it with `-m cases.my_case`:

```python
import matplotlib.pyplot as plt

from fluxcore import CavityWalls, Grid2D, ProjectionSolver, SolverSettings
from fluxcore.diagnostics import primary_vortex
from fluxcore.postprocessing import plot_speed, plot_streamlines

grid = Grid2D(nx=32, ny=64, lx=1.0, ly=2.0)
walls = CavityWalls(top=1.0)
settings = SolverSettings(reynolds=200)

result = ProjectionSolver(grid, walls, settings).run()
print(result.status, "after", result.state.step, "steps")
print("Main vortex (x, y, stream function):", primary_vortex(result.state.u, grid))

fig, axes = plt.subplots(1, 2)
plot_speed(axes[0], result.state, grid, "Speed")
plot_streamlines(axes[1], result.state, grid, "Streamlines")
fig.savefig("results/my_case.png", dpi=150)
```

For channel flow, replace `CavityWalls` with `PeriodicChannel` and drive it with a moving wall or `body_force`. `cases/couette.py` and `cases/poiseuille.py` are short examples.

## 6. How the code follows the physics

One time step is the function `advance` in `fluxcore/solver.py`. Read it first, then follow it outwards.

| Step | Physics | Code |
| --- | --- | --- |
| Boundary values | No slip and no flow through walls | `boundary_conditions.py` |
| Predict | Convection carries momentum, viscosity spreads it | `momentum.py` |
| Mass error | How far the predicted flow is from conserving mass | `divergence` in `operators.py` |
| Solve | The pressure that removes that error | `pressure.py` |
| Correct | The pressure gradient pushes the flow back to conserving mass | `advance` in `solver.py` |

[numerical_formulation.md](numerical_formulation.md) gives the equations, and the [technical report](technical_report.md) gives the results.

### Questions you may be asked

- **Why is there no equation for pressure?** Density is constant, so the gas law does not apply. Pressure takes whatever value keeps the flow divergence-free.
- **Why a staggered grid?** It couples each pressure to its neighbours and prevents checkerboard patterns.
- **How do you know it is right?** Couette and Poiseuille flow match exact solutions, operators converge at second order, and the cavity matches published results.
- **What limits the time step?** Viscous diffusion on fine grids at low Re, and convection at higher Re.
- **Why is Re = 1000 less accurate?** The layers next to the walls are thinner, so the same grid has fewer cells across them.
- **Verification or validation?** Mostly verification: it shows the equations are solved correctly. The benchmark is another computation, not an experiment.

## 7. When something goes wrong

| Problem | What to do |
| --- | --- |
| `py` is not recognised | Install Python from python.org, then try again |
| Port 8000 is in use | Start with `-m webapp --port 8010` |
| "FluxCore is not running" | The black window was closed. Start the app again and reload the page. |
| Setup stopped partway | Check your internet connection and double-click `start_fluxcore.bat` again |
| "Not converged" | The step limit was reached. Use a coarser grid or a lower Reynolds number. |
| "Unstable" | In your own script, remove `time_step` or lower `safety` |

## 8. Limits

FluxCore covers two-dimensional, laminar, incompressible flow in rectangular boxes and channels. It has no turbulence model, so the app stops at Re = 1000, the highest value checked against published data. It cannot simulate aerofoils, curved shapes or compressible flow.
