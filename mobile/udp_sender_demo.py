"""mobile/udp_sender_demo.py

WHAT IT MUST DO: behave like the phone app for testing. Send fake tag messages as UDP packets to the laptop, so server/ingest/udp_listener.py
and the whole pipeline can be tried without any phone or board.   python mobile/udp_sender_demo.py --host 127.0.0.1 --seconds 5

DEPENDS ON: Python standard library only (on purpose: a phone has no `server` package). The beacon ids below must equal `mac` in config/anchors.yaml.
USED BY: you, together with `source: udp` in config/settings.yaml and scripts/run_live.py (or run_ui.py) running on the laptop.
"""
import argparse
import json
import random
import socket
import time

ANCHORS = {"AA:BB:CC:00:00:01": -60, "AA:BB:CC:00:00:02": -72, "AA:BB:CC:00:00:03": -75, "AA:BB:CC:00:00:04": -82}   # id -> typical RSSI

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=5005)
    ap.add_argument("--seconds", type=float, default=5); ap.add_argument("--rate", type=float, default=5)
    a = ap.parse_args()
    sock, seq, end = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), 0, time.time() + a.seconds
    while time.time() < end:
        msg = {"v": 1, "tag_id": "phone01", "source": "phone", "seq": seq,
               "ble": [{"id": k, "rssi": int(v + random.gauss(0, 3))} for k, v in ANCHORS.items() if random.random() > 0.1], "wifi": [], "rf_energy": []}
        sock.sendto(json.dumps(msg).encode(), (a.host, a.port)); seq += 1
        time.sleep(1 / a.rate)
    print(f"sent {seq} messages to {a.host}:{a.port}")
