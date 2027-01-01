"""scripts/export_data.py

WHAT IT MUST DO: move data between the database and CSV files.
    python scripts/export_data.py --fingerprints                      -> data/fingerprints/fingerprints.csv
    python scripts/export_data.py --session 3                         -> data/recordings/session_3.csv
    python scripts/export_data.py --import-fingerprints data/fingerprints/fingerprints.csv

DEPENDS ON: server/storage/csv_store.py, server/storage/db.py, server/config.py.
USED BY: you, to share a survey, back it up, or analyse a recording outside the system.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import argparse
from server.config import ROOT, load_context
from server.storage import csv_store
from server.storage.db import Database


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fingerprints", action="store_true", help="export all fingerprints to CSV")
    ap.add_argument("--session", type=int, metavar="ID", help="export one recorded session to CSV")
    ap.add_argument("--import-fingerprints", metavar="CSV", help="load fingerprints from a CSV into the database")
    a = ap.parse_args()
    db = Database(load_context().db_path)
    if a.fingerprints:
        out = ROOT / "data/fingerprints/fingerprints.csv"; print(f"{csv_store.export_fingerprints(db, out)} rows -> {out}")
    if a.session is not None:
        out = ROOT / f"data/recordings/session_{a.session}.csv"; print(f"{csv_store.export_readings(db, a.session, out)} rows -> {out}")
    if a.import_fingerprints:
        print(f"{csv_store.import_fingerprints(db, a.import_fingerprints)} spots imported")
    if not (a.fingerprints or a.session is not None or a.import_fingerprints):
        ap.print_help()
    db.close()


if __name__ == "__main__":
    main()
