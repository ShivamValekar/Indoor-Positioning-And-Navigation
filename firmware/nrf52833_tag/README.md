# firmware/nrf52833_tag

WHAT IT MUST DO: be the primary tag. Scan the anchors continuously, average the RSSI of every anchor over a short window (100-200 ms) and print ONE JSON line per
window over USB serial (115200 baud) in the format of docs/data-format.md. No maths, no position: the laptop does that.
DEPENDS ON: nRF Connect SDK (Zephyr), the UUID/Major defined in ../nrf52833_anchor/include/anchor_config.h. Files: src/main.c (loop), src/ble_scan.[ch] (scanner + table),
src/report.[ch] (JSON line), src/rf_energy.[ch] (optional Wi-Fi channel energy, skeleton).
USED BY: server/ingest/serial_reader.py reads the lines; server/schema.py validates them. Set `source: serial` and the port in config/settings.yaml.
