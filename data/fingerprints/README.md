# data/fingerprints/

WHAT IT MUST HOLD: `fingerprints.csv`, the CSV copy of the survey. One row per spot and signal:
`label,x,y,floor,key,mean_rssi,std_rssi,n` (key examples: `ble:AA:BB:CC:00:00:01`, `wifi:11:22:33:00:00:01`, `rf:6`).

Created by: `python scripts/export_data.py --fingerprints`.  Loaded back by: `python scripts/export_data.py --import-fingerprints data/fingerprints/fingerprints.csv`.
Depends on: the `fingerprint_points` and `fingerprint_features` tables (server/storage/schema.sql). Used so a survey can be shared, versioned in Git or restored after deleting the database.
