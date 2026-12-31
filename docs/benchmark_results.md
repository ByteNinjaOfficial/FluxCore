# Benchmark results

This file is written by `python -m benchmarks.report`. Do not edit it by hand.

## Runs

Every run reached a velocity change below 1e-6 per unit time.

| Re | Grid | Time step | Steps | Time to steady | Largest divergence | Run time (s) |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | 32 × 32 | 0.016 | 1500 | 24.0 | 2e-14 | 1 |
| 100 | 64 × 64 | 0.004883 | 4650 | 22.7 | 6e-14 | 5 |
| 100 | 128 × 128 | 0.001221 | 18200 | 22.2 | 2e-13 | 72 |
| 400 | 32 × 32 | 0.004 | 13050 | 52.2 | 4e-15 | 6 |
| 400 | 64 × 64 | 0.004 | 12750 | 51.0 | 4e-14 | 12 |
| 400 | 128 × 128 | 0.004 | 12650 | 50.6 | 5e-13 | 53 |
| 1000 | 32 × 32 | 0.0016 | 75500 | 120.8 | 3e-15 | 31 |
| 1000 | 64 × 64 | 0.0016 | 70700 | 113.1 | 2e-14 | 64 |
| 1000 | 128 × 128 | 0.0016 | 70000 | 112.0 | 2e-13 | 225 |

## Difference from Ghia et al. (1982)

Values are fractions of the lid speed. The first columns leave out one suspected misprint (Re = 400, v at x = 0.9063); the last two use all 17 points.

| Re | Grid | Velocity | RMS | Largest | Points used | RMS, all 17 | Largest, all 17 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | 32 × 32 | u | 0.0013 | 0.0020 | 17 | 0.0013 | 0.0020 |
| 100 | 32 × 32 | v | 0.0036 | 0.0084 | 17 | 0.0036 | 0.0084 |
| 100 | 64 × 64 | u | 0.0018 | 0.0038 | 17 | 0.0018 | 0.0038 |
| 100 | 64 × 64 | v | 0.0043 | 0.0086 | 17 | 0.0043 | 0.0086 |
| 100 | 128 × 128 | u | 0.0023 | 0.0049 | 17 | 0.0023 | 0.0049 |
| 100 | 128 × 128 | v | 0.0047 | 0.0091 | 17 | 0.0047 | 0.0091 |
| 400 | 32 × 32 | u | 0.0154 | 0.0314 | 17 | 0.0154 | 0.0314 |
| 400 | 32 × 32 | v | 0.0201 | 0.0314 | 16 | 0.0353 | 0.1211 |
| 400 | 64 × 64 | u | 0.0036 | 0.0073 | 17 | 0.0036 | 0.0073 |
| 400 | 64 × 64 | v | 0.0044 | 0.0077 | 16 | 0.0351 | 0.1435 |
| 400 | 128 × 128 | u | 0.0010 | 0.0020 | 17 | 0.0010 | 0.0020 |
| 400 | 128 × 128 | v | 0.0022 | 0.0051 | 16 | 0.0363 | 0.1495 |
| 1000 | 32 × 32 | u | 0.0355 | 0.0670 | 17 | 0.0355 | 0.0670 |
| 1000 | 32 × 32 | v | 0.0440 | 0.0812 | 17 | 0.0440 | 0.0812 |
| 1000 | 64 × 64 | u | 0.0106 | 0.0178 | 17 | 0.0106 | 0.0178 |
| 1000 | 64 × 64 | v | 0.0107 | 0.0195 | 17 | 0.0107 | 0.0195 |
| 1000 | 128 × 128 | u | 0.0018 | 0.0030 | 17 | 0.0018 | 0.0030 |
| 1000 | 128 × 128 | v | 0.0058 | 0.0124 | 17 | 0.0058 | 0.0124 |

## Main vortex centre, 128 × 128

| Re | x / L | y / L | Stream function |
| --- | --- | --- | --- |
| 100 | 0.6152 | 0.7376 | -0.10345 |
| 400 | 0.5550 | 0.6057 | -0.11349 |
| 1000 | 0.5309 | 0.5657 | -0.11752 |

## Grid convergence

| Re | Quantity | 32 | 64 | 128 | Observed order | GCI (fine) |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | lowest u on the vertical centreline | -0.20901 | -0.21281 | -0.21374 | 2.04 | 0.18% |
| 100 | u at the cavity centre | -0.20394 | -0.20786 | -0.20883 | 2.01 | 0.19% |
| 100 | lowest v on the horizontal centreline | -0.25052 | -0.25299 | -0.25361 | 1.99 | 0.10% |
| 100 | stream function at the vortex centre | -0.10225 | -0.10321 | -0.10345 | 1.99 | 0.10% |
| 400 | lowest u on the vertical centreline | -0.29811 | -0.32042 | -0.32664 | 1.84 | 0.92% |
| 400 | u at the cavity centre | -0.11576 | -0.11496 | -0.11502 | not monotonic | - |
| 400 | lowest v on the horizontal centreline | -0.41872 | -0.44495 | -0.45176 | 1.94 | 0.66% |
| 400 | stream function at the vortex centre | -0.10661 | -0.11200 | -0.11349 | 1.85 | 0.63% |
| 1000 | lowest u on the vertical centreline | -0.31901 | -0.36629 | -0.38262 | 1.53 | 2.82% |
| 1000 | u at the cavity centre | -0.05879 | -0.06073 | -0.06171 | 0.98 | 2.03% |
| 1000 | lowest v on the horizontal centreline | -0.44915 | -0.50029 | -0.51982 | 1.39 | 2.90% |
| 1000 | stream function at the vortex centre | -0.10247 | -0.11361 | -0.11752 | 1.51 | 2.24% |

## Time step and tolerance, Re = 100, 64 × 64

| Quantity | Standard run | Half the time step | Tolerance 1e-8 |
| --- | --- | --- | --- |
| lowest u on the vertical centreline | -0.212810 | -0.212810 | -0.212811 |
| u at the cavity centre | -0.207857 | -0.207857 | -0.207857 |
| lowest v on the horizontal centreline | -0.252988 | -0.252987 | -0.252989 |
| stream function at the vortex centre | -0.103207 | -0.103207 | -0.103207 |
