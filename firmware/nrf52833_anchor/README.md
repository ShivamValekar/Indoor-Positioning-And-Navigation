# firmware/nrf52833_anchor

WHAT IT MUST DO: make an ER-BLE-V9.0 board advertise a non-connectable iBeacon packet (UUID, Major, Minor = anchor number, measured power at 1 m)
every 100 ms on channels 37/38/39, forever, with the same TX power on every anchor.
DEPENDS ON: nRF Connect SDK (Zephyr). Files: CMakeLists.txt, prj.conf, include/anchor_config.h (the only file you edit per anchor), src/main.c.
USED BY: the tags (nrf52833_tag, esp32_tag, mobile) listen to this packet; the laptop learns the anchor's address from it and lists it in config/anchors.yaml.

Per anchor: set ANCHOR_MINOR (1..4) in include/anchor_config.h, flash, read the board's address with the nRF Connect phone app, copy it into `mac:` in config/anchors.yaml.
Calibrate: measure the RSSI at 1 m with your tag, put it in ANCHOR_MEASURED_POWER_DBM and in `tx_power_1m` of config/anchors.yaml.
Build: west build -b nrf52833dk/nrf52833 (ER-BLE-V9.0 needs a board overlay or the DK as a stand-in), flash: west flash.
