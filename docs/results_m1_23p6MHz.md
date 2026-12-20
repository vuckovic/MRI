# M1 results: 23.6 MHz, cases 1 to 3 (1 A loop current)

Runs: 2026-12-20, COMSOL 6.4 on Dule's workstation, model commit d5d366d (PML fix).
Data: `results/m1_23p6MHz/`. Plots and full numbers: `results/m1_23p6MHz/report/`
(`python -m mri_fields.report results/m1_23p6MHz --freq-mhz 23.6`).

## Validation (ground and concrete replaced by air, against the analytic loop field)

| Line | Median difference | Worst point |
|---|---|---|
| x line, 1 m and 2 m | +0.1 dB | 0.6 dB |
| y line, 1 m and 2 m | +0.1 dB | 1.6 dB (beyond 30 m, axial direction) |

An earlier run without a working PML showed standing waves up to 13 dB; it was discarded.

## Decay exponents (power-law fit on 20 to 38 m)

| | Case 1 | Case 2 | Case 3 |
|---|---|---|---|
| x line (in loop plane), E and H | 1.37 to 1.39 | 1.34 to 1.37 | 1.35 to 1.37 |
| y line (loop axis), E and H | 1.93 to 2.03 | 1.99 to 2.11 | 1.99 to 2.10 |

## Effect of the pit (relative to case 1)

| | at 10 m | at 40 m | at 100 m (extrapolated) |
|---|---|---|---|
| Case 2, x line | -4.2 to -4.5 dB | -4.0 dB | -3.8 dB |
| Case 2, y line | -2.7 to -3.1 dB | -4.2 to -4.6 dB | -5.0 to -5.2 dB |
| Case 3 vs case 2 | within 0.4 dB everywhere | | |

## Extrapolated to 100 m, height 1 m (best estimate, range in brackets)

| | E, dB(uV/m) | H, dB(uA/m) |
|---|---|---|
| Case 1, x line | 80.5 (78.4 to 83.8) | 28.7 (24.8 to 31.8) |
| Case 2, x line | 76.7 (74.4 to 79.8) | 24.9 (20.5 to 27.8) |
| Case 3, x line | 76.8 (74.4 to 79.9) | 25.0 (21.0 to 27.9) |
| Case 1, y line | 55.9 (54.2 to 64.3) | 10.6 (9.2 to 19.2) |
| Case 2, y line | 50.8 (49.4 to 59.7) | 5.4 (4.8 to 14.8) |
| Case 3, y line | 50.6 (50.6 to 59.5) | 5.3 (5.3 to 14.6) |

Scale every dB value by +20 log10(I/1 A) for a real coil current I.

Note (MRI-2, 2026-12-20): the free-space reference of the MRI-1 square loop moved to
`results/m1_23p6MHz/reference_square_loop/`. To regenerate the MRI-1 report, pass
`--reference results/m1_23p6MHz/reference_square_loop` to `report.py`.
