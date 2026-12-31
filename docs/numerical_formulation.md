# Numerical formulation

## Equations

FluxCore works in non-dimensional variables. Lengths are divided by the cavity side L, velocities by the lid speed U, time by L/U and pressure by ρU². The Reynolds number is then the only physical parameter.

    du/dx + dv/dy = 0

    du/dt + d(uu)/dx + d(uv)/dy = -dp/dx + (1/Re) (d²u/dx² + d²u/dy²) + fx
    dv/dt + d(uv)/dx + d(vv)/dy = -dp/dy + (1/Re) (d²v/dx² + d²v/dy²) + fy

The flow is two-dimensional, laminar and incompressible, and the fluid is Newtonian. The constant force (fx, fy) is zero for the cavity. In Poiseuille flow it stands in for a constant pressure gradient.

## Grid

The grid is a uniform staggered (MAC) grid. Pressure sits at cell centres, u on vertical faces and v on horizontal faces. Arrays are indexed `[y, x]`:

    p.shape = (ny, nx)
    u.shape = (ny, nx+1)
    v.shape = (ny+1, nx)

This layout ties pressure and velocity together and prevents checkerboard pressure patterns.

## Space

All derivatives are second-order central differences. Where a product such as uv needs a velocity between two stored points, the two neighbours are averaged. The divergence in cell (j, i) is

    (u[j,i+1] - u[j,i])/dx + (v[j+1,i] - v[j,i])/dy

## Boundaries

- **Velocity normal to a wall** lies on the wall face and is set to zero directly.
- **Velocity along a wall** is stored half a cell away. A ghost value outside the domain, `ghost = 2*wall - inside`, makes the average at the wall correct.
- **Pressure** has zero normal gradient at solid walls.
- **Channel flows** repeat in x, so the left and right edges are joined.

The lid speed jumps from 0 to 1 at the two top corners. This is part of the standard problem and is not smoothed. The pressure there grows without limit as the grid is refined.

## Projection method

Each time step has three parts:

1. **Predict.** Advance u and v with convection, viscosity and body force, using explicit Euler and no pressure.
2. **Solve.** Find the pressure from `div(grad p) = div(u*) / dt`.
3. **Correct.** Subtract `dt * grad p` from the velocity.

The pressure matrix is built from the same divergence and gradient used in steps 2 and 3, so the corrected velocity conserves mass to rounding error. Pressure is only known up to a constant: one cell is held fixed during the solve, then the result is shifted to zero mean. The matrix never changes, so it is factorised once per run.

## Time step

The time step is 0.8 times the smallest of:

| Limit | Value |
| --- | --- |
| Diffusion | Re / (2 (1/dx² + 1/dy²)) |
| Convection with this scheme | 2 / Re |
| CFL | min(dx, dy) |

The last two are for a top speed of 1. They are estimates for a nonlinear flow, not guarantees, so each run also watches for values that stop being finite.

## Steady state

A run is converged when the largest velocity change per unit time stays below 1e-6 for three checks in a row, 50 steps apart. A run that reaches its step limit is reported as "not converged", and a run that blows up as "unstable".
