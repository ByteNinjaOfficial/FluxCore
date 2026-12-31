# FluxCore

FluxCore is a two-dimensional flow solver written in Python. It solves the continuity and Navier–Stokes equations for incompressible, laminar flow, using finite differences on a staggered grid and a pressure projection method.

The aim is to build a small CFD solver from first principles, so that every step from the governing equations to the final plots can be explained and checked.

## Status

Version 0.1.0. The staggered grid and basic operators are in place and tested. Boundary conditions, momentum terms and the pressure solver are still to come, so FluxCore does not simulate flow yet.

## Scope

- Two-dimensional, incompressible, laminar flow
- Newtonian fluid with constant density and viscosity
- Uniform grids on rectangular domains

Turbulence, complex geometry and three-dimensional flow are outside the current scope.

## Roadmap

1. Mathematical foundation and grid generation
2. Spatial and time discretisation
3. Couette and Poiseuille flow, checked against exact solutions
4. Pressure–velocity coupling with the projection method
5. Complete 2D Navier–Stokes solver
6. Lid-driven cavity benchmark at Re = 100, 400 and 1000, with a grid independence study
7. Plots and documentation

## Planned outputs

- Velocity and pressure contours
- Streamlines
- Convergence history
- Velocity profiles compared with exact solutions and published data

## Setup

FluxCore needs Python 3.11 or 3.12. It uses NumPy, SciPy and Matplotlib. Run these commands from the project folder in Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Draw the grid and check the divergence operator. The figure is saved in `results/`:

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
│   ├── settings.py              Re, grid size, time step, tolerances (planned)
│   ├── boundary_conditions.py   Wall faces and ghost values (planned)
│   ├── momentum.py              Convection and diffusion (planned)
│   ├── pressure.py              Pressure matrix and solver (planned)
│   ├── solver.py                Projection and time loop (planned)
│   └── postprocessing.py        Plots, profiles and histories (planned)
├── cases/                       Runnable scripts: grid demo now, flow cases later
├── benchmarks/                  Reference data and comparisons (planned)
├── tests/                       Automated tests
├── docs/                        Numerical notes and implementation plans
├── results/                     Generated output, ignored by Git
├── requirements.txt
└── README.md
```

## Documentation

- [Numerical formulation](docs/numerical_formulation.md)
- [Implementation plan, version 2 (current)](docs/plans/implementation_plan_v2.pdf)
- [Implementation plan, version 1](docs/plans/implementation_plan_v1.pdf)

## Benchmark reference

U. Ghia, K. N. Ghia and C. T. Shin, "High-Re solutions for incompressible flow using the Navier–Stokes equations and a multigrid method", *Journal of Computational Physics*, 48(3), 387–411, 1982.
