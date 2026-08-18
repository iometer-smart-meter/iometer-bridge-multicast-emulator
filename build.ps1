<#
.SYNOPSIS
    Builds a standalone Windows executable for the IOmeter multicast emulator.

.DESCRIPTION
    Optional build step for maintainers/distributors. Requires uv
    (https://github.com/astral-sh/uv). Produces dist\iometer-emulator.exe,
    a single-file console executable with no Python installation required
    to run it.
#>

$ErrorActionPreference = "Stop"

$repoRoot = $PSScriptRoot
Set-Location $repoRoot

foreach ($path in @("build", "dist", "iometer-emulator.spec")) {
    if (Test-Path $path) {
        Remove-Item -Recurse -Force $path
    }
}

uv run --group build pyinstaller `
    --onefile `
    --console `
    --name iometer-emulator `
    --paths src `
    scripts/pyinstaller_entry.py

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

Write-Host ""
Write-Host "Build complete: $repoRoot\dist\iometer-emulator.exe"
