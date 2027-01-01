"""scripts/run_simulation_demo.py

One command to try the whole simulation (no hardware needed).
    python scripts/run_simulation_demo.py          # survey + accuracy test, prints results
    python scripts/run_simulation_demo.py --ui     # same, then opens the live window
    python scripts/run_simulation_demo.py --full   # also re-runs the 6 poster experiments (about 5 minutes)

WHAT IT DOES
  One command that tries the whole simulation: auto survey, accuracy test, optionally all experiments (--full) and the live window (--ui).

HOW IT CONNECTS TO THE REST
  - Calls: run_survey.py, evaluate.py, poster_experiments.py, run_ui.py
  - Started by: run_windows.bat / run_mac_linux.sh
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    print("\n>>", "python", *args, flush=True)
    r = subprocess.run([sys.executable, *args], cwd=ROOT)
    if r.returncode:
        sys.exit(r.returncode)


if __name__ == "__main__":
    run("scripts/run_survey.py", "--auto-grid", "--clear")     # step 1: record fingerprints in the fake room
    run("scripts/evaluate.py", "--seed", "4")                   # step 2: measure accuracy on the 5 test spots
    if "--full" in sys.argv:
        run("scripts/poster_experiments.py")                    # step 3 (optional): all six experiments
    if "--ui" in sys.argv:
        print("\nOpening the window. Left-click = set destination, right-click = move the fake tag, Q = quit.")
        run("scripts/run_ui.py")