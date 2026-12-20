# MRI in the urban environment: EMC field simulation

COMSOL Multiphysics (RF Module) model of an MRI RF coil, represented as a circular loop
antenna (0.7 m diameter, axis along the bore) carrying 1 A, inside a concrete room over lossy
ground. Current setup: milestone MRI-2 (2026-12-20). MRI-1 (square loop, MRI in a pit) is
kept in git history and `results/m1_23p6MHz/`. The model computes |E| and |H| along receiver lines up to 40 m; a Python step
extrapolates the result to 100 m.

| Case | Description | `MRI_CASE` |
|---|---|---|
| 1 | Room on ground level, concrete walls, floor and ceiling; loop centre 1 m above floor | 1 |
| 2 | Whole room on level -1: ceiling slab flush with the ground, inner floor at -2.65 m | 2 |
| 3 | As case 2, rebar grid (0.2 m) in all walls, the floor and the ceiling | 3 |

![Case 1](docs/img/model_view_case1.png)
![Case 3](docs/img/model_view_case3.png)

## Layout

```
comsol/parameters.txt      all model parameters (loaded by COMSOL and by Python)
comsol/MriLoopModel.java   builds, meshes, solves and exports the COMSOL model
analysis/mri_fields/       Python: free-space reference, extrapolation to 100 m, model views
analysis/tests/            pytest suite
docs/model_spec.md         geometry, materials, mesh, assumptions, open questions
docs/emc_regulatory.md     EU EMC / exposure regulation notes for this study
docs/img/                  model views (@Jaekel's request)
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
