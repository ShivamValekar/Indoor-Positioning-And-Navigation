"""scripts/check_setup.py

Checks that this PC is ready.   python scripts/check_setup.py
Exit code 0 = ready to run the simulation. Anything else prints exactly what to fix.

WHAT IT DOES
  Checks that this PC is ready (Python version, numpy, scipy, pyyaml, pyserial, a window library) and prints the exact fix for anything missing.

HOW IT CONNECTS TO THE REST
  - Called by: run_windows.bat / run_mac_linux.sh before running
  - Reads: requirements.txt / requirements-ui.txt (indirectly: names the packages to install)
"""

import importlib
import sys

ok = True
print(f"Python {sys.version.split()[0]}  ({sys.executable})")
if sys.version_info < (3, 10):
    print("  [FAIL] Python 3.10 or newer is needed. Install Python 3.12 from https://www.python.org/downloads/")
    ok = False
for module, package in (("numpy", "numpy"), ("scipy", "scipy"), ("yaml", "pyyaml"), ("serial", "pyserial")):
    try:
        importlib.import_module(module)
        print(f"  [ ok ] {package}")
    except ImportError:
        print(f"  [FAIL] {package} is missing  ->  python -m pip install {package}")
        ok = False
window = None
for module, label in (("pygame", "pygame / pygame-ce window"), ("tkinter", "built-in Tk window")):
    try:
        importlib.import_module(module)
        window = label
        break
    except ImportError:
        pass
if window:
    print(f"  [ ok ] live window available: {window}")
else:
    print("  [warn] no window library found. The simulation still runs, but only as text (scripts/run_live.py).")
    print("         Fix: python -m pip install pygame-ce   (or reinstall Python and keep 'tcl/tk' ticked)")
print("READY" if ok else "NOT READY - fix the [FAIL] lines above, then run again")
sys.exit(0 if ok else 1)