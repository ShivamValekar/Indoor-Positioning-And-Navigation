"""tests/test_ekf.py

WHAT IT DOES
  Checks the Kalman filter reduces noise on a straight walk, stays inside the room and rejects wild fixes.

HOW IT CONNECTS TO THE REST
  - Tests: server/positioning/ekf.py
"""

import math
import random
from server.positioning.ekf import EKF


def test_ekf_beats_raw_noisy_fixes():
    rng, ekf = random.Random(1), EKF(sigma_a=0.3, vel_tau=1e6)
    raw, filt = [], []
    for i in range(200):
        t, truth = i * 0.1, (1.0 + i * 0.1, 3.0)                    # walking in a straight line at 1 m/s
        z = (truth[0] + rng.gauss(0, 1.0), truth[1] + rng.gauss(0, 1.0))
        if not ekf.ready:
            ekf.init(z, t)
        else:
            ekf.predict(t)
            ekf.update_position(z, 1.0)
        if i > 30:
            raw.append(math.dist(z, truth)); filt.append(math.dist(ekf.pos, truth))
    assert sum(filt) / len(filt) < 0.6 * sum(raw) / len(raw)


def test_ekf_stays_inside_room_and_ignores_outliers():
    ekf = EKF(bounds=(9.0, 7.0)); ekf.init((8.8, 3.0), 0.0)
    for i in range(1, 50):
        ekf.predict(i * 0.1); ekf.update_position((8.9, 3.0), 0.5)
    assert 0.0 <= ekf.pos[0] <= 9.0
    before = ekf.pos
    assert ekf.update_position((0.5, 6.5), 0.5) is False            # a wild fix is rejected
    assert math.dist(before, ekf.pos) < 0.1