"""server/preprocess/smoothing.py

Median filter over a short time window, per signal key.

Beacons are heard at different moments, so each message only holds a few of them. We keep a small
history per key and report the median of what was heard recently, which fills gaps and removes spikes.

WHAT IT DOES
  Signal strength jumps around. For each signal this keeps the last few readings and reports the middle value (median), which ignores one-off spikes and fills gaps when a beacon was not heard in the latest message.

HOW IT CONNECTS TO THE REST
  - Used by: pipeline.py (first step of every message), scripts/table62_experiment.py
  - Input/output: {signal name: strength} dictionaries from schema.TagMessage.features()
"""

from __future__ import annotations
from collections import deque
import statistics


class RssiSmoother:
    def __init__(self, window: int = 5, max_age_s: float = 3.0):
        self.window = window
        self.max_age_s = max_age_s
        self._hist: dict = {}

    def reset(self):
        self._hist.clear()

    def update(self, features: dict, ts: float) -> dict:
        for key, rssi in features.items():
            self._hist.setdefault(key, deque(maxlen=self.window)).append((ts, rssi))
        out = {}
        for key in list(self._hist):
            dq = self._hist[key]
            while dq and ts - dq[0][0] > self.max_age_s:
                dq.popleft()
            if dq:
                out[key] = statistics.median(v for _, v in dq)
            else:
                del self._hist[key]
        return out