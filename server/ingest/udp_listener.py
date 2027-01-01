"""server/ingest/udp_listener.py

UDP source: phone / ESP32 send one JSON message per datagram to this laptop over local Wi-Fi.

WHAT IT DOES
  Receives messages sent over the local Wi-Fi network (one JSON message per UDP packet) by a phone or ESP32, and parses them.

HOW IT CONNECTS TO THE REST
  - Uses: schema.py
  - Built by: ingest/__init__.py when `source: udp`
  - Sender: the phone app (mobile/) or ESP32 firmware (firmware/)
"""

from __future__ import annotations
import socket
import time
from server.schema import SchemaError, parse_message


class UdpSource:
    def __init__(self, host="0.0.0.0", port=5005):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((host, port))
        self.sock.settimeout(1.0)

    def drain(self):
        self.sock.setblocking(False)
        try:
            while True:
                self.sock.recvfrom(65535)
        except (BlockingIOError, OSError):
            pass
        self.sock.settimeout(1.0)

    def messages(self):
        while True:
            try:
                data, _addr = self.sock.recvfrom(65535)
            except socket.timeout:
                continue
            try:
                msg = parse_message(data)
            except SchemaError as e:
                print(f"[udp] bad message skipped: {e}")
                continue
            msg.ts = time.time()
            yield msg

    def close(self):
        self.sock.close()