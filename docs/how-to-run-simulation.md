# Running the simulation on your PC

No hardware needed. Needs Python 3.10 or newer (3.12 is the safest choice) and internet for the first install only.

## Easiest way
1. Install Python 3.12 (64-bit) from https://www.python.org/downloads/ . On the first screen tick **"Add python.exe to PATH"**.
2. Unzip this folder somewhere simple (for example `C:\indoor-positioning`).
3. **Windows:** double-click `run_windows.bat`. **Mac/Linux:** `./run_mac_linux.sh`

The launcher picks a good Python, makes a private environment (`.venv`), installs the libraries, checks the setup,
records the fake survey, prints the accuracy and opens the live window. If the nicer pygame window cannot be
installed it automatically uses the built-in Tk window. You lose nothing.

## If something fails (read this once, it covers the usual problems)
| What you see | Why | Fix |
|---|---|---|
| `Failed to build 'pygame'` or `Getting requirements to build wheel` | Your Python is very new and pygame has no ready-made install for it | Already handled: the launcher now installs `pygame-ce` as optional and falls back to the Tk window. Run `run_windows.bat reset` |
| `No module named 'yaml'` (or numpy, scipy) | The install stopped half-way | `run_windows.bat reset` (deletes `.venv` and starts clean) |
| `Python was not found` | Not installed, or not on PATH | Reinstall Python 3.12 and tick "Add python.exe to PATH" |
| Window does not open | No window library | `python scripts/check_setup.py` tells you what is missing. Text-only mode always works: `python scripts/run_live.py --every 10` |
| `python` opens the Microsoft Store | Windows alias | Use `py -3.12` instead of `python`, or turn off "App execution aliases" for python |
| Still stuck | Anything else | Run `python scripts/check_setup.py` and read the `[FAIL]` lines |

To start completely fresh: delete the `.venv` folder (or run `run_windows.bat reset`) and run the launcher again.

## Doing it by hand (any system)
```
py -3.12 -m venv .venv                 (Mac/Linux: python3 -m venv .venv)
.venv\Scripts\activate                 (Mac/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
python -m pip install -r requirements-ui.txt        (optional; skip if it fails)
python scripts/check_setup.py          everything should say ok / READY
python -m pytest -q                    14 tests pass
python scripts/run_survey.py --auto-grid --clear    1. fake tag records 44 fingerprint spots
python scripts/evaluate.py                          2. accuracy on test spots G1-G5
python scripts/run_ui.py                            3. live window
python scripts/poster_experiments.py                4. all six experiments (about 5 min) -> data/poster/results.json
```
Window: left-click = destination, right-click = move the fake tag, C = clear trail, Q = quit.

## Change the simulation
* `config/settings.yaml`, `sim:` block: noise (`noise_db`), obstacle loss, lost readings, message rate.
* `config/anchors.yaml`: beacon positions. `config/map_room1.txt`: your own room (# = obstacle).
* One experiment only: `python scripts/poster_experiments.py noise` (others: base, wifi, anchors, spacing, nav).
* Repeatable: every script uses a fixed random seed (`--seed N` to change it), so reruns give identical numbers.

## Table 6.2 experiment (six methods on simulated walks)
```
python scripts/table62_experiment.py collect     about 3 minutes, resumable
python scripts/table62_experiment.py report      about 4 minutes; writes data/table62/ (table, CSV and the two plots)
```
