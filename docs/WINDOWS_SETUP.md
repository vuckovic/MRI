# Step by step on Windows: COMSOL 6.4 + VS Code

This guide assumes a clean COMSOL 6.4 installation in the default folder
`C:\Program Files\COMSOL\COMSOL64\Multiphysics` and VS Code. All commands go into the
VS Code terminal, which is **PowerShell** by default. Lines starting with `#` are comments.

## Shortcut: one script does steps 3 to 5

After steps 0 to 2, in the VS Code terminal inside the repository folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\build_model.ps1 -Cases 3 -Open
```

It finds COMSOL, compiles the model, builds case 3 without solving and opens the `.mph` file
in COMSOL. Without `-Cases` it builds all three cases; add `-Solve` to solve them, and
`-Validation -Solve -Cases 1` for the validation run. The repository can be in any folder.

## 0. Check the COMSOL licence (2 minutes)

Open COMSOL Multiphysics 6.4 > **Help** > **Licensed and Used Products**.
**RF Module** must be in the list; the model needs it.

Then allow the model script to read its settings and write its files (once):
**File** > **Preferences** > **Security** > under *Methods and Java Libraries* set

- **Allow access to system properties**: on
- **Allow changes to the runtime system**: on
- **File system access**: All files

and click **OK**. Without this, `comsolbatch` stops with
"Security preference ... does not allow the operation 'getenv...'".

## 1. Install what is missing (once)

You do **not** need to install Java: COMSOL brings its own Java runtime and compiler.

Open PowerShell (Start menu > "PowerShell") and run:

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
```

Then in VS Code: **Extensions** (Ctrl+Shift+X) > install **Python** (by Microsoft).
The Java extensions are not needed.

Close and reopen VS Code so it sees Git and Python.

## 2. Get the code

In VS Code: Ctrl+Shift+P > type **Git: Clone** > paste `https://github.com/vuckovic/MRI.git`
> choose a folder, for example `Documents` > **Open** when asked.

Open the terminal: **View** > **Terminal** (or Ctrl+`). It opens in the repository folder
(the prompt ends in `\MRI>`).

## 3. Tell this terminal where COMSOL is

Run this in every new terminal before using COMSOL commands:

```powershell
$env:Path = "C:\Program Files\COMSOL\COMSOL64\Multiphysics\bin\win64;" + $env:Path
$env:MRI_ROOT = (Get-Location).Path
Get-Command comsolbatch   # should print a path; if it says "not recognized", the folder above is different on your PC
```

If COMSOL is installed somewhere else, find `comsolbatch.exe` in File Explorer and use its folder.

## 4. Compile the model (once, and again after every code update)

```powershell
cd comsol
comsolcompile MriLoopModel.java
cd ..
```

Success = no error text, and a new file `comsol\MriLoopModel.class`.

## 5. Build case 3 without solving, and look at it

```powershell
$env:MRI_CASE = "3"
$env:MRI_SOLVE = "0"
$env:MRI_VALIDATION = "0"
comsolbatch -inputfile comsol\MriLoopModel.class -batchlog results\build_case3.log
```

This takes a few minutes and creates `results\case3_23.6MHz.mph`. Open it in COMSOL
(double-click) and check:

- **Geometry**: the room (on the ground in case 1, below ground in cases 2 and 3) and, in case 3, the rebar cage; the circular loop as red edges inside the room.
- **Definitions** > **PML domains**: the outer shell is selected.
- **Materials**: air, ground, concrete.
- **Mesh 1** > right-click > **Statistics**: note the number of elements. Roughly 1 GB of RAM
  per 20 000 to 30 000 second-order elements; tell me the number if it is above 1 million.

If `comsolbatch` stops with an error, send me the last 30 lines of `results\build_case3.log`
(or of the terminal). The model was written without access to COMSOL, so a small API fix on
the first run is possible.

## 6. Solve: validation first, then the three cases

Each solve takes roughly 1 to 3 hours (estimate). You can leave them running in one go:

```powershell
$env:MRI_SOLVE = "1"

# validation: ground and concrete replaced by air
$env:MRI_VALIDATION = "1"; $env:MRI_CASE = "1"
comsolbatch -inputfile comsol\MriLoopModel.class -batchlog results\run_validation.log

# the three cases
$env:MRI_VALIDATION = "0"
foreach ($c in 1, 2, 3) {
  $env:MRI_CASE = "$c"
  comsolbatch -inputfile comsol\MriLoopModel.class -batchlog "results\run_case$c.log"
}
```

Each run writes a `.mph` file and eight `.csv` files into `results\`, for example
`results\case1_23.6MHz_xline_h1m.csv`.

Alternative without batch: run `comsol` in the same terminal (after step 3 and the
`$env:` lines), then in the Desktop **File** > **Open** > file type **Compiled Model File for
Java (*.class)** > `comsol\MriLoopModel.class`. The Desktop is busy until it finishes.

## 7. Python check and extrapolation to 100 m

```powershell
py -m pip install numpy matplotlib pytest
$env:PYTHONPATH = "analysis"
py -m pytest analysis\tests            # should say "5 passed"
py -m mri_fields.extrapolate "results\case1_23.6MHz_*line_h*m.csv" --freq-mhz 23.6 --outdir results\extrap
```

Repeat the last line with `case2` and `case3`. Plots (`.png`) and tables appear in
`results\extrap\`.

## 8. Send the results back

Easiest: select all `results\*.csv` and `results\*.log` files and upload them in the project
chat. Or with Git (the `.mph` files are skipped automatically, they are too large):

```powershell
git checkout -b results-23p6MHz
git add results
git commit -m "COMSOL results 23.6 MHz, cases 1-3 and validation"
git push -u origin results-23p6MHz
```

## Common problems

| Message | Fix |
|---|---|
| `comsolbatch : The term ... is not recognized` | Step 3 was not run in this terminal, or the COMSOL folder differs. |
| `cannot be loaded because running scripts is disabled` | Not needed for these commands; if it appears, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| Error mentioning `parameters.txt` | `$env:MRI_ROOT` is not the repository folder; rerun step 3 from the `MRI` folder. |
| Out of memory | Close other programs; tell me the element count from step 5 and I will coarsen the mesh. |
| `py` not found | Reopen VS Code after installing Python, or use `python` instead of `py`. |
