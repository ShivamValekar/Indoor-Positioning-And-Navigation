"""server/storage/db.py

SQLite storage: raw readings, fingerprints, position estimates, evaluation results.

One Database object = one connection. SQLite connections must stay in the thread that made them,
so create a separate Database() in each thread. See docs/database.md for the table layout.

WHAT IT DOES
  SQLite database in one file (data/ips.db): raw readings (replayable), fingerprints, position estimates, evaluation results. One Database object = one connection; each thread needs its own.

HOW IT CONNECTS TO THE REST
  - Uses: models.py, schema.py
  - Used by: survey (saves fingerprints), pipeline users (load fingerprints), scripts/run_live.py (record/replay), ui/ (record), ingest/replay.py
  - Table layout described in: docs/database.md
"""

from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path

from server.models import Estimate, FingerprintPoint
from server.schema import TagMessage, parse_message

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
    id INTEGER PRIMARY KEY, name TEXT, source TEXT, started_at REAL, notes TEXT);
CREATE TABLE IF NOT EXISTS readings(
    id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL REFERENCES sessions(id),
    ts REAL NOT NULL, tag_id TEXT, source TEXT, seq INTEGER, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_readings_session ON readings(session_id, ts);
CREATE TABLE IF NOT EXISTS fingerprint_points(
    id INTEGER PRIMARY KEY, label TEXT UNIQUE NOT NULL,
    x REAL NOT NULL, y REAL NOT NULL, floor INTEGER NOT NULL DEFAULT 0,
    n_samples INTEGER, created_at REAL);
CREATE TABLE IF NOT EXISTS fingerprint_features(
    point_id INTEGER NOT NULL REFERENCES fingerprint_points(id) ON DELETE CASCADE,
    key TEXT NOT NULL, mean_rssi REAL NOT NULL, std_rssi REAL, n INTEGER,
    PRIMARY KEY(point_id, key));
CREATE TABLE IF NOT EXISTS estimates(
    id INTEGER PRIMARY KEY, session_id INTEGER REFERENCES sessions(id), ts REAL,
    x REAL, y REAL, floor INTEGER, method TEXT,
    knn_x REAL, knn_y REAL, trilat_x REAL, trilat_y REAL,
    wifi_status TEXT, wifi_disagreement_m REAL, latency_ms REAL);
CREATE TABLE IF NOT EXISTS evaluation_results(
    id INTEGER PRIMARY KEY, run_ts REAL, label TEXT, method TEXT,
    true_x REAL, true_y REAL, est_x REAL, est_y REAL, error_m REAL);
"""


class Database:
    def __init__(self, path):
        path = Path(path)
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()
        self._pending = 0

    # ---- sessions & raw readings ----
    def start_session(self, name: str, source: str, notes: str = "") -> int:
        cur = self.conn.execute("INSERT INTO sessions(name,source,started_at,notes) VALUES(?,?,?,?)",
                                (name, source, time.time(), notes))
        self.conn.commit()
        return cur.lastrowid

    def list_sessions(self):
        return self.conn.execute(
            "SELECT s.id, s.name, s.source, s.started_at, COUNT(r.id) FROM sessions s "
            "LEFT JOIN readings r ON r.session_id=s.id GROUP BY s.id ORDER BY s.id").fetchall()

    def add_reading(self, session_id: int, msg: TagMessage, commit_every: int = 50):
        self.conn.execute(
            "INSERT INTO readings(session_id,ts,tag_id,source,seq,payload) VALUES(?,?,?,?,?,?)",
            (session_id, msg.ts or time.time(), msg.tag_id, msg.source, msg.seq, msg.to_json()))
        self._pending += 1
        if self._pending >= commit_every:
            self.flush()

    def flush(self):
        self.conn.commit()
        self._pending = 0

    def iter_readings(self, session_id: int):
        cur = self.conn.execute("SELECT ts, payload FROM readings WHERE session_id=? ORDER BY ts, id",
                                (session_id,))
        for ts, payload in cur:
            msg = parse_message(payload)
            msg.ts = ts
            yield msg

    # ---- fingerprints ----
    def save_fingerprint(self, label: str, x: float, y: float, floor: int, features: dict, n_samples: int):
        """features: key -> (mean, std, n). Re-surveying an existing label replaces it."""
        self.conn.execute("DELETE FROM fingerprint_points WHERE label=?", (label,))
        cur = self.conn.execute(
            "INSERT INTO fingerprint_points(label,x,y,floor,n_samples,created_at) VALUES(?,?,?,?,?,?)",
            (label, x, y, floor, n_samples, time.time()))
        pid = cur.lastrowid
        self.conn.executemany(
            "INSERT INTO fingerprint_features(point_id,key,mean_rssi,std_rssi,n) VALUES(?,?,?,?,?)",
            [(pid, k, m, s, n) for k, (m, s, n) in features.items()])
        self.conn.commit()

    def load_fingerprints(self, floor=None):
        q = "SELECT id,label,x,y,floor FROM fingerprint_points"
        args: tuple = ()
        if floor is not None:
            q += " WHERE floor=?"
            args = (floor,)
        pts = []
        for pid, label, x, y, fl in self.conn.execute(q + " ORDER BY id", args).fetchall():
            feats = {k: (m, s if s is not None else 0.0, n or 0) for k, m, s, n in self.conn.execute(
                "SELECT key,mean_rssi,std_rssi,n FROM fingerprint_features WHERE point_id=?", (pid,))}
            pts.append(FingerprintPoint(label, x, y, fl, feats))
        return pts

    def clear_fingerprints(self):
        self.conn.execute("DELETE FROM fingerprint_points")
        self.conn.commit()

    # ---- estimates & evaluation ----
    def add_estimate(self, session_id, est: Estimate):
        p = est.position or (None, None)
        k = (est.knn.x, est.knn.y) if est.knn else (None, None)
        t = (est.trilat.x, est.trilat.y) if est.trilat else (None, None)
        self.conn.execute(
            "INSERT INTO estimates(session_id,ts,x,y,floor,method,knn_x,knn_y,trilat_x,trilat_y,"
            "wifi_status,wifi_disagreement_m,latency_ms) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (session_id, est.ts, p[0], p[1], est.floor, est.method, k[0], k[1], t[0], t[1],
             est.wifi_status, est.wifi_disagreement_m, est.latency_ms))
        self._pending += 1
        if self._pending >= 50:
            self.flush()

    def add_eval_rows(self, rows):
        """rows: (run_ts, label, method, true_x, true_y, est_x, est_y, error_m)"""
        self.conn.executemany("INSERT INTO evaluation_results(run_ts,label,method,true_x,true_y,est_x,est_y,"
                              "error_m) VALUES(?,?,?,?,?,?,?,?)", rows)
        self.conn.commit()

    def close(self):
        try:
            self.flush()
        finally:
            self.conn.close()