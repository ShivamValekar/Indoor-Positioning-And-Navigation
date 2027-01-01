"""server/ingest/simulator.py

Pretends to be a tag. Lets you develop everything before any hardware works.

WHAT IT DOES
  Pretends to be a tag walking in the room. For each beacon it computes a realistic fake signal strength: strength at 1 m, minus a drop with distance, minus 3 dB per obstacle in the way, plus random wobble; it also drops some readings. Used to test everything before hardware exists.

HOW IT CONNECTS TO THE REST
  - Uses: positioning/path_loss.py (distance formula), navigation/grid_map.py (counts obstacles on the line), schema.py (TagMessage), config.py (beacon/router positions, sim settings)
  - Used by: ingest/__init__.py, survey/collector.py (auto survey moves the fake tag), scripts/poster_experiments.py, scripts/table62_experiment.py, tests/
"""

from __future__ import annotations
import math
import random
import time

from server.positioning.path_loss import distance_to_rssi
from server.schema import TagMessage


class SimulatedTag:
    def __init__(self, pos, speed=1.0):
        self.pos, self.target, self.speed = tuple(pos), None, speed

    def step(self, dt):
        if self.target is None:
            return
        dx, dy = self.target[0] - self.pos[0], self.target[1] - self.pos[1]
        dist = math.hypot(dx, dy)
        move = self.speed * dt
        if dist <= move:
            self.pos, self.target = tuple(self.target), None
        else:
            self.pos = (self.pos[0] + dx / dist * move, self.pos[1] + dy / dist * move)


class SimulatedSource:
    def __init__(self, ble_anchors, wifi_aps, grid=None, rate_hz=10, realtime=True, seed=None,
                 noise_db=3.0, wifi_noise_db=4.0, wall_loss_db=3.0, path_loss_n=2.7, drop_prob=0.1,
                 wifi_mode="scan", start=(4.5, 3.5), tag_id="sim01"):
        self.ble, self.wifi, self.grid = ble_anchors, wifi_aps, grid
        self.rate_hz, self.realtime = rate_hz, realtime
        self.rng = random.Random(seed)
        self.noise, self.wifi_noise, self.wall_loss = noise_db, wifi_noise_db, wall_loss_db
        self.n, self.drop_prob, self.wifi_mode, self.tag_id = path_loss_n, drop_prob, wifi_mode, tag_id
        self.tag = SimulatedTag(start)
        self.clock, self.seq = time.time(), 0

    @classmethod
    def from_context(cls, ctx, realtime=True, seed=None):
        return cls(ctx.ble_anchors, ctx.wifi_aps, ctx.grid, realtime=realtime, seed=seed, **ctx.settings["sim"])

    def set_position(self, x, y):
        self.tag.pos, self.tag.target = (x, y), None

    def _rssi(self, ap, tx, sigma):
        d = math.hypot(self.tag.pos[0] - ap.x, self.tag.pos[1] - ap.y)
        walls = self.grid.obstacles_between((ap.x, ap.y), self.tag.pos) if self.grid else 0
        return distance_to_rssi(d, tx, self.n) - self.wall_loss * walls + self.rng.gauss(0, sigma)

    def measure(self) -> TagMessage:
        self.seq += 1
        msg = TagMessage(tag_id=self.tag_id, source="sim", seq=self.seq, ts=self.clock)
        for a in self.ble:
            r = self._rssi(a, a.tx_power_1m, self.noise)
            if r > -95 and self.rng.random() > self.drop_prob:
                msg.ble[a.mac.upper()] = round(r)
        if self.wifi_mode in ("scan", "both"):
            for w in self.wifi:
                r = self._rssi(w, w.tx_power_1m, self.wifi_noise)
                if r > -95:
                    msg.wifi[w.bssid.upper()] = round(r)
        if self.wifi_mode in ("energy", "both"):
            for ch in (1, 6, 11):    # what an nRF52833 energy sweep would report
                mw = 10 ** (-95 / 10) + sum(10 ** (self._rssi(w, w.tx_power_1m, self.wifi_noise) / 10)
                                            for w in self.wifi if w.channel == ch)
                msg.rf_energy[ch] = round(10 * math.log10(mw))
        return msg

    def messages(self):
        dt = 1.0 / self.rate_hz
        while True:
            self.tag.step(dt)
            self.clock += dt
            yield self.measure()
            if self.realtime:
                time.sleep(dt)

    def close(self):
        pass