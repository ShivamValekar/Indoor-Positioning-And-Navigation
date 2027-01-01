# data/recordings/

WHAT IT MUST HOLD: raw readings exported from the database, one file per recording session: `session_<id>.csv` with columns
`ts,tag_id,source,seq,key,rssi` (one row per signal per message).

Created by: `python scripts/export_data.py --session <id>`. Source data: the `sessions` and `readings` tables (recorded with `run_live.py --record` or `run_ui.py --record`).
The files are git-ignored because they can be large; replay inside the system uses the database (`run_live.py --replay <id>`), not these CSV files.
