"""scripts/table62_experiment.py

Table 6.2 experiment: six positioning methods on the same simulated walks (all data is simulated).
    python scripts/table62_experiment.py collect     # simulate the walks and compute raw fixes (about 3 min, resumable)
    python scripts/table62_experiment.py report      # tune the filter on validation walks, score on test walks, write table + plots
Output folder: data/table62/ (results.json, table62.csv, table62.md, fig_tracks_panels.png, fig_tracks_overlay.png)

WHAT IT DOES
  Table 6.2 experiment: six methods (trilateration BLE / Wi-Fi / both, KNN, and each smoothed with the Kalman filter) scored on the same simulated walks; writes the table and the true-path-vs-estimate plots to data/table62/.

HOW IT CONNECTS TO THE REST
  - Uses: ingest/simulator.py, survey/collector.py, positioning/ (trilateration, knn, ekf), preprocess/smoothing.py, navigation/astar.py
  - Output: data/table62/ (table62.md/.csv, results.json, fig_tracks_*.png)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import itertools
import json
import math
import pickle
import random
import statistics

import numpy as np

from server.config import ROOT, load_context
from server.ingest.simulator import SimulatedSource
from server.navigation.astar import find_path
from server.positioning.ekf import EKF
from server.positioning.knn import KNNLocator
from server.positioning.trilateration import Trilateration
from server.preprocess.smoothing import RssiSmoother
from server.storage.db import Database
from server.survey.collector import survey_grid_sim

OUT = ROOT / "data" / "table62"
OUT.mkdir(parents=True, exist_ok=True)
CACHE = OUT / "walks.pkl"
N_VAL, N_TEST, LEGS, WARMUP = 12, 30, 5, 20       # validation walks, test walks, legs per walk, warm-up messages not scored
METHODS = [("tri_ble", "Trilateration (BLE only)"), ("tri_wifi", "Trilateration (Wi-Fi only)"), ("tri_all", "Trilateration (BLE + Wi-Fi)"),
           ("knn_all", "KNN fingerprinting (BLE + Wi-Fi)"), ("ekf_tri", "Trilateration + EKF"), ("ekf_knn", "KNN + EKF")]
EXTRA = [("ekf_tri_ble", "(extra) Trilateration BLE only + EKF")]


def setup():
    ctx = load_context()
    db = Database(":memory:"); s = ctx.settings["survey"]
    survey_grid_sim(db, SimulatedSource.from_context(ctx, realtime=False, seed=1), ctx.grid, 0, s["auto_grid_spacing_m"],
                    s["duration_s"], s["max_messages"], s["min_samples"], log=lambda *_: None)
    fps = db.load_fingerprints(0)
    pos, ext = ctx.settings["positioning"], (ctx.grid.width_m, ctx.grid.height_m)
    tri = lambda anchors: Trilateration(anchors, ext, n=pos["path_loss_n"], **pos["trilateration"])
    return ctx, {"tri_ble": tri(ctx.ble_anchors), "tri_wifi": tri(ctx.wifi_aps), "tri_all": tri(ctx.ble_anchors + ctx.wifi_aps),
                 "knn_all": KNNLocator(fps, k=pos["knn"]["k"], prefixes=("ble:", "wifi:"), missing_rssi=pos["missing_rssi"], min_match_keys=2)}, len(fps)


def simulate_walk(ctx, loc, seed):
    """A tag walks 5 random legs (A* routes at 1 m/s); every message is cleaned and turned into one fix per method."""
    rng, grid = random.Random(seed), ctx.grid
    cells = grid.free_cells()
    src = SimulatedSource.from_context(ctx, realtime=False, seed=seed)
    cur = grid.cell_to_world(*rng.choice(cells)); src.set_position(*cur)
    it, sm, rows = src.messages(), RssiSmoother(**ctx.settings["smoothing"]), []

    def step():
        msg = next(it); f = sm.update(msg.features(), msg.ts)
        fix = lambda k: (lambda r: (r.x, r.y) if r else None)(loc[k].locate(f))
        rows.append({"ts": msg.ts, "true": src.tag.pos, "tri_ble": fix("tri_ble"), "tri_wifi": fix("tri_wifi"),
                     "tri_all": fix("tri_all"), "knn_all": fix("knn_all")})
    for _ in range(WARMUP):
        step()
    for _ in range(LEGS):
        while True:
            dest = grid.cell_to_world(*rng.choice(cells))
            if math.dist(dest, cur) >= 3.0:
                break
        for wp in find_path(grid, cur, dest)[1:]:
            src.tag.target = wp
            while src.tag.target is not None:
                step()
        cur = src.tag.pos
    return rows


def collect():
    ctx, loc, nfp = setup()
    data = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {"val": {}, "test": {}, "n_fp": nfp}
    jobs = [("val", 1000 + i) for i in range(N_VAL)] + [("test", 2000 + i) for i in range(N_TEST)]
    for k, (grp, seed) in enumerate(jobs):
        if seed in data[grp]:
            continue
        data[grp][seed] = simulate_walk(ctx, loc, seed)
        CACHE.write_bytes(pickle.dumps(data))
        print(f"walk {k + 1}/{len(jobs)} ({grp}, seed {seed}): {len(data[grp][seed])} messages", flush=True)
    print("collect done")


def run_ekf_fix(rows, key, ext, sa, rs, tau):
    """Kalman filter smoothing the fixes of one method (the 'X,Y coordinates -> EKF' arrow of the software architecture)."""
    e, out = EKF(sigma_a=sa, init_pos_std=rs, bounds=ext, vel_tau=tau), []
    for r in rows:
        if not e.ready:
            if r[key]:
                e.init(r[key], r["ts"])
        else:
            e.predict(r["ts"])
            if r[key]:
                e.update_position(r[key], rs)
        out.append(e.pos)
    return out


def errors(rows, est):
    return [math.dist(est[i], rows[i]["true"]) for i in range(WARMUP, len(rows)) if est[i] is not None]


def estimates(rows, ext, par):
    d = {m: [r[m] for r in rows] for m in ("tri_ble", "tri_wifi", "tri_all", "knn_all")}
    d["ekf_tri"] = run_ekf_fix(rows, "tri_all", ext, **par["tri"])
    d["ekf_knn"] = run_ekf_fix(rows, "knn_all", ext, **par["knn"])
    d["ekf_tri_ble"] = run_ekf_fix(rows, "tri_ble", ext, **par["tri_ble"])
    return d


def stats(e, n_total):
    s = sorted(e)
    return {"n": len(s), "availability": len(s) / n_total, "mean": statistics.mean(s), "rmse": math.sqrt(statistics.mean(v * v for v in s)),
            "p90": s[int(0.9 * (len(s) - 1))], "median": statistics.median(s)}


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ctx, _, _ = setup()
    data = pickle.loads(CACHE.read_bytes()); ext = (ctx.grid.width_m, ctx.grid.height_m)
    val, test = list(data["val"].values()), data["test"]
    # --- tune the filter on the VALIDATION walks only
    grid_ = list(itertools.product((0.3, 0.6, 1.0, 1.5, 2.5), (0.3, 0.5, 0.8, 1.2, 2.0, 3.0, 4.0), (1.5, 3.0, 6.0, 1e6)))

    def tune(key):
        sc = [(float(np.mean(sum((errors(r, run_ekf_fix(r, key, ext, sa, rs, tau)) for r in val), []))), sa, rs, tau) for sa, rs, tau in grid_]
        b = min(sc)
        return {"sa": b[1], "rs": b[2], "tau": b[3]}, b[0]
    par, valmean = {}, {}
    for name, key in (("tri", "tri_all"), ("knn", "knn_all"), ("tri_ble", "tri_ble")):
        par[name], valmean[name] = tune(key)
    print("filter parameters chosen on validation walks:", par, valmean)
    # --- score on the TEST walks
    allm = METHODS + EXTRA; allerr = {m: [] for m, _ in allm}; total = 0
    for rows in test.values():
        est = estimates(rows, ext, par); total += len(rows) - WARMUP
        for m in allerr:
            allerr[m] += errors(rows, est[m])
    table = {m: stats(allerr[m], total) for m in allerr}; names = dict(allm)
    lines = ["| Method | Mean error (m) | RMSE (m) | 90th percentile (m) | Availability |", "|---|---|---|---|---|"]
    csv = ["method,mean_m,rmse_m,p90_m,median_m,availability"]
    for m in table:
        t = table[m]; lines.append(f"| {names[m]} | {t['mean']:.2f} | {t['rmse']:.2f} | {t['p90']:.2f} | {t['availability']*100:.0f}% |")
        csv.append(f"{names[m]},{t['mean']:.3f},{t['rmse']:.3f},{t['p90']:.3f},{t['median']:.3f},{t['availability']:.3f}")
    (OUT / "table62.md").write_text("\n".join(lines) + "\n"); (OUT / "table62.csv").write_text("\n".join(csv) + "\n"); print("\n".join(lines))
    json.dump({"table": table, "filter_params": par, "setup": {"test_walks": len(test), "val_walks": len(val), "scored_samples": total, "walking_speed_mps": 1.0,
               "rate_hz": 10, "legs_per_walk": LEGS, "warmup_msgs_skipped": WARMUP, "fingerprints": data["n_fp"]}}, open(OUT / "results.json", "w"), indent=1)
    # --- plots on the first test walk (fixed in advance, not cherry-picked)
    rows = test[sorted(test)[0]]; est = estimates(rows, ext, par); grid = ctx.grid
    img = np.array([[0 if grid.is_free(r, c) else 1 for c in range(grid.n_cols)] for r in range(grid.n_rows)])
    cmap = matplotlib.colors.ListedColormap(["#F7F9F2", "#6B6B6B"])
    col = {"tri_ble": "#C0504D", "tri_wifi": "#E6A100", "tri_all": "#8064A2", "knn_all": "#4F7A28", "ekf_tri": "#9B2D8F", "ekf_knn": "#1F497D"}
    tr = np.array([r["true"] for r in rows[WARMUP:]])
    pts = lambda m: np.array([(np.nan, np.nan) if est[m][i] is None else est[m][i] for i in range(WARMUP, len(rows))])

    def draw(ax, key, title, small=True):
        ax.imshow(img, cmap=cmap, extent=[0, grid.width_m, grid.height_m, 0]); ax.set_xlim(0, grid.width_m); ax.set_ylim(grid.height_m, 0)
        ax.plot(tr[:, 0], tr[:, 1], "-", color="black", lw=2.2, label="True path", zorder=3); p = pts(key)
        if key.startswith("tri_"):      # raw trilateration fixes jump around: show them as dots, not as a path
            ax.plot(p[:, 0], p[:, 1], "o", color=col[key], ms=2.6, alpha=.8, zorder=4, label="Estimates (dots)")
        else:
            ax.plot(p[:, 0], p[:, 1], "-", color=col[key], lw=1.4, alpha=.95, zorder=4, label="Estimate")
        for a in ctx.ble_anchors: ax.plot(a.x, a.y, "^", ms=7, color="#1F497D", mec="white", zorder=5)
        ax.set_title(f"{title}\nmean error {np.mean(errors(rows, est[key])):.2f} m on this walk", fontsize=8.5); ax.set_aspect("equal"); ax.tick_params(labelsize=7)
    fig, axs = plt.subplots(2, 3, figsize=(11, 6.6), dpi=200)
    for ax, (m, nm) in zip(axs.flat, METHODS): draw(ax, m, nm)
    for ax in axs[1]: ax.set_xlabel("x (m)", fontsize=8)
    for ax in axs[:, 0]: ax.set_ylabel("y (m)", fontsize=8)
    axs[0, 0].legend(fontsize=7, loc="lower right", frameon=True)
    fig.suptitle("Simulated walk: true path vs estimated tracks (blue triangles = BLE beacons)", fontsize=10.5, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96), h_pad=2.6, w_pad=1.2); fig.savefig(OUT / "fig_tracks_panels.png"); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6.2, 5.0), dpi=220)
    ax.imshow(img, cmap=cmap, extent=[0, grid.width_m, grid.height_m, 0]); ax.set_xlim(0, grid.width_m); ax.set_ylim(grid.height_m, 0)
    ax.plot(tr[:, 0], tr[:, 1], "-", color="black", lw=3, label="True path", zorder=3)
    for m in ("tri_all", "ekf_tri", "knn_all", "ekf_knn"):
        p = pts(m); lab = names[m]
        if m.startswith("tri_"): ax.plot(p[:, 0], p[:, 1], "o", color=col[m], ms=2.6, alpha=.7, label=lab + " (dots)", zorder=4)
        else: ax.plot(p[:, 0], p[:, 1], "-", color=col[m], lw=1.5, label=lab, zorder=4)
    for a in ctx.ble_anchors: ax.plot(a.x, a.y, "^", ms=9, color="#1F497D", mec="white", zorder=5)
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); ax.legend(fontsize=7, loc="lower center", ncol=2, frameon=True); ax.set_title("True path vs estimated tracks (simulation)", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "fig_tracks_overlay.png"); plt.close(fig)
    print("saved to", OUT)


if __name__ == "__main__":
    {"collect": collect, "report": report}[sys.argv[1] if len(sys.argv) > 1 else "report"]()