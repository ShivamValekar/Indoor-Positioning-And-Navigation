"""server/ingest/replay.py

Replays a recorded session from the database (offline testing, no hardware needed).

WHAT IT DOES
  Plays back a previously recorded session from the database as if it were live, so algorithms can be re-tried without going back to the room.

HOW IT CONNECTS TO THE REST
  - Uses: storage/db.py (`iter_readings`)
  - Used by: scripts/run_live.py --replay
"""

from __future__ import annotations
import time


class ReplaySource:
    def __init__(self, db, session_id, realtime=False, speed=1.0):
        self.db, self.session_id, self.realtime, self.speed = db, session_id, realtime, speed

    def messages(self):
        prev = None
        for msg in self.db.iter_readings(self.session_id):
            if self.realtime and prev is not None:
                time.sleep(max(0.0, (msg.ts - prev) / self.speed))
            prev = msg.ts
            yield msg

    def close(self):
        pass