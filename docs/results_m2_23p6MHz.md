# MRI-2 results at 23.6 MHz (cases 1 to 3, per 1 A)

Runs: 2026-12-20, COMSOL 6.4, Dule's workstation (i9-13900KF, 128 GB), model a22f691.
Data: `results/m2_23p6MHz/` (CSVs, logs), `report/` (plots, summary JSON), `convergence/`.

| Run | Tetrahedra | DOF | Peak memory | Solve time |
|---|---|---|---|---|
| Validation (air) | 0.61 M | 3.9 M | 19 GB | 2 min |
| Case 1 | 2.24 M | 14.3 M | 65 GB | 5 min |
| Case 2 | 2.23 M | 14.2 M | 65 GB | 5 min |
| Case 3 (full rebar mesh) | 3.84 M | 24.4 M | 101 GB | 8 min |

## Validation (ground and concrete replaced by air, against the exact 72-segment loop)

| Line | Median | 95th percentile | Worst |
|---|---|---|---|
| y line (loop plane), E and H, 1 and 2 m | +0.04 to +0.07 dB | 0.26 to 0.33 dB | 0.63 dB |
| x line (loop axis), H, 1 and 2 m | +0.03 to +0.13 dB | about 1.0 dB | 1.2 dB at 38 m |
| x line (loop axis), E, 2 m | +0.35 dB | 1.7 dB | 1.9 dB at 22 m |

In the loop plane the 1 dB criterion is met everywhere. On the loop axis the free-space field
is the weakest (a loop does not radiate along its axis; on the axis at loop height |E| is zero),
so small numerical errors show up most there. The same pattern was seen in MRI-1 (1.6 dB). Over
real ground the axis field is 10 to 20 dB stronger than in free space, so this error is relatively
much smaller in cases 1 to 3.

## Convergence (case 1, 5 to 40 m, limit 0.5 dB)

| Variant | Worst change | |
|---|---|---|
| Mesh x1.5 finer | 0.45 dB | pass |
| Mesh x1.25 coarser | 0.54 dB | just over (coarser than the production mesh, as expected) |
| PML 9 m instead of 6 m | 0.24 dB | pass |
| Domain 50 m instead of 45 m | 0.33 dB | pass |

The production mesh is within 0.45 dB of a 1.5x finer mesh: converged for case 1. The rebar mesh
of case 3 has not been convergence-checked yet (next step: case 3 with `h_rebar=2*w_rebar`).

## Decay exponents (power-law fit 20 to 38 m)

| | Case 1 | Case 2 | Case 3 |
|---|---|---|---|
| y line (loop plane) | 1.40 to 1.41 | 1.39 to 1.40 | 1.39 to 1.41 |
| x line (loop axis) | 1.92 to 2.05 | 2.02 to 2.15 | 1.96 to 2.14 |

## Effect of burying the room (case 2) and of the rebar cage (case 3), relative to case 1

| | 10 m | 40 m | 100 m (extrapolated) |
|---|---|---|---|
| Case 2, y line (loop plane) | -4.9 to -5.3 dB | -4.7 to -4.8 dB | -4.7 to -4.8 dB |
| Case 2, x line (loop axis) | -5.0 to -5.7 dB | -7.4 to -7.6 dB | -8.2 to -8.5 dB |
| Case 3, y line (loop plane) | -24.2 to -24.7 dB | -24.3 dB | -24.2 to -24.4 dB |
| Case 3, x line (loop axis) | -25.5 to -26.2 dB | -27.8 to -28.1 dB | -27.8 to -28.6 dB |

- Moving the whole room to level -1 lowers the field by about 5 dB in the loop plane at every
  distance and by 5 dB near to 8 dB far along the axis.
- The closed rebar cage (all six faces, 0.2 m grid, bars bonded at every crossing) adds about
  another 19 to 20 dB. Unlike the open MRI-1 pit (0.4 dB), a closed cage around the source acts as a
  coarse Faraday cage at 23.6 MHz (cell size about lambda/60).
- Caveat on case 3: the bars are PEC and perfectly bonded at every crossing and corner. Tied
  (not welded) rebar has contact resistance and gaps, doors, windows and ducts break the cage, so
  20 dB is an upper bound for a real building. The rebar mesh convergence is still open.

## Values at 100 m (extrapolated, height 1 m, best estimate with range)

| | E, dB(uV/m) | H, dB(uA/m) |
|---|---|---|
| Case 1, y line | 73.9 (72.3 to 77.3) | 21.9 (18.7 to 25.4) |
| Case 2, y line | 69.1 (67.2 to 72.5) | 17.2 (13.8 to 20.5) |
| Case 3, y line | 49.6 (48.3 to 53.0) | -2.3 (-6.0 to 1.0) |
| Case 1, x line | 49.2 (46.6 to 57.5) | 4.3 (3.2 to 13.2) |
| Case 2, x line | 40.9 (40.0 to 49.9) | -4.1 (-5.2 to 5.5) |
| Case 3, x line | 21.3 (15.9 to 29.9) | -24.3 (-34.2 to -14.7) |

## EMC context (height 1 m, distances from the outer wall; add 20 log10(I/1 A))

| | 3 m | 10 m | 30 m (CISPR 11 in situ) |
|---|---|---|---|
| Case 1, loop plane | H 57.0, E 109.5 | H 47.3, E 99.4 | H 35.8, E 87.8 |
| Case 2, loop plane | H 51.2, E 104.7 | H 42.2, E 94.5 | H 30.9, E 82.9 |
| Case 3, loop plane | H 31.5, E 85.3 | H 22.7, E 75.1 | H 11.5, E 63.5 |

Coil current at which the 1999/519/EC public reference level is reached 0.25 m outside the wall
(or, for cases 2 and 3, at 1 m above ground next to the buried room), loop plane:
case 1 about 28 A (H) / 32 A (E); case 2 about 90 A (H) / 64 A (E); case 3 about 950 A (H) / 570 A (E).
These are 6-minute rms values; compare with the real averaged coil current.

Flags (not blocking): CISPR 11 Group 2 limits at 23.6 MHz are H-field at 30 m; Class B if dwellings
are near. The rebar cage reduces the field by about 20 dB but is not a tested RF shield (EN 50147-1);
a compliant MR room still needs a dedicated Faraday cage (typically 80 to 100 dB).
