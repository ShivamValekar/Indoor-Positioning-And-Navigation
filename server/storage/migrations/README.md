# server/storage/migrations/

WHAT IT MUST HOLD: numbered SQL files (`002_add_something.sql`, `003_...`) that change the database layout AFTER the first release,
so existing databases can be upgraded without losing fingerprints or recordings.

How it works: server/storage/migrate.py reads `PRAGMA user_version` (the current version), runs every file with a higher number in order,
and stores the new version. `001_baseline.sql` is a deliberate no-op: version 1 = the layout in server/storage/schema.sql.
Rule: when you change a table, (1) add a migration file, (2) update schema.sql and the SCHEMA string in db.py, (3) run tests.
