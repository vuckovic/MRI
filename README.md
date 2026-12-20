# MRI in the urban environment: EMC field simulation

COMSOL Multiphysics (RF Module) model of an MRI RF coil, represented as a circular loop
antenna carrying 1 A, inside a concrete room over lossy ground. The model computes |E| and
|H| along receiver lines up to 40 m from the room; a Python step extrapolates the result to
100 m. Current setup: milestone **MRI-2** (2026-12-20). The earlier MRI-1 setup (square loop,
MRI in a pit inside the room) is superseded; its code is in git history and its results are
in `results/m1_23p6MHz/`.

## Cases (MRI-2)

| Case | Description | `MRI_CASE` |
|---|---|---|
| 1 | Room on ground level: inner floor at z = 0, concrete walls, floor slab and ceiling slab | 1 |
| 2 | Whole room on level -1: ceiling slab flush with the ground, inner floor at -2.65 m, soil around | 2 |
| 3 | As case 2, with a crossed rebar grid (0.2 m, 15 mm bars) in all four walls, the floor and the ceiling | 3 |

Common to all cases:

- **Source:** a circular loop, 0.7 m diameter, 1 A, vertical, with its axis along the room's long side (the bore direction). Its centre is 1 m above the inner floor.
- **Room:** 6 x 3.6 x 2.4 m inside, with a 0.25 m concrete shell (εr 7, σ 0.05 S/m).
- **Ground:** εr 10, σ 0.01 S/m.
- **Frequency:** 23.6 MHz (0.55 T). 63.6 and 123.2 MHz are planned.
- **Receivers:** an x line along the loop axis and a y line in the loop plane, at 1 m and 2 m above ground, out to 40 m in 0.25 m steps.

| Case 1 | Case 2 | Case 3 |
|---|---|---|
| ![Case 1](docs/img/model_view_case1.png) | ![Case 2](docs/img/model_view_case2.png) | ![Case 3](docs/img/model_view_case3.png) |

## Findings at 23.6 MHz (per 1 A)

Full write-up: [docs/results_m2_23p6MHz.md](docs/results_m2_23p6MHz.md). Data, plots and
summary JSON: [results/m2_23p6MHz/](results/m2_23p6MHz/).

- **Validation:** with ground and concrete replaced by air, the model matches the exact free-space field of the same loop within 0.63 dB in the loop plane (median below 0.1 dB). Along the axis the worst point is 1.9 dB, at the far end of the line, where the field is weakest.
- **Convergence (case 1):** a 1.5x finer mesh changes the fields by at most 0.45 dB, a 9 m PML by 0.24 dB and a 50 m domain by 0.33 dB.
- **Decay with distance (20 to 38 m):** about r^-1.4 in the loop plane and about r^-2 along the axis, in all cases. Both are steeper than free space because of the lossy ground.
- **Room on level -1 (case 2):** about **5 dB** lower than case 1 in the loop plane, at all distances. Along the axis the drop grows from 5 dB near the room to 8 dB at 100 m.
- **Closed rebar cage (case 3):** a further 19 to 20 dB lower, so about **24 dB** below case 1 in the loop plane and **26 to 28 dB** along the axis. This is an upper bound: the bars are ideal conductors, bonded at every crossing, and the cage has no openings. In MRI-1 the same rebar in an *open* pit gave only 0.4 dB.

| Loop plane, 1 m height | 10 m | 40 m | 100 m (extrapolated) |
|---|---|---|---|
| Case 1, E / H | 101.5 dB(uV/m) / 49.4 dB(uA/m) | 84.9 / 33.2 | 73.9 / 21.9 |
| Case 2, E / H | 96.6 / 44.1 | 80.1 / 28.5 | 69.1 / 17.2 |
| Case 3, E / H | 77.2 / 24.7 | 60.6 / 8.9 | 49.6 / -2.3 |

![All cases, loop plane, 1 m](results/m2_23p6MHz/report/23.6MHz_yline_h1m.png)
![All cases, loop axis, 1 m](results/m2_23p6MHz/report/23.6MHz_xline_h1m.png)

### EU regulation notes (not blocking)

Details: [docs/emc_regulatory.md](docs/emc_regulatory.md).

- **Emission:** at 23.6 MHz the CISPR 11 / EN 55011 Group 2 limits are magnetic-field limits, measured in situ at 30 m. At 30 m from the wall the field is 35.8, 30.9 and 11.5 dB(uA/m) per 1 A for cases 1, 2 and 3. Add 20 log10(I/1 A) for the real coil current. Class B applies near dwellings.
- **Exposure:** next to the building, the 1999/519/EC public reference levels (28 V/m, 0.073 A/m) are reached at a coil current of about 28 A (case 1), 64 A (case 2) and 570 A (case 3), as 6-minute rms values.
- **No RF shield:** none of the cases is a compliant MR installation. The rebar cage is not an EN 50147-1 shield; EN 60601-2-33 sites need a Faraday cage (typically 80 to 100 dB).

### Open items

- A convergence check of the rebar mesh in case 3 (`-Overrides "h_rebar=2*w_rebar"`).
- 63.6 and 123.2 MHz, which need a larger machine or a hybrid method.
- Optionally, a realistic cage (lossy tied joints, a door opening) to bracket the 20 dB.

## Layout

```
comsol/parameters.txt      all model parameters (loaded by COMSOL and by Python)
comsol/MriLoopModel.java   builds, meshes, solves and exports the COMSOL model
analysis/mri_fields/       Python: free-space reference, extrapolation to 100 m, model views
analysis/tests/            pytest suite
docs/model_spec.md         geometry, materials, mesh, assumptions, open questions
docs/emc_regulatory.md     EU EMC / exposure regulation notes for this study
docs/img/                  model views (@Jaekel's request)
docs/results_m2_23p6MHz.md MRI-2 results write-up (results_m1_* = superseded MRI-1)
results/                   COMSOL exports and extrapolation outputs
```

## Run the COMSOL model (COMSOL 6.x + RF Module)

Quick start on Windows: `powershell -ExecutionPolicy Bypass -File .\build_model.ps1 -Cases 3 -Open`. Step-by-step instructions: [docs/RUNNING.md](docs/RUNNING.md). Beginner guide for Windows + VS Code + COMSOL 6.4: [docs/WINDOWS_SETUP.md](docs/WINDOWS_SETUP.md).

```bash
cd comsol
comsolcompile MriLoopModel.java
# from the repository root:
MRI_ROOT=$PWD MRI_CASE=1 MRI_FREQS=23.6 comsolbatch -inputfile comsol/MriLoopModel.class
MRI_ROOT=$PWD MRI_CASE=2 comsolbatch -inputfile comsol/MriLoopModel.class
MRI_ROOT=$PWD MRI_CASE=3 comsolbatch -inputfile comsol/MriLoopModel.class
# build and save only, to inspect in the GUI before solving:
MRI_ROOT=$PWD MRI_CASE=3 MRI_SOLVE=0 comsolbatch -inputfile comsol/MriLoopModel.class
# validation: ground and concrete replaced by air, compare with the analytic reference
MRI_ROOT=$PWD MRI_CASE=1 MRI_VALIDATION=1 comsolbatch -inputfile comsol/MriLoopModel.class
```

On Windows set the variables with `set MRI_CASE=1` first. The .mph file is saved next to the
exports, so the model can also be opened and edited in the COMSOL GUI.

Outputs: `results/case<N>_<f>MHz_{xline,yline}_h{1,2}m.csv` (columns x, y, z, |E|, |H|,
|Ex|, |Ey|, |Ez|, |Hx|, |Hy|, |Hz|; 1 A loop current; 0.25 m spacing).

## Extrapolate to 100 m

```bash
pip install numpy matplotlib pytest
PYTHONPATH=analysis python -m mri_fields.extrapolate results/case1_23.6MHz_*line_h*m.csv \
    --freq-mhz 23.6 --outdir results/extrap
```

For every line and quantity this writes a CSV (40 to 100 m), a JSON summary and a log-log
plot with three estimates: a power-law fit (best estimate), a power-law x exponential fit
(ground-wave loss) and a 1/r upper bound anchored at 40 m. The fit window is 20 to 40 m.
See `docs/model_spec.md` section 6 for the reasoning.

## Validate

```bash
PYTHONPATH=analysis python -m pytest analysis/tests
PYTHONPATH=analysis python -m mri_fields.reference --case 1 --outdir results/reference
```

`results/reference/` holds the analytic free-space fields of the same loop on the same
receiver lines; a COMSOL run with `MRI_VALIDATION=1` must reproduce them (target < 1 dB).
