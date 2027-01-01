"""scripts/run_survey.py

Interactive / automatic fingerprint survey.
  python scripts/run_survey.py                 # walk to a spot, type its x y, tool records it
  python scripts/run_survey.py --auto-grid     # simulator only: surveys the whole room automatically

WHAT IT DOES
  Tool to record fingerprints: type 'I am at x y' and it records and saves. With --auto-grid the simulator surveys the whole room by itself.

HOW IT CONNECTS TO THE REST
  - Uses: ingest/ (make_source), survey/collector.py, storage/db.py, config.py
  - Output: fingerprints in data/ips.db (read later by pipeline.Engine)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import argparse
from server.config import load_context
from server.ingest import make_source
from server.storage.db import Database
from server.survey.collector import collect_fingerprint, survey_grid_sim


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", help="sim | serial | udp (default: settings.yaml)")
    ap.add_argument("--auto-grid", action="store_true", help="simulator only")
    ap.add_argument("--clear", action="store_true", help="delete existing fingerprints first")
    ap.add_argument("--seed", type=int, default=1, help="simulator random seed (same seed = same fake data)")
    a = ap.parse_args()
    ctx = load_context()
    s, name = ctx.settings["survey"], a.source or ctx.settings["source"]
    floor = ctx.settings["map"]["floor"]
    db = Database(ctx.db_path)
    if a.clear:
        db.clear_fingerprints()
    source = make_source(ctx, name, realtime=(name != "sim"), seed=a.seed)
    try:
        if a.auto_grid:
            if name != "sim":
                raise SystemExit("--auto-grid only works with the simulator")
            survey_grid_sim(db, source, ctx.grid, floor, s["auto_grid_spacing_m"], s["duration_s"],
                            s["max_messages"], s["min_samples"])
            return
        it, n = source.messages(), len(db.load_fingerprints(floor))
        print("Type  x y [label]   (metres, e.g. '2 1.5').  Empty line = finish.")
        while True:
            line = input("position> ").strip()
            if not line:
                break
            try:
                parts = line.split()
                x, y = float(parts[0]), float(parts[1])
            except (ValueError, IndexError):
                print("  expected: x y [label]")
                continue
            n += 1
            label = parts[2] if len(parts) > 2 else f"P{n}"
            if name == "sim":
                source.set_position(x, y)
            getattr(source, "drain", lambda: None)()
            print(f"  recording {label} for up to {s['duration_s']} s ... stand still")
            feats, got = collect_fingerprint(it, s["duration_s"], s["max_messages"], s["min_samples"])
            if not feats:
                print("  heard nothing usable - is the tag on? skipped")
                n -= 1
                continue
            db.save_fingerprint(label, x, y, floor, feats, got)
            print(f"  saved {label}: {got} messages, {len(feats)} signals "
                  f"({sum(k.startswith('ble:') for k in feats)} BLE)")
    finally:
        source.close()
        db.close()


if __name__ == "__main__":
    main()