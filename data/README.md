# data/

WHAT THIS FOLDER MUST HOLD: everything the system produces or needs as data. Nothing in here is code.

| Path | Content | Written by | Read by |
|---|---|---|---|
| ips.db (created on first run, git-ignored) | the SQLite database | server/storage/db.py | scripts/, server/ui/, server/pipeline.py users |
| fingerprints/ | CSV copies of the fingerprint survey | scripts/export_data.py | scripts/export_data.py --import-fingerprints |
| recordings/ | CSV exports of recorded raw readings (git-ignored) | scripts/export_data.py | analysis tools, replay |
| ground_truth/points.csv | known test spots (label,x,y,floor) | you, by hand | scripts/evaluate.py |
| poster/, table62/ | simulation results used on the poster and in Table 6.2 | scripts/poster_experiments.py, scripts/table62_experiment.py | the poster, the report |

The database is the master copy. CSV files are exports or hand-made inputs. See docs/database.md.
