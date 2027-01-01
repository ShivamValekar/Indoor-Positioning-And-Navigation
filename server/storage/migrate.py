"""server/storage/migrate.py

WHAT IT MUST DO: upgrade an existing SQLite database to the newest layout by running the numbered files in
server/storage/migrations/ that it has not seen yet, and remember the version in `PRAGMA user_version`.

DEPENDS ON: the files in server/storage/migrations/ (NNN_name.sql), the standard sqlite3 module.
USED BY: scripts/init_db.py (manual upgrade). NOT called automatically by Database.__init__ yet: add
         `apply_migrations(self.conn)` there the first time a real schema change (002_...) is introduced.
"""
from __future__ import annotations
import re
import sqlite3
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def current_version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def pending(conn: sqlite3.Connection):
    """[(version, path)] of migration files newer than the database, in order."""
    now, out = current_version(conn), []
    for p in sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9]_*.sql")):
        v = int(re.match(r"(\d+)_", p.name).group(1))
        if v > now:
            out.append((v, p))
    return out


def apply_migrations(conn: sqlite3.Connection) -> int:
    """Runs pending migrations; returns the new version. Each file runs in one transaction-like step."""
    for v, path in pending(conn):
        conn.executescript(path.read_text(encoding="utf-8"))
        conn.execute(f"PRAGMA user_version = {v}")
        conn.commit()
    return current_version(conn)
