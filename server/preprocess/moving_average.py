"""server/preprocess/moving_average.py

WHAT IT MUST DO: an alternative to the median filter: average of the last N readings per signal. Smoother than the median when the
signal is steady, but one big spike moves it more. Same input/output shape as smoothing.RssiSmoother so the two are interchangeable.

DEPENDS ON: nothing (standard library only).
USED BY: nothing yet. To try it, construct it instead of RssiSmoother in server/pipeline.py (Engine.__init__) and compare with scripts/evaluate.py.
"""
from __future__ import annotations
from collections import deque


class MovingAverage:
    def __init__(self, window: int = 5, max_age_s: float = 3.0):
        self.window, self.max_age_s, self._hist = window, max_age_s, {}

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
                out[key] = sum(v for _, v in dq) / len(dq)
            else:
                del self._hist[key]
        return out
