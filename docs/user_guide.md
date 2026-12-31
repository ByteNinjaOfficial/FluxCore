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

1. Pick one of the ready-made cases, or set the walls, box, fluid and grid yourself. Re = 100, 400, 1000, 3200 and 5000 have published data to compare with.
2. Set each wall to stationary (0 m/s) or moving, and type the speed of each moving wall in m/s. Amber marks a moving wall.
3. Press **Run** and watch the flow develop. **Stop** ends a run early. If the flow has not settled after about three seconds, the app solves directly for the steady flow, then checks it with normal time steps.
4. Switch between speed, pressure and streamlines, and point at the flow or a plot to read exact values. When a run ends, **Replay** shows how the flow developed from rest. The moving particles follow the calculated velocity.

The **Docs** page inside the app explains the physics, the method and the results, and has links that run each example. It also says what every graph and file tells you. In the simulator, hold the pointer over any setting, result or graph to see what it is for.

| Setting | Meaning |
| --- | --- |
| Reynolds number | Ratio of inertia to viscosity, based on the fastest wall and the box width. Changing it scales the wall speeds. |
| Cells across the width | Grid fineness. A box 1.5 times as tall as it is wide, with 32 cells, has 48 cells up its height. |
| Walls | Stationary, or moving along itself at a speed in m/s |
| Box width and height | Real inside size in mm. The height can be from half to twice the width. |
| Fluid | Air, water, glycerine, or your own density and viscosity |

### Cases worth trying

| Case | Settings | What to look for |
| --- | --- | --- |
| Standard cavity | Top wall moving, Re = 100, then 400 and 1000 | The vortex centre moves towards the middle, and the corner vortices grow |
| Opposite walls | Top moving right, bottom moving left, same speed | One symmetric vortex, exactly in the centre |
| Walls moving together | Top and bottom moving right, same speed | Two vortices turning in opposite directions |
| Tall box | Height twice the width, top wall moving | A second, much weaker vortex below the first |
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

### Use the wind tunnel

The **Wind tunnel** tab solves the flow past a body in an open stream.

1. Pick a ready-made case, or choose a shape: cylinder, square, ellipse, NACA aerofoil or your own.
2. For your own shape, draw a closed outline on the pad, load a STEP or IGES file, or load a file with two columns, x and y, in order around the edge. A 3D model is cut by a plane that you can move. The longest side counts as one body length.
3. Set the angle of attack, Reynolds number, cells per body length and flow time, then press **Run**. The page shows the time left.
4. Use the **Vortices** view to see the wake, and **Replay** to watch the last part of the run again.
5. Read the drag and lift coefficients on the right. **Save forces** keeps their history as a CSV file.

The number of cells can be any whole number up to 256 in the cavity and 200 in the wind tunnel. Doubling it takes at least eight times as long. Use at least 24 cells for a cylinder and 48 for an aerofoil. The page warns when a body is too thin for the grid or the grid is too coarse for the Reynolds number. [Wind tunnel results](wind_tunnel_results.md) compares the forces with published values, and the Docs page explains the method.

## 3. Read the results

- **Speed** shows where the fluid moves fast. The arrows show its direction.
- **Pressure** is relative, because only pressure differences matter in incompressible flow. It is low in the vortex core and high where the lid pushes fluid into a wall.
- **Streamlines** are paths followed by the steady flow. Blue vortices turn clockwise and orange ones anticlockwise.
- **Velocity change** should fall steadily. The flow counts as steady below 10⁻⁶.
- **Largest divergence** is the mass-conservation error. It should be tiny, about 10⁻¹² or smaller. The app calls it the mass error.

Before trusting a new case, run it on two grids. If the profiles barely change, the grid is fine enough.

### From a real problem to a Reynolds number

Both tabs do this for you. Under **Real speed and size**, type the speed in m/s, the length in mm and the fluid, and the page works out the Reynolds number. After a run it shows the speed, time, forces and shedding frequency in real units.

To do it by hand, choose the length L and speed U, then calculate Re = UL/ν.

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

FluxCore covers two-dimensional, laminar, incompressible flow in closed boxes, channels and an open wind tunnel. It has no turbulence model. The app accepts Reynolds numbers from 10 to 10,000, but results above 1000 need fine grids and more care, as the page explains. An aerofoil in the wind tunnel is a slice of a very small or slow wing, not a full-size aircraft wing. FluxCore cannot simulate compressible flow.
