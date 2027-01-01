"""server/ingest/serial_reader.py

USB-serial source (nRF52833 / ESP32 tag). The tag prints ONE JSON message per line.

WHAT IT DOES
  Reads messages from a real tag connected by USB cable. The tag prints one JSON message per line; this file parses each line and adds a laptop timestamp.

HOW IT CONNECTS TO THE REST
  - Uses: schema.py, the `pyserial` library
  - Built by: ingest/__init__.py when `source: serial`
  - Firmware that must produce the lines: firmware/ (to be written)
"""

from __future__ import annotations
import time
from server.schema import SchemaError, parse_message


class SerialSource:
    def __init__(self, port, baud=115200):
        import serial                         # imported here so tests don't need pyserial/hardware
        self.ser = serial.Serial(port, baud, timeout=1)

    def drain(self):
        self.ser.reset_input_buffer()

    def messages(self):
        while True:
            line = self.ser.readline().decode("utf-8", errors="ignore").strip()
            if not line.startswith("{"):      # ignore boot logs / debug prints
                continue
            try:
                msg = parse_message(line)
            except SchemaError as e:
                print(f"[serial] bad message skipped: {e}")
                continue
            msg.ts = time.time()
            yield msg

    def close(self):
        self.ser.close()