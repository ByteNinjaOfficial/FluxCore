# FluxCore

FluxCore is a two-dimensional flow solver written in Python. It solves the continuity and Navier–Stokes equations for incompressible, laminar flow, using finite differences on a staggered grid and a pressure projection method.

The aim is to build a small CFD solver from first principles, so that every step from the governing equations to the final plots can be explained and checked.

## Status

Version 2.0.0. FluxCore solves the lid-driven cavity, checked against published data from Re = 100 to 5000, and reproduces Couette and Poiseuille flow. Its wind tunnel solves the flow past a cylinder, an aerofoil or any closed outline, and gives the drag and lift ([results](docs/wind_tunnel_results.md)). See the [technical report](docs/technical_report.md) for the results and limits, and the [user guide](docs/user_guide.md) for how to use it.

![Streamlines at Re = 100, 400 and 1000](docs/figures/streamlines.png)

## Scope

- Two-dimensional, incompressible, laminar flow
- Newtonian fluid with constant density and viscosity
- Closed boxes and channels on uniform grids
- Open flow past any closed 2D outline, at Reynolds numbers from 10 to 10,000

Turbulence and three-dimensional flow are outside the current scope. Full-size aircraft wings fly at Reynolds numbers in the millions, so they are outside it too.

## Quick start on Windows

Install Python 3.12, download this project, and double-click `start_fluxcore.bat`. The app opens in your browser, where you can set the real speed, size and fluid or the Reynolds number, the wall speeds and the box size, watch the flow develop, and compare it with published data or your own. The **Wind tunnel** tab does the same for a body in an open stream, including shapes you draw or load from a file. A docs page inside the app explains the physics, the method and the results.

![The FluxCore web app](docs/figures/web_app.jpg)

Pressure around a stalled NACA 0012 aerofoil at 25° and Re = 500, in the wind tunnel:

![Wind tunnel tab showing a stalled aerofoil](docs/figures/wind_tunnel.jpg)

## Setup from the command line

FluxCore needs Python 3.11 or 3.12. It uses NumPy, SciPy and Matplotlib, and OpenCascade to read CAD files. Run these commands from the project folder in Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Running the cases

The web app:

```powershell
.\.venv\Scripts\python.exe -m webapp
```

Couette and Poiseuille flow, compared with their exact solutions:

```powershell
.\.venv\Scripts\python.exe -m cases.couette
.\.venv\Scripts\python.exe -m cases.poiseuille
```

One cavity case, which takes a few seconds and is saved in `results/cavity/`:

```powershell
.\.venv\Scripts\python.exe -m cases.lid_driven_cavity --re 100 --cells 64
```

All the runs behind the report, then the figures and tables. The longest run takes several minutes:

```powershell
foreach ($re in 100, 400, 1000) { foreach ($n in 32, 64, 128) { .\.venv\Scripts\python.exe -m cases.lid_driven_cavity --re $re --cells $n } }
.\.venv\Scripts\python.exe -m cases.lid_driven_cavity --re 100 --cells 64 --step-factor 0.5
.\.venv\Scripts\python.exe -m cases.lid_driven_cavity --re 100 --cells 64 --tolerance 1e-8
.\.venv\Scripts\python.exe -m benchmarks.report
```

The cavity at higher Reynolds numbers, which takes 10 to 30 minutes a run, then its table:

```powershell
foreach ($re in 3200, 5000) { foreach ($n in 64, 128) { .\.venv\Scripts\python.exe -m cases.lid_driven_cavity --re $re --cells $n --scheme adams-bashforth } }
.\.venv\Scripts\python.exe -m benchmarks.high_reynolds
```

The wind tunnel checks, which take several minutes:

```powershell
.\.venv\Scripts\python.exe -m benchmarks.tunnel_report
```

A picture of the staggered grid, with an accuracy check of the divergence operator:

```powershell
.\.venv\Scripts\python.exe -m cases.demo_grid
```

On macOS or Linux, use `python3 -m venv .venv` and `.venv/bin/python` instead.

## Project structure

```text
FluxCore/
├── fluxcore/                    Reusable solver package
│   ├── grid.py                  Staggered grid and array shapes
│   ├── operators.py             Divergence, gradient and Laplacian
│   ├── settings.py              Run settings and time-step limits
│   ├── boundary_conditions.py   Cavity walls and periodic channel
│   ├── momentum.py              Convection and diffusion
│   ├── pressure.py              Pressure matrix and solver
│   ├── solver.py                Projection method and time loop
│   ├── steady.py                Direct solution for steady cavity flow
│   ├── diagnostics.py           Measurements of a flow (read only)
│   ├── postprocessing.py        Plots of flow fields and histories
│   ├── storage.py               Saving and loading runs
│   ├── tunnel_grid.py           Stretched grid around a body
│   ├── shapes.py                Body outlines, including NACA aerofoils
│   ├── cad_import.py            Outlines from STEP and IGES files
│   ├── immersed_body.py         Holds a body still, gives drag and lift
│   ├── tunnel.py                Wind tunnel time step
│   ├── tunnel_pressure.py       Wind tunnel pressure solver
│   └── tunnel_diagnostics.py    Averages, shedding frequency, vorticity
├── cases/                       Couette, Poiseuille, cavity and grid demo
├── webapp/                      Local web page that runs the solver
├── benchmarks/                  Reference data, comparison and report builder
├── tests/                       Automated tests
├── docs/                        User guide, report, results, figures, notes, plans
├── results/                     Raw run output, ignored by Git
├── requirements.txt
├── start_fluxcore.bat           Sets up and opens the app on Windows
└── README.md
```

## Documentation

- [User guide](docs/user_guide.md)
- [Technical report](docs/technical_report.md)
- [Benchmark results](docs/benchmark_results.md)
- [Cavity results at Re = 3200 and 5000](docs/high_reynolds_results.md)
- [Wind tunnel results](docs/wind_tunnel_results.md)
- [Numerical formulation](docs/numerical_formulation.md)
- [Implementation plan, version 2 (current)](docs/plans/implementation_plan_v2.pdf)
- [Implementation plan, version 1](docs/plans/implementation_plan_v1.pdf)

## Benchmark reference

U. Ghia, K. N. Ghia and C. T. Shin, "High-Re solutions for incompressible flow using the Navier–Stokes equations and a multigrid method", *Journal of Computational Physics*, 48(3), 387–411, 1982.
