# Wind tunnel results

Written by `python -m benchmarks.tunnel_report`. Each cell shows the FluxCore
value, then the published value in brackets. Coefficients use the body length
and the oncoming speed. The tunnel walls are 30 body lengths away on each side.

| Body | Re | Angle | Cells | Flow time | Drag | Lift | Lift swing | Strouhal |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cylinder | 20 | 0° | 16 | 25 | 2.124 (2.05 to 2.23) | -0.001 (–) | 0.001 (–) | none (–) |
| Cylinder | 20 | 0° | 24 | 25 | 2.108 (2.05 to 2.23) | -0.001 (–) | 0.001 (–) | none (–) |
| Cylinder | 40 | 0° | 16 | 40 | 1.576 (1.52 to 1.66) | 0.001 (–) | 0.012 (–) | none (–) |
| Cylinder | 40 | 0° | 32 | 40 | 1.564 (1.52 to 1.66) | 0.001 (–) | 0.011 (–) | none (–) |
| Cylinder | 100 | 0° | 24 | 110 | 1.360 (1.35) | 0.000 (–) | 0.322 (0.339) | 0.164 (0.164) |
| Cylinder | 100 | 0° | 32 | 110 | 1.366 (1.35) | 0.000 (–) | 0.336 (0.339) | 0.164 (0.164) |
| NACA 0012 | 1000 | 0° | 32 | 20 | 0.127 (0.119) | -0.001 (–) | 0.000 (–) | none (–) |
| NACA 0012 | 1000 | 0° | 64 | 20 | 0.123 (0.119) | -0.001 (–) | 0.000 (–) | none (–) |
| NACA 0012 | 2000 | 0° | 64 | 15 | 0.087 (0.084) | -0.002 (–) | 0.000 (–) | none (–) |
| NACA 0012 | 5000 | 0° | 64 | 15 | 0.059 (0.052 to 0.054) | 0.002 (–) | 0.000 (–) | none (–) |
| NACA 0012 | 10000 | 0° | 64 | 15 | 0.047 (0.037 to 0.04) | 0.000 (–) | 0.002 (–) | none (–) |
| NACA 0012 | 10000 | 0° | 96 | 12 | 0.041 (0.037 to 0.04) | -0.002 (–) | 0.000 (–) | none (–) |
| NACA 0012 | 1000 | 10° | 32 | 60 | 0.166 (0.165 to 0.1694) | 0.500 (0.4152 to 0.4367) | 0.000 (–) | none (0.861 to 0.875) |
| NACA 0012 | 1000 | 10° | 48 | 70 | 0.162 (0.165 to 0.1694) | 0.471 (0.4152 to 0.4367) | 0.009 (–) | none (0.861 to 0.875) |
| NACA 0012 | 1000 | 10° | 64 | 70 | 0.164 (0.165 to 0.1694) | 0.464 (0.4152 to 0.4367) | 0.011 (–) | 0.840 (0.861 to 0.875) |

## Sources

- Cylinder, Re 20, 0°: four computations gathered by Kolahdouz et al., arXiv:1812.06840, table 1
- Cylinder, Re 40, 0°: four computations gathered by Kolahdouz et al., arXiv:1812.06840, table 1
- Cylinder, Re 100, 0°: Liu, Zheng and Sung (1998), quoted by Kolahdouz et al., arXiv:1812.06840, table 2
- NACA 0012, Re 1000, 0°: Di Ilio et al. (2018) and XFOIL, arXiv:2006.10487, table 1
- NACA 0012, Re 2000, 0°: Di Ilio et al. (2018) and XFOIL, arXiv:2006.10487, table 1
- NACA 0012, Re 5000, 0°: Di Ilio et al. (2018) and XFOIL, arXiv:2006.10487, table 1
- NACA 0012, Re 10000, 0°: Di Ilio et al. (2018) and XFOIL, arXiv:2006.10487, table 1
- NACA 0012, Re 1000, 10°: five computations gathered in arXiv:2507.23564, table 3
