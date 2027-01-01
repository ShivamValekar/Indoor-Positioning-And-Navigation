"""server/survey/collector.py

Fingerprint survey: stand somewhere, record for a few seconds, store the average RSSI per signal.

WHAT IT DOES
  Records fingerprints: stand at a known spot, listen for a few seconds, store the average strength of every signal. `survey_grid_sim` does this automatically over the whole simulated room.

HOW IT CONNECTS TO THE REST
  - Uses: a message source from ingest/ (real tag or simulator), schema.py
  - Saves through: storage/db.py (`save_fingerprint`)
  - Used by: scripts/run_survey.py, scripts/evaluate.py (indirectly via the database), experiments, tests/test_end_to_end.py
"""

from __future__ import annotations
import math
import time
from collections import defaultdict


def collect_fingerprint(messages, duration_s=10, max_messages=100, min_samples=3):
    """Pulls messages until duration or max_messages is reached.
    Returns ({key: (mean, std, n)}, n_messages)."""
    samples, n_msgs, t0 = defaultdict(list), 0, time.time()
    for msg in messages:
        n_msgs += 1
        for key, rssi in msg.features().items():
            samples[key].append(rssi)
        if n_msgs >= max_messages or time.time() - t0 >= duration_s:
            break
    feats = {}
    for key, vals in samples.items():
        if len(vals) < min_samples:
            continue
        mean = sum(vals) / len(vals)
        std = math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals))
        feats[key] = (mean, std, len(vals))
    return feats, n_msgs


def survey_grid_sim(db, source, grid, floor, spacing_m, duration_s, max_messages, min_samples, log=print):
    """Automatic survey for the simulator: visits a grid of free points and records each one."""
    it, count, y = source.messages(), 0, spacing_m / 2
    while y < grid.height_m:
        x = spacing_m / 2
        while x < grid.width_m:
            if grid.is_free(*grid.world_to_cell(x, y)):
                source.set_position(x, y)
                feats, n = collect_fingerprint(it, duration_s, max_messages, min_samples)
                count += 1
                db.save_fingerprint(f"S{count}", x, y, floor, feats, n)
            x += spacing_m
        y += spacing_m
    log(f"surveyed {count} points")
    return count