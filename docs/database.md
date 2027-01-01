# Database (SQLite, `data/ips.db`)

SQLite is built into Python (`sqlite3`), needs no server, and handles hundreds of inserts per second.
WAL mode is on. Each thread must open its own `Database()`.

| Table | Holds |
|---|---|
| `sessions` | one row per recording run (name, source, start time) |
| `readings` | every raw message (`payload` = the JSON), linked to a session -> replayable |
| `fingerprint_points` | surveyed spots: `label`, `x`, `y`, `floor` |
| `fingerprint_features` | per spot, per signal key: mean / std RSSI / n samples |
| `estimates` | positions produced by the engine while recording |
| `evaluation_results` | per ground-truth point and method: estimate and error in metres |

Handy queries (`sqlite3 data/ips.db`):
```sql
SELECT label,x,y,n_samples FROM fingerprint_points;
SELECT method, AVG(error_m), COUNT(*) FROM evaluation_results GROUP BY method;
SELECT id,name,source,datetime(started_at,'unixepoch') FROM sessions;
```
Re-surveying a label replaces it. Delete everything: `python scripts/run_survey.py --clear`.
Multi-floor later: fingerprints already carry `floor`; add floor detection, no schema change needed.

## Who depends on the database (dependency map)
| Part | Uses | Tables |
|---|---|---|
| server/storage/db.py | creates the file and all tables; the only code that writes SQL | all |
| server/survey/collector.py + scripts/run_survey.py | `save_fingerprint` | fingerprint_points, fingerprint_features |
| server/pipeline.py users (run_live, run_ui, evaluate) | `load_fingerprints` at start-up (KNN needs them) | fingerprint_* |
| scripts/run_live.py, run_ui.py `--record` | `start_session`, `add_reading`, `add_estimate` | sessions, readings, estimates |
| server/ingest/replay.py, run_live.py `--replay` | `iter_readings` | readings |
| scripts/evaluate.py | `add_eval_rows` | evaluation_results |
| server/storage/csv_store.py, scripts/export_data.py | export / import CSV | fingerprint_*, readings |
| server/storage/schema.sql | readable copy of the layout; a test keeps it equal to db.py | - |
| server/storage/migrate.py + migrations/ | upgrade old databases when a table changes | all (via `PRAGMA user_version`) |

Changing a table: add `migrations/00N_*.sql`, update `schema.sql` and the SCHEMA string in `db.py`, run `python -m pytest`.
Everything else in the system talks to the database ONLY through `Database` methods, never through raw SQL.
Moving to another database later (for example PostgreSQL) only means re-implementing `db.py` with the same method names.
