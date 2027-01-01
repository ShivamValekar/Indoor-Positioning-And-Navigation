-- server/storage/schema.sql
--
-- WHAT IT MUST DO: be the readable, standalone copy of the database layout (SQLite). Keep it identical to the SCHEMA string in db.py
--                  (tests/test_storage_extras.py fails if they drift apart).
-- DEPENDS ON: nothing. Used by: docs/database.md (explains it), scripts/init_db.py (creates an empty database from it),
--             server/storage/migrate.py (baseline = version 1), tests/test_storage_extras.py.
--
-- WHO WRITES / READS EACH TABLE
--   sessions             written by Database.start_session          read by scripts/run_live.py --list-sessions
--   readings             written by Database.add_reading            read by ingest/replay.py, csv_store.export_readings
--   fingerprint_points   written by survey/collector.py (save)      read by pipeline.Engine (KNN), csv_store
--   fingerprint_features written together with fingerprint_points   read together with fingerprint_points
--   estimates            written by Database.add_estimate           read by analysis, ui replays
--   evaluation_results   written by scripts/evaluate.py             read by the report / Table 6.x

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
