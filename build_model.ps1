<#
.SYNOPSIS
  Compile the COMSOL model and build (optionally solve) cases 1-3. Works from any folder:
  all paths are taken relative to this script's location.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\build_model.ps1               # build cases 1,2,3 without solving
  powershell -ExecutionPolicy Bypass -File .\build_model.ps1 -Cases 3 -Open # build case 3 and open it in COMSOL
  powershell -ExecutionPolicy Bypass -File .\build_model.ps1 -Solve         # build and solve cases 1,2,3
  powershell -ExecutionPolicy Bypass -File .\build_model.ps1 -Validation -Solve
  powershell -ExecutionPolicy Bypass -File .\build_model.ps1 -Cases 1 -Solve -Overrides "h_air=lambda0/7" -Tag "_meshfine"
#>
param(
  [int[]]$Cases = @(1, 2, 3),
  [switch]$Solve,
  [switch]$Validation,
  [string]$Freqs = "23.6",
  [switch]$Open,
  [string]$Overrides = "",   # parameter overrides, "name=expr;name=expr"
  [string]$Tag = ""          # suffix for output names, e.g. "_meshfine"
)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

# --- find COMSOL ---------------------------------------------------------------
$cmd = Get-Command comsolbatch -ErrorAction SilentlyContinue
if ($cmd) {
  $bin = Split-Path $cmd.Source
} else {
  $bin = Get-ChildItem "C:\Program Files\COMSOL\COMSOL*\Multiphysics\bin\win64" -Directory -ErrorAction SilentlyContinue |
         Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $bin -or -not (Test-Path (Join-Path $bin "comsolbatch.exe"))) {
  throw "COMSOL not found. Add its bin\win64 folder to PATH, e.g. `$env:Path = 'C:\Program Files\COMSOL\COMSOL64\Multiphysics\bin\win64;' + `$env:Path"
}
Write-Host "COMSOL : $bin"
Write-Host "Project: $root"
# guard against an old copy of the code (MRI-1 had a square loop and a pit)
$paramFile = Join-Path $root "comsol\parameters.txt"
if (-not (Select-String -Path $paramFile -Pattern "^d_loop\s" -Quiet)) {
  throw "comsol\parameters.txt is not the MRI-2 version (no d_loop line). Get the current main branch first."
}
Write-Host "Model  : MRI-2 (circular loop, room on ground / level -1)"

$env:MRI_ROOT = $root
$env:MRI_FREQS = $Freqs
$env:MRI_SOLVE = $(if ($Solve) { "1" } else { "0" })
$env:MRI_VALIDATION = $(if ($Validation) { "1" } else { "0" })
# always set both, so values from an earlier run in the same window do not leak in
$env:MRI_OVERRIDES = $Overrides
$env:MRI_TAG = $Tag
if ($Overrides) { Write-Host "Overrides: $Overrides   Tag: $Tag" }
New-Item -ItemType Directory -Force -Path (Join-Path $root "results") | Out-Null

# --- compile ---------------------------------------------------------------------
$java = Join-Path $root "comsol\MriLoopModel.java"
$class = Join-Path $root "comsol\MriLoopModel.class"
Write-Host "`nCompiling $java"
& (Join-Path $bin "comsolcompile.exe") $java
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $class)) { throw "Compilation failed (see messages above)." }

# --- build / solve -------------------------------------------------------------------
foreach ($c in $Cases) {
  $env:MRI_CASE = "$c"
  $logName = "case$c" + $(if ($Validation) { "_val" } else { "" }) + $Tag   # not $tag: PowerShell names ignore case
  $log = Join-Path $root "results\$logName.log"
  Write-Host "`nCase $c  (solve=$($env:MRI_SOLVE), validation=$($env:MRI_VALIDATION))  log: $log"
  $first0 = $Freqs.Split(",")[0].Trim()
  $expected = Join-Path $root ("results\case{0}_{1}MHz{2}{3}.mph" -f $c, $first0, $(if ($Validation) { "_val" } else { "" }), $Tag)
  # remove the previous model first, so a failed build can never leave an old .mph behind
  if (Test-Path $expected) { Remove-Item $expected -Force }
  & (Join-Path $bin "comsolbatch.exe") -inputfile $class -batchlog $log
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path $expected)) {
    Write-Host "`n---- last 40 lines of $log ----"
    if (Test-Path $log) { Get-Content $log -Tail 40 } else { Write-Host "(no log file written)" }
    throw "COMSOL did not produce $expected. Send the lines above."
  }
}

$first = $Freqs.Split(",")[0].Trim()
Write-Host "`nDone. Models are in $(Join-Path $root 'results'):"
Get-ChildItem (Join-Path $root "results") -Filter "*.mph" | ForEach-Object { Write-Host "  $($_.Name)" }

if ($Open) {
  $suffix = $(if ($Validation) { "_val" } else { "" })
  $mph = Join-Path $root "results\case$($Cases[0])_$($first)MHz$suffix$Tag.mph"
  Write-Host "Opening $mph"
  # .mph files are associated with COMSOL by its installer
  Start-Process -FilePath $mph
}
