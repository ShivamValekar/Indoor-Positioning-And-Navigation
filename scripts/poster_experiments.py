"""scripts/poster_experiments.py

Runs the simulation experiments used on the project poster and writes
data/poster/results.json plus two figures. Everything here is SIMULATED data.
    python scripts/poster_experiments.py

WHAT IT DOES
  Runs the six experiments behind the poster (accuracy, noise, number of beacons, fingerprint spacing, Wi-Fi fault check, walking) and saves the numbers to data/poster/results.json. Stages can be run one at a time.

HOW IT CONNECTS TO THE REST
  - Uses: ingest/simulator.py, survey/collector.py, pipeline.py, navigation/astar.py, storage/db.py (in-memory)
  - Output read by: the poster and the guide PDF
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import copy
import dataclasses
import json
import math
import random
import statistics
import time

import numpy as np

from server.config import Anchor, ROOT, load_context
from server.ingest.simulator import SimulatedSource
from server.navigation.astar import find_path
from server.pipeline import Engine
from server.storage.db import Database
from server.survey.collector import survey_grid_sim

OUT = ROOT / "data" / "poster"
OUT.mkdir(parents=True, exist_ok=True)
N_MSGS = 20          # messages (2 s at 10 Hz) the tag stands still before we read the estimate


def ctx_variant(ctx, noise=None, anchors=None):
    c = dataclasses.replace(ctx, settings=copy.deepcopy(ctx.settings))
    if noise is not None:
        c.settings["sim"]["noise_db"] = noise
        c.settings["sim"]["wifi_noise_db"] = noise + 1.0
    if anchors is not None:
        c.ble_anchors = anchors
    return c


def survey(ctx, spacing=1.0, seed=1):
    db = Database(":memory:")
    s = ctx.settings["survey"]
    src = SimulatedSource.from_context(ctx, realtime=False, seed=seed)
    survey_grid_sim(db, src, ctx.grid, 0, spacing, s["duration_s"], s["max_messages"], s["min_samples"],
                    log=lambda *_: None)
    return db.load_fingerprints(0)


def test_points(ctx, n, seed=7):
    rng = random.Random(seed)
    cells, pts = ctx.grid.free_cells(), []
    for _ in range(n):
        r, c = rng.choice(cells)
        x, y = ctx.grid.cell_to_world(r, c)
        pts.append((x + rng.uniform(-0.25, 0.25), y + rng.uniform(-0.25, 0.25)))
    return pts


def run_points(ctx, fps, pts, seed=99, fault=None):
    eng = Engine(ctx, fps)
    src = SimulatedSource.from_context(ctx, realtime=False, seed=seed)
    it = src.messages()
    out = {"knn": [], "trilat": [], "final": [], "warn": [], "lat": [], "dis": []}
    for x, y in pts:
        src.set_position(x, y)
        eng.reset()
        for _ in range(N_MSGS):
            msg = next(it)
            if fault:
                fault(msg)
            est = eng.process(msg)
            out["lat"].append(est.latency_ms)
        if est.knn: out["knn"].append(math.hypot(est.knn.x - x, est.knn.y - y))
        if est.trilat: out["trilat"].append(math.hypot(est.trilat.x - x, est.trilat.y - y))
        if est.position: out["final"].append(math.hypot(est.position[0] - x, est.position[1] - y))
        out["warn"].append(est.wifi_status == "warn")
        out["dis"].append(est.wifi_disagreement_m)
    return out


def stats(e):
    s = sorted(e)
    return {"n": len(s), "mean": statistics.mean(s), "median": statistics.median(s),
            "p90": s[int(0.9 * (len(s) - 1))], "rmse": math.sqrt(statistics.mean(v * v for v in s)),
            "max": s[-1]}


def wifi_experiment(ctx, fps, pts):
    """How often does the Wi-Fi/RF cross-check flag a disagreement? Normal run vs injected beacon faults."""
    macs = [a.mac.upper() for a in ctx.ble_anchors]

    def dead(msg):                       # 2 of 4 beacons silent (e.g. flat CR2032)
        for m in (macs[0], macs[3]):
            msg.ble.pop(m, None)

    def boosted(msg):                    # 2 of 4 beacons read +20 dB too strong (moved / re-oriented)
        for m in (macs[0], macs[3]):
            if m in msg.ble:
                msg.ble[m] = min(msg.ble[m] + 20, -30)

    runs = {"normal": run_points(ctx, fps, pts, seed=5),
            "dead": run_points(ctx, fps, pts, seed=5, fault=dead),
            "boost": run_points(ctx, fps, pts, seed=5, fault=boosted)}
    out = {"n": len(pts), "thresholds": []}
    for name, r in runs.items():
        out["err_" + name] = statistics.mean(r["final"])
    for T in (1.5, 2.0, 3.0, 4.0):
        row = {"T": T}
        for name, r in runs.items():
            row[name] = sum(1 for d in r["dis"] if d is not None and d > T) / len(r["dis"])
        out["thresholds"].append(row)
    return out


RES = OUT / "results.json"


def load():
    return json.loads(RES.read_text()) if RES.exists() else {}


def save(R):
    RES.write_text(json.dumps(R, indent=1))


def stage_base(ctx, R):
    fps = survey(ctx, 1.0)
    R["setup"] = {"room_m": [ctx.grid.width_m, ctx.grid.height_m], "n_ble": len(ctx.ble_anchors),
                  "n_wifi": len(ctx.wifi_aps), "noise_db": ctx.settings["sim"]["noise_db"],
                  "wall_loss_db": ctx.settings["sim"]["wall_loss_db"], "drop_prob": ctx.settings["sim"]["drop_prob"],
                  "rate_hz": ctx.settings["sim"]["rate_hz"], "n_fingerprints": len(fps)}
    base = run_points(ctx, fps, test_points(ctx, 400))
    R["accuracy"] = {m: stats(base[m]) for m in ("knn", "trilat", "final")}
    R["latency_ms"] = {"mean": statistics.mean(base["lat"]), "p95": sorted(base["lat"])[int(0.95 * len(base["lat"]))]}
    R["cdf"] = {}
    for m in ("knn", "trilat", "final"):
        sv = sorted(base[m])
        R["cdf"][m] = [[x / 10, sum(v <= x / 10 for v in sv) / len(sv)] for x in range(0, 41, 2)]
    print({m: round(R["accuracy"][m]["mean"], 2) for m in R["accuracy"]})


def stage_wifi(ctx, R):
    R["wifi_check"] = wifi_experiment(ctx, survey(ctx, 1.0), test_points(ctx, 400)[:250])
    print(json.dumps(R["wifi_check"]))


def stage_noise(ctx, R):
    spts, R["noise_sweep"] = test_points(ctx, 120, seed=11), []
    for sigma in (1, 2, 4, 6, 8):
        c = ctx_variant(ctx, noise=sigma)
        r = run_points(c, survey(c, 1.0, seed=2), spts, seed=3)
        R["noise_sweep"].append({"sigma": sigma, "knn": statistics.mean(r["knn"]), "trilat": statistics.mean(r["trilat"])})
        print(R["noise_sweep"][-1], flush=True)


def stage_anchors(ctx, R):
    spts = test_points(ctx, 120, seed=11)
    extra = [Anchor("A5", "AA:BB:CC:00:00:05", 4.5, 1.0, 0, -59), Anchor("A6", "AA:BB:CC:00:00:06", 4.5, 6.2, 0, -59)]
    variants = {3: ctx.ble_anchors[:3], 4: ctx.ble_anchors, 5: ctx.ble_anchors + extra[:1], 6: ctx.ble_anchors + extra}
    R["anchor_sweep"] = []
    for n, anchors in variants.items():
        c = ctx_variant(ctx, anchors=anchors)
        r = run_points(c, survey(c, 1.0, seed=2), spts, seed=3)
        R["anchor_sweep"].append({"n": n, "knn": statistics.mean(r["knn"]), "trilat": statistics.mean(r["trilat"])})
        print(R["anchor_sweep"][-1], flush=True)


def stage_spacing(ctx, R):
    spts = test_points(ctx, 120, seed=11)
    R["spacing_sweep"] = []
    for sp in (2.0, 1.5, 1.0, 0.5):
        f = survey(ctx, sp, seed=2)
        r = run_points(ctx, f, spts, seed=3)
        R["spacing_sweep"].append({"spacing": sp, "points": len(f), "knn": statistics.mean(r["knn"])})
        print(R["spacing_sweep"][-1], flush=True)


def stage_nav(ctx, R):
    fps = survey(ctx, 1.0)
    start, dest = (1.5, 1.5), (7.5, 6.0)
    plan = find_path(ctx.grid, start, dest)
    src = SimulatedSource.from_context(ctx, realtime=False, seed=21)
    src.set_position(*start)
    eng, it = Engine(ctx, fps), None
    it = src.messages()
    true_tr, est_tr, errs = [], [], []
    for _ in range(10):
        eng.process(next(it))
    for wp in plan[1:]:
        src.tag.target = wp
        while src.tag.target is not None:
            est = eng.process(next(it))
            if est.position:
                true_tr.append(src.tag.pos); est_tr.append(est.position)
                errs.append(math.dist(src.tag.pos, est.position))
    plen = sum(math.dist(a, b) for a, b in zip(plan, plan[1:]))
    rng, cells, t0 = random.Random(4), ctx.grid.free_cells(), time.perf_counter()
    for _ in range(200):
        a, b = rng.choice(cells), rng.choice(cells)
        find_path(ctx.grid, ctx.grid.cell_to_world(*a), ctx.grid.cell_to_world(*b))
    R["navigation"] = {"start": start, "dest": dest, "path_m": plen, "straight_m": math.dist(start, dest),
                       "walk_s": len(errs) / ctx.settings["sim"]["rate_hz"], "track_mean": statistics.mean(errs),
                       "track_p95": sorted(errs)[int(0.95 * len(errs))],
                       "astar_ms": (time.perf_counter() - t0) / 200 * 1000, "waypoints": len(plan)}
    R["tracks"] = {"plan": plan, "true": true_tr, "est": est_tr, "fingerprints": [[p.x, p.y] for p in fps],
                   "gt": [[2.0, 2.0], [6.5, 2.5], [4.5, 5.5], [7.5, 5.0], [2.5, 4.5]]}
    print(R["navigation"])


STAGES = {"base": stage_base, "wifi": stage_wifi, "noise": stage_noise, "anchors": stage_anchors,
          "spacing": stage_spacing, "nav": stage_nav}


def main():
    """python scripts/poster_experiments.py [stage ...]   (no argument = all stages)"""
    ctx = load_context()
    for name in (sys.argv[1:] or list(STAGES)):
        t0 = time.time()
        R = load()
        STAGES[name](ctx, R)
        save(R)
        print(f"[{name}] done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()