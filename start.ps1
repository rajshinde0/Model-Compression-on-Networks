# EDI project — session startup
# Usage:  .\start.ps1
# Opens Claude Code in this project with the venv active and the Keras-2 shim set.

$ErrorActionPreference = 'Stop'
Set-Location "G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI"

if (-not (Test-Path .\.venv\Scripts\Activate.ps1)) {
    Write-Host "venv missing at .\.venv — recreate with:  py -3.12 -m venv .venv" -ForegroundColor Red
    exit 1
}
. .\.venv\Scripts\Activate.ps1

# TFMOT needs Keras 2. Scripts set this themselves too, but belt and braces.
$env:TF_USE_LEGACY_KERAS = 1

Write-Host ""
Write-Host "  EDI project" -ForegroundColor Green
Write-Host "  venv active   : $(python --version 2>&1)" -ForegroundColor Gray
Write-Host "  TF_USE_LEGACY_KERAS = $env:TF_USE_LEGACY_KERAS" -ForegroundColor Gray
Write-Host "  CLAUDE.md will auto-load. Type 'begin' to start." -ForegroundColor Gray
Write-Host ""

claude
