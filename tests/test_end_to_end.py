"""tests/test_end_to_end.py

Simulator -> automatic survey -> DB -> engine. Checks the whole chain works and is accurate.

WHAT IT DOES
  Runs the whole chain in simulation (survey -> database -> locate) and checks accuracy is under 1.5 m, fingerprinting beats trilateration, the system works before any survey, and the database round-trips readings.

HOW IT CONNECTS TO THE REST
  - Tests: ingest/simulator.py, survey/collector.py, storage/db.py, pipeline.py and everything they use
"""

import math
import random
from server.config import load_context
from server.ingest.simulator import SimulatedSource
from server.pipeline import Engine
from server.storage.db import Database
from server.survey.collector import survey_grid_sim


def _build(tmp_path):
    ctx = load_context()
    db = Database(tmp_path / "t.db")
    s = ctx.settings["survey"]
    survey_grid_sim(db, SimulatedSource.from_context(ctx, realtime=False, seed=1), ctx.grid, 0,
                    s["auto_grid_spacing_m"], s["duration_s"], s["max_messages"], s["min_samples"], log=lambda *_: None)
    return ctx, db


def _mean_errors(ctx, db, n=12):
    rng, grid = random.Random(7), ctx.grid
    src = SimulatedSource.from_context(ctx, realtime=False, seed=99)
    it, ek, et, ef, warns = src.messages(), [], [], [], 0
    cells = grid.free_cells()
    for _ in range(n):
        x, y = grid.cell_to_world(*rng.choice(cells))
        src.set_position(x, y)
        eng = Engine(ctx, db.load_fingerprints(0))
        for _ in range(30):
            est = eng.process(next(it))
        ek.append(math.hypot(est.knn.x - x, est.knn.y - y))
        et.append(math.hypot(est.trilat.x - x, est.trilat.y - y))
        ef.append(math.hypot(est.position[0] - x, est.position[1] - y))
        warns += est.wifi_status == "warn"
    return sum(ek) / n, sum(et) / n, sum(ef) / n, warns, n


def test_pipeline_accuracy(tmp_path):
    ctx, db = _build(tmp_path)
    assert len(db.load_fingerprints(0)) > 40
    knn, tri, fin, warns, n = _mean_errors(ctx, db)
    print(f"mean error  knn={knn:.2f} m  trilat={tri:.2f} m  final={fin:.2f} m  wifi warnings={warns}/{n}")
    assert fin < 1.5
    assert knn < tri          # fingerprinting should beat raw distance formulas in a room with obstacles
    assert warns <= n // 3


def test_works_without_fingerprints():
    ctx = load_context()
    eng = Engine(ctx, [])
    src = SimulatedSource.from_context(ctx, realtime=False, seed=3)
    src.set_position(4.0, 4.0)
    it = src.messages()
    for _ in range(20):
        est = eng.process(next(it))
    assert est.method == "trilat" and est.position is not None


def test_db_roundtrip(tmp_path):
    ctx = load_context()
    db = Database(tmp_path / "r.db")
    src = SimulatedSource.from_context(ctx, realtime=False, seed=5)
    sid = db.start_session("t", "sim")
    msgs = [m for _, m in zip(range(10), src.messages())]
    for m in msgs:
        db.add_reading(sid, m)
    db.flush()
    back = list(db.iter_readings(sid))
    assert len(back) == 10 and back[0].ble == msgs[0].ble and back[0].ts == msgs[0].ts