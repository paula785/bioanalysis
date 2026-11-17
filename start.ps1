# GenomeLens v3.1 - PowerShell Launcher
$Host.UI.RawUI.WindowTitle = "GenomeLens v3.1 - Local Research Studio"
Set-Location -Path $PSScriptRoot

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host " Starting GenomeLens v3.1 (Local API, React Interface & Available Models)..." -ForegroundColor Green
Write-Host "==============================================================================" -ForegroundColor Cyan

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$runScript = Join-Path $PSScriptRoot "run.py"

if (Test-Path $venvPython) {
    & $venvPython $runScript
} else {
    Write-Host "[.venv not found, falling back to system python...]" -ForegroundColor Yellow
    python $runScript
}
