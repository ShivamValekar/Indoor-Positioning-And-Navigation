<<<<<<< HEAD
# Indoor Positioning and Navigation (BLE + Wi-Fi signal strength)

GPS does not work well indoors. This project finds where a small tag is inside a room, shows it on a map and guides the
person along a route around obstacles. It uses signal strength (RSSI) from fixed **BLE beacons** (custom ER-BLE-V9.0 board,
nRF52833) and from ordinary **Wi-Fi routers**. Everything runs on a laptop (Python). A built-in **simulator** lets you
run and test the whole system before any hardware is ready.

> All numbers in this README come from **simulation**. Hardware validation is still pending.

## How it works

```
 TAG (nRF52833 / ESP32 / phone)  or  SIMULATOR
        |  one JSON message, 10 times per second          (server/schema.py, server/ingest/)
        v
 CLEAN     median filter removes spikes and fills gaps    (server/preprocess/smoothing.py)
        v
 LOCATE    KNN fingerprint matching  (main method)        (server/positioning/knn.py)
           trilateration             (comparison)         (server/positioning/trilateration.py)
        v
 VERIFY    Wi-Fi / RF cross-check, position smoothing     (server/positioning/fusion.py)
        v
 NAVIGATE  A* route around obstacles on the room map      (server/navigation/)
        v
 SHOW      live window + SQLite database                  (server/ui/, server/storage/db.py)
```
Every kind of tag sends the **same message format**, so swapping the tag does not change the rest of the system.

## Quick start (no hardware needed)

1. Install **Python 3.12** (64-bit) from https://www.python.org/downloads/. On Windows tick "Add python.exe to PATH".
2. Download/clone this repository.
3. **Windows:** double-click `run_windows.bat`  |  **Mac/Linux:** `./run_mac_linux.sh`

The launcher creates a private `.venv`, installs the libraries, checks the setup, records a simulated fingerprint survey,
prints the accuracy and opens the live window (left-click = destination, right-click = move the fake tag, `C` = clear trail, `Q` = quit).

### Manual setup (any system)
```
python -m venv .venv
.venv\Scripts\activate                       # Mac/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-ui.txt # optional nicer window; skip if it fails (a built-in Tk window is used instead)
python scripts/check_setup.py                # should end with READY
python -m pytest -q                          # all tests pass
```

## Running things

| Goal | Command |
|---|---|
| Whole simulation in one go | `python scripts/run_simulation_demo.py --ui` |
| Record fingerprints (simulated room, automatic) | `python scripts/run_survey.py --auto-grid --clear` |
| Record fingerprints (real: type your x y, stand still) | `python scripts/run_survey.py` |
| Measure accuracy on known spots | `python scripts/evaluate.py` |
| Live window | `python scripts/run_ui.py` |
| Text-only live positions / record / replay | `python scripts/run_live.py --every 10`  (`--record`, `--replay ID`, `--list-sessions`) |
| Six poster experiments (about 5 min) | `python scripts/poster_experiments.py` (stages: base, wifi, noise, anchors, spacing, nav) |
| Table 6.2 experiment (about 7 min) | `python scripts/table62_experiment.py collect` then `... report` |
| Check this PC is ready | `python scripts/check_setup.py` |

Every script uses fixed random seeds, so repeating a run gives the same numbers (`--seed N` to change).

### Troubleshooting
| Problem | Fix |
|---|---|
| `Failed to build 'pygame'` | Your Python is too new for pygame. It is optional now: `pygame-ce` or the Tk window is used. Run `run_windows.bat reset`. |
| `No module named 'yaml'` / numpy / scipy | Install stopped half-way: `run_windows.bat reset` |
| `python` opens the Microsoft Store | Use `py -3.12`, or install Python from python.org |
| No window opens | `python scripts/check_setup.py`; text mode always works: `python scripts/run_live.py --every 10` |

## Using real hardware
1. `config/anchors.yaml`: real beacon addresses (`mac`) and positions in metres (origin = top-left of the map).
2. `config/map_room1.txt`: redraw your room (`#` = obstacle, `.` = free floor, one character = `map.cell_size_m`).
3. Make the tag output the message below, one JSON per line over USB (or one per UDP packet to port 5005).
4. `config/settings.yaml`: set `source: serial` (and `serial.port`) or `source: udp`.
5. Record fingerprints with `python scripts/run_survey.py`, check with `evaluate.py`, then use `run_ui.py`.

```json
{"v":1,"tag_id":"tag01","source":"nrf52833","seq":1042,
 "ble":      [{"id":"AA:BB:CC:00:00:01","rssi":-67}],
 "wifi":     [{"bssid":"11:22:33:00:00:01","rssi":-55}],
 "rf_energy":[{"ch":1,"rssi":-80}]}
```
Details: `docs/data-format.md`. Firmware and phone app are not written yet (`firmware/`, `mobile/` hold the instructions).

## Project structure
Every `.py` file starts with a header that says **what it does** and **how it connects to the other files**.
(`config/map_room1.txt` and `data/ground_truth/points.csv` cannot hold comments, so they are described here.)

```
indoor-positioning/
|-- README.md                      this file
|-- run_windows.bat                one-click setup + run (Windows)
|-- run_mac_linux.sh               one-click setup + run (Mac/Linux)
|-- requirements.txt               required libraries (numpy, scipy, pyyaml, pyserial, pytest)
|-- requirements-ui.txt            optional pygame-ce window
|-- conftest.py                    lets the tests import the server package
|-- .gitignore                     files Git should skip (.venv, databases, caches)
|
|-- config/
|   |-- settings.yaml              control panel: source, noise, smoothing, KNN, survey settings
|   |-- anchors.yaml               beacon and Wi-Fi router positions
|   `-- map_room1.txt              the room drawn in text (# obstacle, . floor)
|
|-- server/                        the "brain" that runs on the laptop
|   |-- schema.py                  the one message format + validation
|   |-- models.py                  data containers (FingerprintPoint, Fix, Estimate)
|   |-- config.py                  loads config files into one Context
|   |-- pipeline.py                Engine: message in -> position out (runs every step)
|   |-- ingest/                    where messages come from
|   |   |-- __init__.py            make_source(): picks simulator / serial / udp
|   |   |-- simulator.py           fake tag with realistic signals
|   |   |-- serial_reader.py       real tag over USB
|   |   |-- udp_listener.py        phone / ESP32 over Wi-Fi
|   |   `-- replay.py              play back a recording
|   |-- preprocess/
|   |   |-- smoothing.py           median filter for signal strength (used)
|   |   `-- moving_average.py      alternative average filter (not wired in yet)
|   |-- positioning/
|   |   |-- path_loss.py           strength <-> distance formula
|   |   |-- knn.py                 fingerprint matching (main method)
|   |   |-- trilateration.py       distance-based position (comparison)
|   |   |-- fusion.py              Wi-Fi cross-check + position smoother
|   |   `-- ekf.py                 Kalman filter for walking tracks (used in Table 6.2)
|   |-- navigation/
|   |   |-- grid_map.py            text map -> grid
|   |   `-- astar.py               shortest route around obstacles
|   |-- survey/collector.py        records fingerprints
|   `-- storage/db.py
|   `-- ui/
|       |-- app.py                 live window (pygame)
|       `-- app_tk.py              live window (tkinter fallback)
|
|-- scripts/                       ready-to-run tools
|   |-- run_simulation_demo.py     whole simulation in one command
|   |-- run_survey.py              record fingerprints
|   |-- run_live.py                print / record / replay positions
|   |-- run_ui.py                  open the window
|   |-- evaluate.py                accuracy on known spots
|   |-- poster_experiments.py      six poster experiments
|   |-- table62_experiment.py      Table 6.2 experiment and plots
|   |-- init_db.py                 create/upgrade the database, list its tables
|   |-- export_data.py             database <-> CSV (fingerprints, recordings)
|   `-- check_setup.py             checks this PC is ready
|
|-- tests/                         automatic checks (20 tests)
|   |-- test_schema.py   test_navigation.py   test_end_to_end.py   test_ekf.py   test_storage_extras.py
|
|-- data/
|   |-- ground_truth/points.csv    known test spots G1-G5 for evaluate.py (label,x,y,floor)
|   |-- fingerprints/, recordings/ (generated, git-ignored)
|   |-- poster/results.json        numbers behind the poster (simulated)
|   `-- table62/                   Table 6.2 results and plots (simulated)
|
|-- docs/                          data-format.md, database.md, decisions.md, how-to-run-simulation.md
|   `-- architecture/              the 4 design diagrams (PDF) + the project report (docx)
|-- firmware/                      sample skeletons (not compiled here)
|   |-- nrf52833_anchor/           iBeacon advertiser (Zephyr)
|   |-- nrf52833_tag/              scanner + JSON line over USB (Zephyr)
|   `-- esp32_tag/                 BLE + Wi-Fi scanner (PlatformIO / Arduino)
`-- mobile/                        phone tag
    |-- udp_sender_demo.py         WORKING stand-in for the phone (tests the laptop side)
    `-- android/                   Kotlin app skeleton
```

### How the files connect (one run)
`run_survey.py` -> `ingest/` source (simulator or tag) -> `survey/collector.py` -> `storage/db.py` (fingerprints saved).
`run_ui.py` / `run_live.py` -> `ingest/` source -> `pipeline.Engine` (loads fingerprints from `storage/db.py`, uses
`smoothing`, `knn`, `trilateration`, `fusion`) -> `Estimate` -> window / printout / database. The window also calls
`navigation/astar.py` on the map from `navigation/grid_map.py`. All settings come from `config/` through `server/config.py`.

### How the database connects to everything
```
 survey/collector.py --save_fingerprint--> storage/db.py  <--load_fingerprints-- pipeline.Engine users (run_live, run_ui, evaluate)
 run_live.py / run_ui.py --record--------> readings + estimates tables --replay--> ingest/replay.py --> pipeline.Engine
 evaluate.py ---------------------------> evaluation_results table
 db.py  <-- table layout must equal --> storage/schema.sql   (tests/test_storage_extras.py checks this)
 future layout changes -----------------> storage/migrations/NNN_*.sql --> storage/migrate.py
 db <--> CSV copies                        storage/csv_store.py <-- scripts/export_data.py   (data/fingerprints, data/recordings)
```
Full table-by-table description: `docs/database.md`.

## Simulation results (simulated data)
Room 9 x 7 m, 2 obstacles, 4 BLE beacons, 3 Wi-Fi routers, 44 fingerprint spots. Headline: KNN fingerprinting 0.64 m vs
trilateration 1.68 m mean error at standing test spots (400 spots); 0.51 m with 6 beacons.

**Table 6.2: six methods on the same simulated walks** (30 test walks, 7,397 scored samples, walking at 1 m/s, 10 messages/s):

| Method | Mean error (m) | RMSE (m) | 90th percentile (m) |
|---|---|---|---|
| Trilateration (BLE only) | 2.10 | 2.29 | 3.36 |
| Trilateration (Wi-Fi only) | 6.51 | 6.68 | 8.32 |
| Trilateration (BLE + Wi-Fi) | 2.38 | 2.65 | 4.03 |
| KNN fingerprinting (BLE + Wi-Fi) | 0.57 | 0.65 | 0.98 |
| Trilateration + EKF | 2.18 | 2.36 | 3.38 |
| KNN + EKF | 0.57 | 0.65 | 0.99 |

Plots: `data/table62/fig_tracks_panels.png` and `fig_tracks_overlay.png`. Notes: the filter smooths each method's (x, y) fixes
and was tuned on 12 separate validation walks; trilateration assumes a path-loss exponent of 2.2 while the simulated room uses 2.7
(with 2.7, BLE-only trilateration improves from 2.10 m to 1.22 m on 8 walks); Wi-Fi gives large errors because its signal is
weakened by the obstacles; KNN is already smooth, so the filter adds nothing there.

## Publishing to GitHub
```
git clone https://github.com/ShivamValekar/indoor-positioning-and-navigation.git
# copy the contents of this folder into the clone (replace existing files), then:
cd indoor-positioning-and-navigation
git add .
git commit -m "Add simulation, EKF, Table 6.2 experiment, launchers and documentation"
git push
```

## Roadmap
Firmware for the beacon and tag, phone app, hardware trials with ER-BLE-V9.0, Angle-of-Arrival, Bluetooth 6.0 channel
sounding, multi-floor support, Kalman filter inside the live pipeline.
=======
