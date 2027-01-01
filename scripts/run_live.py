"""scripts/run_live.py

Headless live run: print positions, optionally record raw data, or replay a recorded session.
  python scripts/run_live.py --record
  python scripts/run_live.py --list-sessions
  python scripts/run_live.py --replay 3

WHAT IT DOES
  Headless live run: prints positions as they arrive, optionally records raw data, or replays an old recording.

HOW IT CONNECTS TO THE REST
  - Uses: ingest/ (and ingest/replay.py), pipeline.py (Engine), storage/db.py
  - Needs: fingerprints from run_survey.py for the KNN method
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import argparse
import time
from server.config import load_context
from server.ingest import make_source
from server.ingest.replay import ReplaySource
from server.pipeline import Engine
from server.storage.db import Database


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source")
    ap.add_argument("--record", action="store_true", help="save raw readings + estimates to the DB")
    ap.add_argument("--replay", type=int, metavar="SESSION_ID")
    ap.add_argument("--list-sessions", action="store_true")
    ap.add_argument("--every", type=int, default=5, help="print every Nth estimate")
    a = ap.parse_args()
    ctx = load_context()
    db = Database(ctx.db_path)
    if a.list_sessions:
        for sid, name, src, t, n in db.list_sessions():
            print(f"{sid:3d}  {name:12s} {src:8s} {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t))}  {n} readings")
        return
    engine = Engine(ctx, db.load_fingerprints(ctx.settings["map"]["floor"]))
    source = ReplaySource(db, a.replay) if a.replay else make_source(ctx, a.source)
    sid = db.start_session("live", a.source or ctx.settings["source"]) if a.record and not a.replay else None
    print(f"fingerprints loaded: {len(db.load_fingerprints())}  (Ctrl+C to stop)")
    try:
        for i, msg in enumerate(source.messages()):
            est = engine.process(msg)
            if sid:
                db.add_reading(sid, msg)
                db.add_estimate(sid, est)
            if i % a.every == 0:
                pos = f"({est.position[0]:5.2f}, {est.position[1]:5.2f})" if est.position else "   no fix    "
                print(f"{i:5d} {pos} via {est.method:6s} beacons={est.n_ble} wifi={est.wifi_status} {est.latency_ms:.1f}ms")
    except KeyboardInterrupt:
        pass
    finally:
        source.close()
        db.close()


if __name__ == "__main__":
    main()