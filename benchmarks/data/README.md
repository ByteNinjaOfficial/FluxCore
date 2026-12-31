# Benchmark data

Centreline velocities for the lid-driven cavity at Re = 100, 400, 1000, 3200 and 5000, in units of the lid speed.

- `ghia_1982_u.csv`: u along the vertical centreline (Table I of the paper)
- `ghia_1982_v.csv`: v along the horizontal centreline (Table II of the paper)

**Source:** U. Ghia, K. N. Ghia and C. T. Shin, "High-Re solutions for incompressible flow using the Navier–Stokes equations and a multigrid method", *Journal of Computational Physics*, 48(3), 387–411, 1982. doi:10.1016/0021-9991(82)90058-4

**These values were copied from typed transcriptions, not from the paper itself:** [u table](https://gist.github.com/ivan-pi/3e9326d18a366ffe6a8e5bfda6353219) and [v table](https://gist.github.com/ivan-pi/caa6c6737d36a9140fbcf2ea59c78b3c). They still need to be checked against the original paper.

**Suspect values:**

- v = -0.23827 at x = 0.9063 for Re = 400. The transcription marks it as probably wrong, and it does not fit the points on either side.
- u = -0.86636 at y = 0.4531 for Re = 3200. The points on either side are -0.04272 and -0.24427.

Both are kept in the files unchanged. Comparisons report errors both with and without it.
