param(
    [Parameter(Mandatory = $false)]
    [string]$TargetDir = "."
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Source = Join-Path $RepoRoot "device-3d"
$DestParent = Join-Path (Resolve-Path $TargetDir) ".agents\skills"
$Dest = Join-Path $DestParent "device-3d"

New-Item -ItemType Directory -Force -Path $DestParent | Out-Null
if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
Copy-Item -Recurse -Force $Source $Dest

Write-Host "Installed device-3d skill to: $Dest" -ForegroundColor Green
Write-Host "Verify with: py -3 -B `"$Dest\scripts\test_build.py`" -v"
