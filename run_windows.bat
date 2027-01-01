@echo off
REM run_windows.bat - WHAT IT DOES: one-click launcher. Finds a good Python, creates a private .venv, installs
REM requirements.txt (+ optional requirements-ui.txt), runs scripts\check_setup.py, then scripts\run_simulation_demo.py --ui.
REM HOW IT CONNECTS: calls scripts/check_setup.py and scripts/run_simulation_demo.py. Use `run_windows.bat reset` for a clean start.
setlocal
cd /d "%~dp0"
title Indoor Positioning - simulation
echo ============================================
echo  Indoor Positioning - simulation launcher
echo ============================================

if /i "%~1"=="reset" (
    echo Removing old .venv ...
    rmdir /s /q .venv
)

rem --- 1. find a Python (prefer 3.12 / 3.13 / 3.11 / 3.10: all libraries have ready-made installs for them)
set "PY="
for %%V in (3.12 3.13 3.11 3.10) do (
    if not defined PY (
        py -%%V --version >nul 2>nul && set "PY=py -%%V"
    )
)
if not defined PY (
    python --version >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo ERROR: Python was not found.
    echo Install Python 3.12 from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
    goto :fail
)
echo Using: %PY%

rem --- 2. private environment
if not exist ".venv\Scripts\python.exe" (
    echo Creating private environment .venv ...
    %PY% -m venv .venv
    if errorlevel 1 goto :fail
)
set "VPY=.venv\Scripts\python.exe"
"%VPY%" --version
"%VPY%" -m pip install --upgrade pip

rem --- 3. required packages (stop if this fails)
echo.
echo Installing required packages ...
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 goto :fail

rem --- 4. optional window package (never stops the script)
echo.
echo Installing optional window package ...
"%VPY%" -m pip install -r requirements-ui.txt
if errorlevel 1 echo [note] pygame-ce could not be installed. The built-in Tk window will be used instead.

rem --- 5. check and run
echo.
"%VPY%" scripts\check_setup.py
if errorlevel 1 goto :fail
"%VPY%" scripts\run_simulation_demo.py --ui
if errorlevel 1 goto :fail
goto :end

:fail
echo.
echo *** Something went wrong. Read the messages above, then see docs\how-to-run-simulation.md ***
echo     Tip: run  run_windows.bat reset  to start again from a clean environment.
pause
exit /b 1

:end
pause
