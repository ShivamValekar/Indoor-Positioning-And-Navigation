"""scripts/init_db.py

WHAT IT MUST DO: create the database file (data/ips.db) if it does not exist, apply pending migrations and print the tables and
the schema version. Use it to check the database setup or to upgrade an old database.   python scripts/init_db.py

DEPENDS ON: server/storage/db.py (creates the tables), server/storage/migrate.py, server/config.py (database path from settings.yaml).
USED BY: you, manually. (Every other script also creates the database automatically the first time it opens it.)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from server.config import load_context
from server.storage.db import Database
from server.storage.migrate import apply_migrations

if __name__ == "__main__":
    ctx = load_context()
    db = Database(ctx.db_path)
    version = apply_migrations(db.conn)
    tables = [r[0] for r in db.conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    print(f"database: {ctx.db_path}\nschema version: {version}\ntables: {', '.join(tables)}")
    db.close()
