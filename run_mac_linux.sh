#!/bin/sh
# run_mac_linux.sh - same one-click launcher as run_windows.bat for Mac/Linux:
# creates .venv, installs requirements, runs scripts/check_setup.py then scripts/run_simulation_demo.py --ui.
cd "$(dirname "$0")" || exit 1
[ "$1" = "reset" ] && rm -rf .venv
PY=python3
for v in 3.12 3.13 3.11 3.10; do command -v python$v >/dev/null 2>&1 && { PY=python$v; break; }; done
[ -d .venv ] || $PY -m venv .venv || exit 1
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || { echo "Required packages failed to install"; exit 1; }
python -m pip install -r requirements-ui.txt || echo "[note] pygame-ce not installed; the Tk window will be used."
python scripts/check_setup.py || exit 1
python scripts/run_simulation_demo.py --ui
