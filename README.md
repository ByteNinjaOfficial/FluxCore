# FluxCore

FluxCore is a two-dimensional flow solver written in Python. It solves the continuity and Navier–Stokes equations for incompressible, laminar flow, using finite differences on a staggered grid and a pressure projection method.

The aim is to build a small CFD solver from first principles, so that every step from the governing equations to the final plots can be explained and checked.

## Status

Early development. The solver is not complete and does not simulate flow yet.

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

## Tools

Python 3.11 or 3.12, NumPy, SciPy and Matplotlib.

## Benchmark reference

U. Ghia, K. N. Ghia and C. T. Shin, "High-Re solutions for incompressible flow using the Navier–Stokes equations and a multigrid method", *Journal of Computational Physics*, 48(3), 387–411, 1982.
