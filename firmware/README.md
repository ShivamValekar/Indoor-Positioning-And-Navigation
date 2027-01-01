# firmware/

WHAT THIS FOLDER MUST HOLD: the code that runs ON the boards. Every board must end up producing exactly what the laptop expects
(docs/data-format.md, enforced by server/schema.py).

| Folder | Board | Job | Talks to |
|---|---|---|---|
| nrf52833_anchor/ | ER-BLE-V9.0 beacon (nRF52833) | only advertises an iBeacon packet every 100 ms | the tags (over the air) |
| nrf52833_tag/ | nRF52833 board (primary tag) | scans the anchors, averages RSSI, prints one JSON line per window over USB | laptop: server/ingest/serial_reader.py |
| esp32_tag/ | ESP32 | scans BLE + Wi-Fi, sends JSON over USB serial or UDP | laptop: serial_reader.py or udp_listener.py |

Shared rules (all three): iBeacon UUID, Major and anchor numbering are defined ONCE in nrf52833_anchor/include/anchor_config.h and must be copied to the
tag code. The anchor id reported to the laptop is the anchor's Bluetooth address and must equal `mac` in config/anchors.yaml.
STATUS: sample skeletons written against Zephyr (nRF Connect SDK) and Arduino-ESP32 2.x. They were NOT compiled here: build them on your machine and fix
small API differences of your SDK version.
