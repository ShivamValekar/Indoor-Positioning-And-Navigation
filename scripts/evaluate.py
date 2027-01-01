"""scripts/evaluate.py

Compare estimates with ground-truth points (data/ground_truth/points.csv).
  python scripts/evaluate.py            # uses the source in settings.yaml (stand on each point and press Enter)

WHAT IT DOES
  Measures accuracy: the tag stands on known spots from data/ground_truth/points.csv and the guess is compared with the truth (mean, median, 90th percentile, RMSE).

HOW IT CONNECTS TO THE REST
  - Uses: ingest/, pipeline.py, storage/db.py, config.py
  - Reads: data/ground_truth/points.csv. Writes results to the database (evaluation_results table)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import argparse
import csv
import math
import statistics
import time
from server.config import load_context, resolve
from server.ingest import make_source
from server.pipeline import Engine
from server.storage.db import Database


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source")
    ap.add_argument("--seed", type=int, default=4, help="simulator random seed (same seed = same fake data)")
    a = ap.parse_args()
    ctx = load_context()
    name = a.source or ctx.settings["source"]
    ev = ctx.settings["evaluation"]
    db = Database(ctx.db_path)
    engine = Engine(ctx, db.load_fingerprints(ctx.settings["map"]["floor"]))
    if not (engine.knn.ready):
        print("note: no fingerprints yet -> only trilateration will be evaluated")
    source = make_source(ctx, name, realtime=(name != "sim"), seed=a.seed)
    it = source.messages()
    with open(resolve(ctx.settings["paths"]["ground_truth"]), newline="", encoding="utf-8") as f:
        points = list(csv.DictReader(f))
    errs = {"final": [], "knn": [], "trilat": []}
    rows, run_ts = [], time.time()
    rate = ctx.settings["sim"]["rate_hz"] if name == "sim" else 10
    for p in points:
        tx, ty = float(p["x"]), float(p["y"])
        if name == "sim":
            source.set_position(tx, ty)
        else:
            input(f"Stand the tag on {p['label']} ({tx}, {ty}) and press Enter ... ")
            getattr(source, "drain", lambda: None)()
        engine.reset()
        ests, t0 = [], time.time()
        for msg in it:
            ests.append(engine.process(msg))
            if len(ests) >= ev["duration_s"] * rate or time.time() - t0 > ev["duration_s"] * 2:
                break
        tail = ests[-ev["settle_last_n"]:]
        line = f"{p['label']:4s} true=({tx:.1f},{ty:.1f})"
        for m, get in (("final", lambda e: e.position),
                       ("knn", lambda e: (e.knn.x, e.knn.y) if e.knn else None),
                       ("trilat", lambda e: (e.trilat.x, e.trilat.y) if e.trilat else None)):
            pts = [get(e) for e in tail if get(e)]
            if not pts:
                line += f" | {m}: --"
                continue
            ex, ey = statistics.median(q[0] for q in pts), statistics.median(q[1] for q in pts)
            err = math.hypot(ex - tx, ey - ty)
            errs[m].append(err)
            rows.append((run_ts, p["label"], m, tx, ty, ex, ey, err))
            line += f" | {m}: {err:.2f} m"
        print(line)
    print("\nmethod   n   mean   median   p90    rmse   (metres)")
    for m, e in errs.items():
        if e:
            s = sorted(e)
            p90 = s[min(len(s) - 1, int(math.ceil(0.9 * len(s))) - 1)]
            print(f"{m:7s} {len(e):2d}  {statistics.mean(e):5.2f}  {statistics.median(e):6.2f}  {p90:5.2f}  "
                  f"{math.sqrt(statistics.mean(x*x for x in e)):5.2f}")
    db.add_eval_rows(rows)
    source.close()
    db.close()


if __name__ == "__main__":
    main()