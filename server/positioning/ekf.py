"""server/positioning/ekf.py

Kalman filter that smooths a walking tag's (x, y) fixes.

State = [x, y, vx, vy]. Motion model: constant velocity that slowly decays to zero (people stop and turn).
Measurement = an (x, y) fix from KNN or trilateration. Fixes that disagree wildly with the prediction are ignored.
With a position measurement the update is linear, so this behaves as a standard Kalman filter; the structure
(predict / update with a measurement model) is the same one an Extended Kalman filter uses.

WHAT IT DOES
  Kalman filter for a walking tag. Keeps position + velocity, predicts where the tag moves next, and corrects it with each (x, y) fix; wild fixes are ignored and the position stays inside the room.

HOW IT CONNECTS TO THE REST
  - Used by: scripts/table62_experiment.py (rows 'Trilateration + EKF' and 'KNN + EKF'), tests/test_ekf.py
  - Input: fixes from knn.py or trilateration.py. Not yet wired into pipeline.Engine (the live pipeline uses fusion.PositionSmoother)
"""

from __future__ import annotations
import math
import numpy as np


class EKF:
    def __init__(self, sigma_a=0.6, init_pos_std=1.0, init_vel_std=1.0, bounds=None, max_dt=1.0, vel_tau=3.0, max_speed=2.5):
        self.sa, self.p0, self.v0, self.bounds, self.max_dt = sigma_a, init_pos_std, init_vel_std, bounds, max_dt
        self.tau, self.vmax = vel_tau, max_speed
        self.x = None
        self.P = None
        self.ts = None

    @property
    def ready(self) -> bool:
        return self.x is not None

    @property
    def pos(self):
        return (float(self.x[0]), float(self.x[1])) if self.ready else None

    def reset(self):
        self.x = self.P = self.ts = None

    def init(self, xy, ts):
        self.x = np.array([xy[0], xy[1], 0.0, 0.0])
        self.P = np.diag([self.p0 ** 2, self.p0 ** 2, self.v0 ** 2, self.v0 ** 2])
        self.ts = ts

    def predict(self, ts):
        dt = min(max(ts - self.ts, 0.0), self.max_dt)
        self.ts = ts
        if dt == 0.0:
            return
        F = np.eye(4); F[0, 2] = F[1, 3] = dt
        F[2, 2] = F[3, 3] = math.exp(-dt / self.tau)
        g = np.array([[dt ** 4 / 4, dt ** 3 / 2], [dt ** 3 / 2, dt ** 2]]) * self.sa ** 2
        Q = np.zeros((4, 4)); Q[np.ix_([0, 2], [0, 2])] = g; Q[np.ix_([1, 3], [1, 3])] = g
        self.x = F @ self.x
        self.P = F @ self.P @ F.T + Q
        self._limit()

    def update_position(self, xy, sigma, gate=4.0):
        """Blend in an (x, y) fix with noise `sigma` metres. Returns False if the fix was rejected as an outlier."""
        H = np.zeros((2, 4)); H[0, 0] = H[1, 1] = 1.0
        y = np.array([xy[0] - self.x[0], xy[1] - self.x[1]])
        S = H @ self.P @ H.T + np.eye(2) * sigma ** 2
        if gate and float(y @ np.linalg.solve(S, y)) > gate ** 2:
            return False
        K = self.P @ H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        self.P = (np.eye(4) - K @ H) @ self.P
        self.P = (self.P + self.P.T) / 2
        self._limit()
        return True

    def _limit(self):
        sp = math.hypot(self.x[2], self.x[3])
        if sp > self.vmax:
            self.x[2:] *= self.vmax / sp
        if self.bounds:
            for i in (0, 1):
                if self.x[i] < 0.0 or self.x[i] > self.bounds[i]:
                    self.x[i] = min(max(self.x[i], 0.0), self.bounds[i]); self.x[i + 2] = 0.0      # hit a wall: stop moving that way