# FluxCore v0.1.0

A developing Python-based two-dimensional incompressible CFD solver.
This checkpoint implements the **grid and basic spatial operators**, not
the complete Navier–Stokes solver yet.

## Goal

Solve laminar, incompressible 2D flow on a uniform rectangular structured
grid using finite differences and a pressure projection method. The
eventual solver will handle initial/boundary conditions, time integration,
pressure correction and verification/validation.

## Setup (Windows PowerShell)

Extract this archive and open a terminal in the FluxCore folder.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo_grid.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` instead.

The demonstration saves `grid.png` and prints the numerical divergence
error on successively refined grids. A second-order spatial operator
should show roughly a fourfold reduction in error when grid spacing halves.

## Files

- `fluxcore/grid.py`: geometry, coordinates and zero-initialized arrays.
- `fluxcore/operators.py`: divergence, interior pressure gradient and
  interior scalar Laplacian.
- `demo_grid.py`: staggered grid plot and manufactured-function check.
- `tests/test_grid.py`: seven automated checks.
- `requirements.txt`: project dependencies.

## Numerical formulation

The intended incompressible continuity equation is

    du/dx + dv/dy = 0

The momentum equations for constant-density, constant-viscosity
Newtonian fluid with no body force are

    du/dt + u du/dx + v du/dy = -(1/rho) dp/dx + nu (d²u/dx² + d²u/dy²)
    dv/dt + u dv/dx + v dv/dy = -(1/rho) dp/dy + nu (d²v/dx² + d²v/dy²)

where nu = mu/rho is kinematic viscosity.

FluxCore uses a staggered MAC (marker-and-cell) grid, with pressure at
cell centers and velocity components at the corresponding normal faces.
All NumPy arrays are indexed [y, x]. For nx × ny cells:

    p.shape = (ny, nx)
    u.shape = (ny, nx+1)
    v.shape = (ny+1, nx)

For a uniform grid, dx = lx/nx and dy = ly/ny. The numerical divergence
at cell (j,i) is

    (u[j,i+1]-u[j,i])/dx + (v[j+1,i]-v[j,i])/dy

The pressure gradient is evaluated on interior velocity faces with
the difference of the two neighboring cell pressures. The Laplacian
operator in this checkpoint is for interior scalar cell centers only.

## What is verified now?

The unit tests check indexing, geometry, exact derivatives of low-order
polynomials, second-order divergence accuracy under grid refinement,
and invalid grid/field input handling. The sinusoidal test field is
a manufactured mathematical function, not an incompressible flow result.

Boundary conditions, advection, viscous momentum terms, time integration,
and pressure projection are deliberately not implemented yet. This is
a foundational development checkpoint, not a validated physical solver.

## Next stage

Implement a one-dimensional diffusion equation and use it for
Couette and pressure-driven Poiseuille flow, validating against
analytical velocity profiles before integrating the full 2D equations.
