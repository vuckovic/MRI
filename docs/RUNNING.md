# How to run the M1 model on your COMSOL

Requirements: COMSOL Multiphysics 6.x with the RF Module, about 32 GB RAM for one case at
23.6 MHz, Python 3.10+ with numpy and matplotlib for the extrapolation.

Windows + VS Code beginners: follow [WINDOWS_SETUP.md](WINDOWS_SETUP.md) instead.

## 1. Get the code

```bash
git clone https://github.com/vuckovic/mri.git
cd mri
```

## 2. Recommended first step: build without solving and look at the model

Windows (cmd, from the repository root; adjust the COMSOL path to your version):

```bat
set PATH=C:\Program Files\COMSOL\COMSOL64\Multiphysics\bin\win64;%PATH%
cd comsol
comsolcompile MriLoopModel.java
cd ..
set MRI_ROOT=%CD%
set MRI_CASE=3
set MRI_SOLVE=0
comsolbatch -inputfile comsol\MriLoopModel.class
```

Linux / macOS:

```bash
cd comsol && comsolcompile MriLoopModel.java && cd ..
MRI_ROOT=$PWD MRI_CASE=3 MRI_SOLVE=0 comsolbatch -inputfile comsol/MriLoopModel.class
```

This writes `results/case3_23.6MHz.mph` with geometry and mesh but no solution. Open it in
the GUI and check: the loop (red edges) in the pit, the rebar grid, the PML domains (selection
"PML domains"), the materials, and the mesh statistics (element count tells the memory need).
Case 3 is the most complex, so if it builds, cases 1 and 2 will too.

If `comsolbatch` stops with an error, it prints the Java line number. The calls most likely to
differ between COMSOL versions are marked below; send me the message and I will fix it.

| What | Where in MriLoopModel.java |
|---|---|
| Edge current property name `I0` | `ec.set("I0", "I_loop")` |
| PEC on edges for rebar | `emw.create("pecRebar", "PerfectElectricConductor", 1)` |
| Cumulative selection names `geom1_csel..._dom/_edg` | material and mesh selections |
| Cut Point 3D coordinate lists | `cutPoints`, `cutPointsY` |

## 3. Solve

Order: validation first, then case 1, 2, 3 (each about 1 to 3 h on a workstation; estimate).

```bat
set MRI_SOLVE=1
set MRI_VALIDATION=1 & set MRI_CASE=1 & comsolbatch -inputfile comsol\MriLoopModel.class
set MRI_VALIDATION=0
set MRI_CASE=1 & comsolbatch -inputfile comsol\MriLoopModel.class
set MRI_CASE=2 & comsolbatch -inputfile comsol\MriLoopModel.class
set MRI_CASE=3 & comsolbatch -inputfile comsol\MriLoopModel.class
```

Each run saves `results/case<N>_23.6MHz[_val].mph` and eight CSV files
`results/case<N>_23.6MHz[_val]_{xline,yline}_h{1,2}m.csv`.

Alternative without batch: build with `MRI_SOLVE=0`, open the .mph in the GUI, right-click
Study 1 > Compute, then run the Data exports under Results > Export (create them by hand
if needed; the receiver coordinates are in section 5).

## 4. Extrapolate to 100 m

```bash
pip install numpy matplotlib
PYTHONPATH=analysis python -m mri_fields.extrapolate results/case1_23.6MHz_*line_h*m.csv --freq-mhz 23.6 --outdir results/extrap
```

(Windows: `set PYTHONPATH=analysis` first.) Repeat for case 2 and 3.

## 5. Send results back

Commit the CSV files from `results/` (not the .mph files, they are git-ignored and large) to a
branch, or upload them in the project chat. I will run the validation comparison, the
extrapolation and the case-to-case ratios, and write them up in Confluence.

## 6. Mesh and PML convergence checks (MRI-1 acceptance criterion 2)

Case 1 is solved four more times, with one setting changed each time. Each run writes its own
files (`results\case1_23.6MHz_<name>_*.csv`, `.log`, `.mph`), so the baseline stays untouched.

| Run | Change | Expected size |
|---|---|---|
| meshcoarse | air mesh lambda/5 instead of lambda/6 (ground and concrete coarser too) | about 7 M DOF |
| meshfine | air mesh lambda/7 (ground and concrete finer too) | about 18 M DOF, about 80 to 100 GB RAM |
| pmlthick | PML 9 m instead of 6 m | about 13 M DOF |
| domlarge | PML starts at 50 m instead of 45 m | about 14 M DOF |

```powershell
cd D:\Users\vuckovic\Documents\COMSOL\MRI_Project\MRI
git pull
powershell -ExecutionPolicy Bypass -File .\run_convergence.ps1
```

To run one of them only: `.\run_convergence.ps1 -Only meshfine`. If the fine mesh runs out of memory,
run `.\build_model.ps1 -Cases 1 -Solve -Overrides "h_air=lambda0/6.5" -Tag "_meshfine"` instead.
Any parameter can be overridden the same way (`-Overrides "name=expr;name=expr" -Tag "_name"`).

Evaluate (or push the CSVs and logs and I do it):

```powershell
cd analysis
python -m mri_fields.convergence --baseline ..\results\m1_23p6MHz --variants ..\results --case 1 --outdir ..\results\m1_23p6MHz\convergence
```

Pass: every variant within 0.5 dB of the baseline between 5 and 40 m.

## Parameters (comsol/parameters.txt)

All confirmed by Dule on 2026-12-18 unless noted. Change values there, not in the Java file.

| Name | Value | Meaning |
|---|---|---|
| f0 | 23.6 MHz | Frequency (set per run by MRI_FREQS) |
| I_loop | 1 A | Loop current |
| a_loop | 1 m | Square loop side |
| h_loop | 1 m | Loop centre above the floor the MRI stands on |
| room_x, room_y, room_z | 6, 3.6, 2.4 m | Room inner size (@Jaekel) |
| t_wall | 0.25 m | Room wall, floor, roof thickness |
| pit_x, pit_y | 3, 2 m | Pit inner size (cases 2, 3) |
| d_pit | 1 m | Pit floor depth below ground; loop centre is then at ground level |
| t_pit | 0.25 m | Pit lining thickness |
| s_rebar | 0.2 m | Rebar grid spacing, one layer at mid-thickness (case 3) |
| eps_g, sig_g | 10, 0.01 S/m | Ground |
| eps_c, sig_c | 7, 0.05 S/m | Concrete |
| x_rx0, y_rx0 | 3, 1.8 m | Start of receiver lines (@Jaekel) |
| h_rx1, h_rx2 | 1, 2 m | Receiver heights |
| dx_rx, r_max | 0.25, 40 m | Receiver step and last distance |
| L_dom, H_air, D_g | 45, 12, 8 m | Physical domain (half-extent, air height, ground depth) |
| D_gtop | 2 m | Finely meshed top ground layer |
| t_pml | 6 m | PML thickness |

Case switches (`pit_on`, `rebar_on`) are set by MRI_CASE; do not edit them.
