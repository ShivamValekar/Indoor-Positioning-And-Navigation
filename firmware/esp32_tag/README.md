# firmware/esp32_tag

WHAT IT MUST DO: be the second tag type. Scan BLE anchors (same iBeacon filter as the nRF tag) AND Wi-Fi routers (address + RSSI), and send one JSON message per window
either over USB serial (115200 baud, one JSON per line) or over Wi-Fi as a UDP packet to the laptop. Wi-Fi scans are slow (about 2-3 s), so the last Wi-Fi result is re-sent
with every BLE message.
DEPENDS ON: PlatformIO + Arduino-ESP32 2.x (platformio.ini), include/config.h (tag id, transport, UUID, laptop address). File: src/main.cpp.
USED BY: server/ingest/serial_reader.py (settings `source: serial`) or server/ingest/udp_listener.py (`source: udp`, port 5005).
