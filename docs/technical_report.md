# FluxCore technical report

Version 1.0.0

## Summary

FluxCore is a Python solver for two-dimensional, incompressible, laminar flow. It uses finite differences on a staggered grid and a pressure projection method. Applied to the lid-driven cavity on a 128 × 128 grid, it agrees with the results of Ghia, Ghia and Shin (1982) to within 0.9% of the lid speed at Re = 100, 0.5% at Re = 400 and 1.2% at Re = 1000. The Re = 400 figure leaves out one reference value believed to be a misprint. At Re = 100 the solver converges at second order, with an estimated grid error of about 0.2% or less.

## 1. Objective

Commercial CFD codes hide their numerical method. FluxCore builds one from the governing equations, so that each step can be explained and checked. The lid-driven cavity is the main test because it has simple geometry and trusted published data, yet still contains shear layers, separation and recirculation.

## 2. Physical model

A square box of side L holds a viscous fluid. The top wall slides at speed U and the other three walls are fixed. The only parameter is the Reynolds number, Re = UL/ν.

The flow is assumed to be two-dimensional, incompressible, laminar and Newtonian, with constant properties and no gravity. In incompressible flow there is no equation of state for pressure. Pressure instead takes whatever value keeps the velocity field free of divergence.

## 3. Numerical method

The full formulation is in [numerical_formulation.md](numerical_formulation.md). In brief:

- **Grid:** uniform staggered (MAC) grid, with pressure at cell centres and velocities on cell faces.
- **Space:** second-order central differences, with convection in conservative form.
- **Time:** explicit Euler, with the time step set by stability limits.
- **Pressure:** projection method, with a sparse direct solver factorised once per run.
- **Steady state:** velocity change below 10⁻⁶ per unit time for three checks in a row.

## 4. Verification

Each part was tested against a known answer before the parts were combined.

| Test | Result |
| --- | --- |
| Divergence, convection and diffusion on smooth fields | Second order |
| Pressure solver on p = cos(πx) cos(πy) | Second order |
| Projection of a random velocity field | Divergence below 10⁻¹⁰ |
| Couette flow, steady, 32 cells | Largest error 6 × 10⁻⁷ |
| Couette flow, start-up from rest | Within 2 × 10⁻³ of the exact series solution |
| Poiseuille flow, 8, 16 and 32 cells | Errors 1.56 × 10⁻², 3.91 × 10⁻³ and 9.77 × 10⁻⁴, order 2.00 |
| Lid direction reversed | Exact mirror image |

The steady Couette profile is a straight line, which central differences reproduce exactly. The small error left is the steady-state tolerance, not grid error.

## 5. Cavity results

![Speed and velocity direction](figures/speed.png)

The lid drags fluid to the right. The fluid turns down at the right wall and returns along the bottom, forming one clockwise vortex. As Re rises, the layers next to the walls become thinner and the vortex centre moves from (0.615, 0.738) at Re = 100 to (0.531, 0.566) at Re = 1000, closer to the middle of the box.

![Streamlines](figures/streamlines.png)

Blue lines turn clockwise and orange lines anticlockwise. The two corner vortices grow with Re, and the right one is always larger. Line spacing differs between the blue and orange sets, so it should not be used to compare their strength.

![Relative pressure](figures/pressure.png)

Pressure is lowest in the vortex core, where it balances the centrifugal effect of the turning flow, and at the top left corner. It is highest at the top right corner, where the lid drives fluid into the wall. The lid speed is discontinuous at both top corners, so the pressure there keeps growing as the grid is refined. The colour scale is capped for this reason.

![Convergence history](figures/convergence_history.png)

All runs reached steady state. The largest divergence stayed below 10⁻¹², so mass is conserved to rounding error throughout.

## 6. Benchmark comparison

![Centreline profiles](figures/centreline_profiles.png)

Largest difference from Ghia et al. on the 128 × 128 grid, as a fraction of the lid speed:

| Re | u on the vertical centreline | v on the horizontal centreline |
| --- | --- | --- |
| 100 | 0.005 | 0.009 |
| 400 | 0.002 | 0.005 |
| 1000 | 0.003 | 0.012 |

**Suspected misprint.** At Re = 400 the reference gives v = -0.23827 at x = 0.9063. This point falls well off the smooth curve through its neighbours, and the transcription used here also marks it as probably wrong. The table leaves it out. With it included, the largest v difference at Re = 400 is 0.150. Both versions are in [benchmark_results.md](benchmark_results.md).

**Second reference.** Botella and Peyret (1998) solved the Re = 1000 case with a high-accuracy spectral method. Their values are quoted here from the comparison table of Erturk, Corke and Gökçöl.

| Re = 1000 | FluxCore, 128 × 128 | Botella and Peyret |
| --- | --- | --- |
| Vortex centre | (0.5309, 0.5657) | (0.5308, 0.5652) |
| Stream function, magnitude | 0.1175 | 0.1189 |

The vortex is in the right place but about 1.2% too weak, which is in line with the grid error estimated below.

![Difference from the benchmark against cell size](figures/benchmark_difference.png)

At Re = 400 and 1000 the difference falls quickly as the grid is refined. At Re = 100 it rises slightly, from 0.0013 to 0.0023, even though the solution itself is converging. The estimated grid error there is already smaller than the difference from the reference. The likely cause is the limited accuracy of the 1982 data, which was itself computed on a 129 × 129 grid.

## 7. Grid, time-step and tolerance checks

Lowest u on the vertical centreline:

| Re | 32 × 32 | 64 × 64 | 128 × 128 | Observed order | GCI |
| --- | --- | --- | --- | --- | --- |
| 100 | -0.2090 | -0.2128 | -0.2137 | 2.04 | 0.2% |
| 400 | -0.2981 | -0.3204 | -0.3266 | 1.84 | 0.9% |
| 1000 | -0.3190 | -0.3663 | -0.3826 | 1.53 | 2.8% |

The order is close to 2 at Re = 100 and falls as Re rises. At Re = 1000 the coarse grid does not resolve the thin wall layers, so its GCI is only a rough guide. Some quantities behave less regularly: the centre velocity at Re = 400 does not converge monotonically, so no order is reported for it.

At Re = 100 on the 64 × 64 grid, halving the time step or tightening the tolerance to 10⁻⁸ changed the monitored values by no more than about 0.000001. Time step and stopping rule therefore do not affect the results.

## 8. Limitations

- The solver covers two-dimensional laminar flow on uniform rectangular grids only.
- The Re = 1000 results still carry a grid error of about 2 to 3%. A finer grid, or one refined near the walls, would reduce it.
- Explicit time stepping is only first-order accurate in time, and it forces small steps. This does not affect steady results.
- The comparison is with other computations, not with experiments. It shows that the equations are solved correctly, not that the model matches a real cavity, which would be three-dimensional.
- The Ghia values come from typed transcriptions and still need to be checked against the original paper.

## 9. Possible extensions

- Cavities of other proportions, or with a second moving wall
- Grids refined near the walls
- Channel flow with an inlet and outlet, then a backward-facing step
- The same case in OpenFOAM or ANSYS Fluent, as a cross-check

## References

1. U. Ghia, K. N. Ghia and C. T. Shin, "High-Re solutions for incompressible flow using the Navier–Stokes equations and a multigrid method", *Journal of Computational Physics*, 48(3), 387–411, 1982. doi:10.1016/0021-9991(82)90058-4
2. O. Botella and R. Peyret, "Benchmark spectral results on the lid-driven cavity flow", *Computers & Fluids*, 27(4), 421–433, 1998. doi:10.1016/S0045-7930(98)00002-4
3. E. Erturk, T. C. Corke and C. Gökçöl, "Numerical solutions of 2-D steady incompressible driven cavity flow at high Reynolds numbers", 2004. [arXiv:cs/0411047](https://arxiv.org/abs/cs/0411047)
4. NASA Glenn Research Center, [Examining Spatial (Grid) Convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html)
