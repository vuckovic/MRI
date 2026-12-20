<#
.SYNOPSIS
  Mesh and PML convergence checks for MRI-1 (acceptance criterion: changes below 0.5 dB).
  Solves case 1 four more times with one setting changed each time. Outputs go to
  results\case1_23.6MHz_<tag>*.  About 5 to 15 min per run; the fine mesh needs the most memory.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\run_convergence.ps1
  powershell -ExecutionPolicy Bypass -File .\run_convergence.ps1 -Only meshfine
#>
param(
  [int]$Case = 1,
  [string]$Freqs = "23.6",
  [string[]]$Only = @()
)
$ErrorActionPreference = "Stop"
$runs = [ordered]@{
  "meshcoarse" = "h_air=lambda0/5;h_gtop=lambda0/n_g/4;h_conc=min(lambda0/n_c/5, min(t_wall,t_pit)/2)"
  "meshfine"   = "h_air=lambda0/7;h_gtop=lambda0/n_g/6;h_conc=min(lambda0/n_c/7, min(t_wall,t_pit)/2)"
  "pmlthick"   = "t_pml=9[m]"
  "domlarge"   = "L_dom=50[m]"
}
foreach ($name in $runs.Keys) {
  if ($Only.Count -gt 0 -and $Only -notcontains $name) { continue }
  Write-Host "`n===== $name : $($runs[$name])"
  & (Join-Path $PSScriptRoot "build_model.ps1") -Cases $Case -Solve -Freqs $Freqs -Overrides $runs[$name] -Tag "_$name"
}
Write-Host "`nAll convergence runs done. Results:"
Get-ChildItem (Join-Path $PSScriptRoot "results") -Filter "case$($Case)_*MHz_*_*line_*.csv" | ForEach-Object { Write-Host "  $($_.Name)" }
