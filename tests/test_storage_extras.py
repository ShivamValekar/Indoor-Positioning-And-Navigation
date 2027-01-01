"""tests/test_storage_extras.py

WHAT IT MUST DO: guard the database provisions: schema.sql must match db.py, migrations must be idempotent, CSV export/import must
round-trip, and the moving-average filter must behave. DEPENDS ON: server/storage/*, server/preprocess/moving_average.py.
"""
import sqlite3
from pathlib import Path

from server.preprocess.moving_average import MovingAverage
from server.storage import csv_store
from server.storage.db import Database
from server.storage.migrate import apply_migrations

SCHEMA_SQL = Path(__file__).resolve().parents[1] / "server/storage/schema.sql"


def _layout(conn):
    return sorted((r[0], r[1]) for r in conn.execute("SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))


def test_schema_sql_matches_db_py():
    a = Database(":memory:"); b = sqlite3.connect(":memory:"); b.executescript(SCHEMA_SQL.read_text())
    assert _layout(a.conn) == _layout(b)


def test_migrations_are_idempotent():
    db = Database(":memory:")
    assert apply_migrations(db.conn) == apply_migrations(db.conn) >= 1


def test_fingerprint_csv_round_trip(tmp_path):
    a = Database(":memory:")
    a.save_fingerprint("P1", 1.5, 2.5, 0, {"ble:AA": (-60.0, 2.0, 100), "wifi:BB": (-55.5, 3.0, 90)}, 100)
    assert csv_store.export_fingerprints(a, tmp_path / "f.csv") == 2
    b = Database(":memory:"); assert csv_store.import_fingerprints(b, tmp_path / "f.csv") == 1
    p = b.load_fingerprints()[0]
    assert (p.label, p.x, p.y) == ("P1", 1.5, 2.5) and round(p.features["wifi:BB"][0], 1) == -55.5


def test_moving_average():
    m = MovingAverage(window=3)
    for i, v in enumerate((-60, -70, -80)):
        out = m.update({"ble:A": v}, i * 0.1)
    assert out["ble:A"] == -70
