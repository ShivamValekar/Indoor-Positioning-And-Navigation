"""server/positioning/trilateration.py

Distance-based position from >=3 BLE anchors (robust weighted least squares).

WHAT IT DOES
  Distance method, kept for comparison. Converts each signal strength to a distance and finds the point that best fits the circles around the beacons (robust weighted least squares, needs 3+ beacons).

HOW IT CONNECTS TO THE REST
  - Uses: path_loss.py, models.py (Fix), config.py anchors (BLE beacons or Wi-Fi routers)
  - Used by: pipeline.py, scripts/table62_experiment.py
"""

from __future__ import annotations
import numpy as np
from scipy.optimize import least_squares
from server.models import Fix
from server.positioning.path_loss import rssi_to_distance


class Trilateration:
    def __init__(self, anchors, extents, n=2.2, min_anchors=3, min_rssi=-95):
        self.anchors, self.extents = anchors, extents
        self.n, self.min_anchors, self.min_rssi = n, min_anchors, min_rssi

    def locate(self, features: dict):
        rows = []
        for a in self.anchors:
            r = features.get(a.key)
            if r is None or r < self.min_rssi:
                continue
            rows.append((a.x, a.y, rssi_to_distance(r, a.tx_power_1m, self.n)))
        if len(rows) < self.min_anchors:
            return None
        ax, ay, d = (np.array(c) for c in zip(*rows))
        w = 1.0 / np.maximum(d, 0.5)               # nearer anchors are more trustworthy
        W, H = self.extents
        x0 = np.array([(ax * w**2).sum() / (w**2).sum(), (ay * w**2).sum() / (w**2).sum()])
        x0 = np.clip(x0, [0.01, 0.01], [W - 0.01, H - 0.01])
        sol = least_squares(lambda p: w * (np.hypot(p[0] - ax, p[1] - ay) - d), x0,
                            bounds=([0, 0], [W, H]), loss="soft_l1")
        rms = float(np.sqrt(np.mean((np.hypot(sol.x[0] - ax, sol.x[1] - ay) - d) ** 2)))
        return Fix(float(sol.x[0]), float(sol.x[1]), rms, "trilat")