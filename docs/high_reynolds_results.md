# Cavity results at Re = 3200 and 5000

Written by `python -m benchmarks.high_reynolds`. Differences from Ghia, Ghia and
Shin (1982) are fractions of the lid speed. The u value at y = 0.4531 for Re = 3200
is a suspected misprint: the first number leaves it out, the number in brackets
keeps it. Runs stop when the velocity changes by less than 1e-6 per unit time.

| Re | Grid | Status | Flow time | Component | RMS difference | Largest difference | Vortex centre |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3200 | 64 × 64 | converged | 380 | u | 0.0401 | 0.0658 (0.7928) | 0.5196, 0.5429 |
| 3200 | 64 × 64 | converged | 380 | v | 0.0432 | 0.0644 | 0.5196, 0.5429 |
| 3200 | 128 × 128 | converged | 371 | u | 0.0116 | 0.0196 (0.7876) | 0.5180, 0.5408 |
| 3200 | 128 × 128 | converged | 371 | v | 0.0121 | 0.0225 | 0.5180, 0.5408 |
| 5000 | 64 × 64 | converged | 591 | u | 0.0596 | 0.1019 | 0.5165, 0.5397 |
| 5000 | 64 × 64 | converged | 591 | v | 0.0664 | 0.1117 | 0.5165, 0.5397 |
| 5000 | 128 × 128 | converged | 606 | u | 0.0141 | 0.0304 | 0.5154, 0.5364 |
| 5000 | 128 × 128 | converged | 606 | v | 0.0153 | 0.0265 | 0.5154, 0.5364 |
