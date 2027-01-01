# mobile/android

WHAT IT MUST DO: an Android app that every 200 ms sends one message (BLE anchors heard + latest Wi-Fi scan) to the laptop by UDP. Skeleton only: the files below have
the structure and the key API calls; the Android Studio project files (build.gradle, themes) are generated when you create the project and are not included.

| File (app/src/main/java/com/ips/tag/) | Job | Depends on |
|---|---|---|
| Settings.kt | tag id, laptop IP/port, iBeacon UUID | - |
| BleScanner.kt | scan, keep our iBeacons, average RSSI per anchor | Settings |
| WifiScanner.kt | latest Wi-Fi scan (BSSID + RSSI) | - |
| MessageBuilder.kt | builds the JSON of docs/data-format.md | BleScanner, WifiScanner output |
| UdpSender.kt | sends a packet to the laptop | Settings |
| MainActivity.kt | permissions + the 200 ms loop that ties all of the above together | all |

USED BY: server/ingest/udp_listener.py (laptop side). Test the laptop side first with ../udp_sender_demo.py.
