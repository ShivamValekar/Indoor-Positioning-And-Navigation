"""server/storage/csv_store.py

WHAT IT MUST DO: copy data between the database and plain CSV files, so a fingerprint survey can be shared / versioned in Git /
restored, and raw recordings can be opened in Excel or pandas. The database stays the master copy.

DEPENDS ON: server/storage/db.py (Database: load_fingerprints, save_fingerprint, iter_readings), server/models.py (FingerprintPoint).
USED BY: scripts/export_data.py. Files live in data/fingerprints/ and data/recordings/.

CSV layouts
  fingerprints: label,x,y,floor,key,mean_rssi,std_rssi,n       (one row per spot and signal)
  readings:     ts,tag_id,source,seq,key,rssi                  (one row per signal per message)
"""
from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path


def export_fingerprints(db, path) -> int:
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["label", "x", "y", "floor", "key", "mean_rssi", "std_rssi", "n"])
        for p in db.load_fingerprints():
            for key, (mean, std, n) in sorted(p.features.items()):
                w.writerow([p.label, p.x, p.y, p.floor, key, f"{mean:.3f}", f"{std:.3f}", n]); rows += 1
    return rows


def import_fingerprints(db, path) -> int:
    """Creates/replaces one fingerprint spot per label found in the CSV. Returns the number of spots."""
    spots = defaultdict(lambda: {"feats": {}})
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            s = spots[r["label"]]
            s.update(x=float(r["x"]), y=float(r["y"]), floor=int(r["floor"]))
            s["feats"][r["key"]] = (float(r["mean_rssi"]), float(r["std_rssi"]), int(r["n"]))
    for label, s in spots.items():
        db.save_fingerprint(label, s["x"], s["y"], s["floor"], s["feats"], max((v[2] for v in s["feats"].values()), default=0))
    return len(spots)


def export_readings(db, session_id: int, path) -> int:
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["ts", "tag_id", "source", "seq", "key", "rssi"])
        for m in db.iter_readings(session_id):
            for key, rssi in m.features().items():
                w.writerow([m.ts, m.tag_id, m.source, m.seq, key, rssi]); rows += 1
    return rows
