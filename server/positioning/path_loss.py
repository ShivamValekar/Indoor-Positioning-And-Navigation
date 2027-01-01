"""server/positioning/path_loss.py

Log-distance path loss model:  rssi = tx_power_1m - 10 * n * log10(d).

WHAT IT DOES
  The formula that links signal strength and distance (strength fades as you move away): rssi = strength_at_1m - 10 * n * log10(distance), and its inverse.

HOW IT CONNECTS TO THE REST
  - Used by: trilateration.py (strength -> distance), ingest/simulator.py (distance -> strength)
"""

import math


def rssi_to_distance(rssi: float, tx_power_1m: float, n: float) -> float:
    d = 10 ** ((tx_power_1m - rssi) / (10.0 * n))
    return min(max(d, 0.1), 50.0)


def distance_to_rssi(d: float, tx_power_1m: float, n: float) -> float:
    return tx_power_1m - 10.0 * n * math.log10(max(d, 0.1))