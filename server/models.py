"""server/models.py

Plain data containers shared across the server.

WHAT IT DOES
  Small data containers passed between parts: `FingerprintPoint` (one surveyed spot), `Fix` (one position guess from one method) and `Estimate` (the final answer for one message, with extra details).

HOW IT CONNECTS TO THE REST
  - Produced by: positioning/knn.py, positioning/trilateration.py, pipeline.py
  - Stored/loaded by: storage/db.py
  - Shown by: ui/app.py, ui/app_tk.py, scripts/run_live.py
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass
class FingerprintPoint:
    label: str
    x: float
    y: float
    floor: int
    features: dict  # feature key -> (mean_rssi, std_rssi, n_samples)


@dataclass
class Fix:
    x: float
    y: float
    quality: float          # KNN: RMS dB mismatch.  Trilateration: RMS residual in metres.
    method: str = ""


@dataclass
class Estimate:
    ts: float
    floor: int = 0
    position: Optional[tuple] = None      # final (x, y) in metres
    method: str = "none"                  # which method produced `position`
    knn: Optional[Fix] = None
    trilat: Optional[Fix] = None
    wifi_status: str = "n/a"              # n/a | ok | warn
    wifi_disagreement_m: Optional[float] = None
    n_ble: int = 0
    latency_ms: float = 0.0