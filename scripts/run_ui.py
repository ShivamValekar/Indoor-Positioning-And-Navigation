"""scripts/run_ui.py

Launch the live window.   python scripts/run_ui.py [--record] [--tk]
Uses pygame if it is installed, otherwise the built-in Tk window automatically.

WHAT IT DOES
  Opens the live window (pygame if installed, otherwise the built-in tkinter window).

HOW IT CONNECTS TO THE REST
  - Starts: server/ui/app.py or server/ui/app_tk.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import argparse

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true", help="also save raw readings to the DB")
    ap.add_argument("--tk", action="store_true", help="force the built-in Tk window")
    a = ap.parse_args()
    use_tk = a.tk
    if not use_tk:
        try:
            import pygame  # noqa: F401
        except ImportError:
            print("pygame is not installed -> using the built-in Tk window instead.")
            use_tk = True
    try:
        if use_tk:
            from server.ui.app_tk import run
        else:
            from server.ui.app import run
    except ImportError as e:
        sys.exit(f"Could not open a window ({e}).\nTry:  python -m pip install pygame-ce\nOr see the text-only mode:  python scripts/run_live.py --every 10")
    run(record=a.record)