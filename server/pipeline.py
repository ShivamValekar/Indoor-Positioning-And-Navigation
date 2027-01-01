"""server/pipeline.py

Engine: one TagMessage in -> one Estimate out. This is the glue between all the algorithms.

WHAT IT DOES
  The conductor. `Engine.process(message)` runs one message through every step: median smoothing -> KNN fingerprint fix -> trilateration fix -> Wi-Fi cross-check -> position smoothing, and returns one `Estimate`.

HOW IT CONNECTS TO THE REST
  - Uses: preprocess/smoothing.py, positioning/knn.py, positioning/trilateration.py, positioning/fusion.py, models.py, config.py
  - Fed by: any source from ingest/ (simulator, serial, UDP, replay)
  - Used by: scripts/run_live.py, scripts/evaluate.py, ui/app.py, ui/app_tk.py, tests/test_end_to_end.py
  - Fingerprints come from storage/db.py (saved earlier by survey/collector.py)
"""

from __future__ import annotations
import time

from server.config import Context
from server.models import Estimate
from server.positioning.fusion import PositionSmoother, WifiCrossCheck
from server.positioning.knn import KNNLocator
from server.positioning.trilateration import Trilateration
from server.preprocess.smoothing import RssiSmoother
from server.schema import TagMessage


class Engine:
    def __init__(self, ctx: Context, fingerprints):
        s, pos = ctx.settings, ctx.settings["positioning"]
        self.floor = s["map"]["floor"]
        miss = pos["missing_rssi"]
        fps = [p for p in fingerprints if p.floor == self.floor]
        self.smoother = RssiSmoother(**s["smoothing"])
        self.pos_smoother = PositionSmoother(alpha=pos["position_smoothing_alpha"])
        self.knn = KNNLocator(fps, k=pos["knn"]["k"], prefixes=("ble:",), missing_rssi=miss,
                              min_match_keys=pos["knn"]["min_match_keys"])
        self.trilat = Trilateration([a for a in ctx.ble_anchors if a.floor == self.floor],
                                    (ctx.grid.width_m, ctx.grid.height_m), n=pos["path_loss_n"],
                                    **pos["trilateration"])
        wc = s["wifi_check"]
        self.wifi_check = None
        if wc["enabled"]:
            wifi_knn = KNNLocator(fps, k=wc["k"], prefixes=("wifi:", "rf:"), missing_rssi=miss,
                                  min_match_keys=2)
            if wifi_knn.ready:
                self.wifi_check = WifiCrossCheck(wifi_knn, wc["max_disagreement_m"])

    def reset(self):
        self.smoother.reset()
        self.pos_smoother.reset()

    def process(self, msg: TagMessage) -> Estimate:
        t0 = time.perf_counter()
        ts = msg.ts or time.time()
        feats = self.smoother.update(msg.features(), ts)
        knn = self.knn.locate(feats) if self.knn.ready else None
        tri = self.trilat.locate(feats)
        est = Estimate(ts=ts, floor=self.floor, knn=knn, trilat=tri,
                       n_ble=sum(1 for k in feats if k.startswith("ble:")))
        best = knn or tri
        if best is not None:
            est.method = best.method
            est.position = self.pos_smoother.update((best.x, best.y), ts)
            if self.wifi_check is not None:
                est.wifi_status, est.wifi_disagreement_m = self.wifi_check.check(est.position, feats)
        est.latency_ms = (time.perf_counter() - t0) * 1000.0
        return est