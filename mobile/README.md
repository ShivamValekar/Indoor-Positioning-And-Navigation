# mobile/

WHAT THIS FOLDER MUST HOLD: the phone tag. The phone scans BLE anchors (and, on Android, Wi-Fi routers), builds the same JSON message as the boards and sends it as
ONE UDP packet per window to the laptop (port 5005). The laptop cannot tell a phone from a board: same format (docs/data-format.md), same checks (server/schema.py).

| Path | Purpose |
|---|---|
| android/ | Kotlin app skeleton (see android/README.md) |
| udp_sender_demo.py | WORKING stand-in for the phone: sends fake UDP messages so you can test the laptop side today |

DEPENDS ON: Android Studio (for android/), Python 3 (for the demo). USED BY: server/ingest/udp_listener.py receives the packets (settings.yaml `source: udp`).
iPhone note: iOS never shows a beacon's Bluetooth address and cannot scan Wi-Fi. An iOS tag would have to identify anchors by Major:Minor from the iBeacon packet.
