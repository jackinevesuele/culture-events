@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0"
set "CULTURE_PYTHON_VERSION="
for %%V in (3.12 3.13 3.14 3.11 3.10) do (
    py -%%V -c "import sys" >nul 2>nul
    if not errorlevel 1 if not defined CULTURE_PYTHON_VERSION set "CULTURE_PYTHON_VERSION=%%V"
)
if defined CULTURE_PYTHON_VERSION (
    py -%CULTURE_PYTHON_VERSION% start_demo.py %*
) else (
    python start_demo.py %*
)
if errorlevel 1 (
    echo.
    echo Startup failed. See the error above. Python 3.10+ and Internet are required on first run.
    pause
)
endlocal
