"""server/positioning/knn.py

Weighted K-Nearest-Neighbour fingerprint matcher.

WHAT IT DOES
  Fingerprint matching, the main method. Compares the live signal pattern with every saved fingerprint, picks the K closest and averages their positions (closer ones count more). `prefixes` chooses which signals take part (BLE only, Wi-Fi only, or both).

HOW IT CONNECTS TO THE REST
  - Uses: models.py (Fix, FingerprintPoint)
  - Fingerprints created by: survey/collector.py, stored by storage/db.py
  - Used by: pipeline.py (BLE fix and the Wi-Fi cross-check), scripts/table62_experiment.py
"""

from __future__ import annotations
import numpy as np
from server.models import Fix


class KNNLocator:
    """prefixes selects which signal types take part, e.g. ("ble:",) or ("wifi:", "rf:")."""

    def __init__(self, fingerprints, k=3, prefixes=("ble:",), missing_rssi=-100.0, min_match_keys=2):
        self.k = k
        self.missing = float(missing_rssi)
        self.min_match_keys = min_match_keys
        self.keys = sorted({key for p in fingerprints for key in p.features if key.startswith(tuple(prefixes))})
        self.index = {key: i for i, key in enumerate(self.keys)}
        self.matrix = np.full((len(fingerprints), len(self.keys)), self.missing)
        self.xy = np.array([[p.x, p.y] for p in fingerprints], dtype=float).reshape(-1, 2)
        self.labels = [p.label for p in fingerprints]
        for i, p in enumerate(fingerprints):
            for key, (mean, _std, _n) in p.features.items():
                j = self.index.get(key)
                if j is not None:
                    self.matrix[i, j] = mean

    @property
    def ready(self) -> bool:
        return len(self.labels) > 0 and len(self.keys) > 0

    def locate(self, features: dict):
        if not self.ready:
            return None
        q = np.full(len(self.keys), self.missing)
        matched = 0
        for key, val in features.items():
            j = self.index.get(key)
            if j is not None:
                q[j] = val
                matched += 1
        if matched < self.min_match_keys:
            return None
        d = np.sqrt(np.mean((self.matrix - q) ** 2, axis=1))   # RMS dB mismatch per fingerprint
        k = min(self.k, len(d))
        idx = np.argpartition(d, k - 1)[:k]
        w = 1.0 / (d[idx] + 0.5)
        x, y = (self.xy[idx] * w[:, None]).sum(axis=0) / w.sum()
        return Fix(float(x), float(y), float(d[idx].mean()), "knn")