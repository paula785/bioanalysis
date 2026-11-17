@echo off
title GenomeLens v3.1 - Local Research Studio
cd /d "%~dp0"

echo ==============================================================================
echo  Starting GenomeLens v3.1 (Local API, React Interface & Available Models)...
echo ==============================================================================

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0run.py"
) else (
    echo [.venv not found in current folder, falling back to system python...]
    python "%~dp0run.py"
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Application exited with error code %ERRORLEVEL%.
    pause
)
