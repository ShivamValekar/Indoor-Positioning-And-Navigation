"""server/positioning/fusion.py

Sanity layers on top of the raw position fixes.

WifiCrossCheck : Bluetooth is the main signal; Wi-Fi/RF-energy is an independent second opinion.
PositionSmoother: simple exponential smoothing (EKF can replace this later).

WHAT IT DOES
  Two sanity helpers. `WifiCrossCheck` makes a second position guess from Wi-Fi only and warns when it is far from the Bluetooth guess. `PositionSmoother` blends each new guess with the previous one so the dot does not jitter.

HOW IT CONNECTS TO THE REST
  - Uses: a KNN locator built on Wi-Fi/RF signals (knn.py)
  - Used by: pipeline.py
  - Heavier alternative (not wired into the live pipeline): ekf.py
"""

from __future__ import annotations
import math


class WifiCrossCheck:
    def __init__(self, wifi_locator, max_disagreement_m=4.0):
        self.loc = wifi_locator
        self.max_disagreement_m = max_disagreement_m

    def check(self, ble_xy, features: dict):
        """Returns (status, disagreement_m). status: 'n/a' | 'ok' | 'warn'."""
        if ble_xy is None or self.loc is None or not self.loc.ready:
            return "n/a", None
        fix = self.loc.locate(features)
        if fix is None:
            return "n/a", None
        dis = math.hypot(fix.x - ble_xy[0], fix.y - ble_xy[1])
        return ("ok" if dis <= self.max_disagreement_m else "warn"), dis


class PositionSmoother:
    def __init__(self, alpha=0.5, reset_gap_s=5.0):
        self.alpha, self.reset_gap_s = alpha, reset_gap_s
        self._pos, self._ts = None, None

    def reset(self):
        self._pos = self._ts = None

    def update(self, xy, ts):
        if self._pos is None or ts - self._ts > self.reset_gap_s:
            self._pos = tuple(xy)
        else:
            a = self.alpha
            self._pos = (a * xy[0] + (1 - a) * self._pos[0], a * xy[1] + (1 - a) * self._pos[1])
        self._ts = ts
        return self._pos