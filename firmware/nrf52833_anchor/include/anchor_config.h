/* firmware/nrf52833_anchor/include/anchor_config.h
 *
 * WHAT IT MUST DO: hold every number that differs between anchors or must match the rest of the system, in one place.
 * DEPENDS ON: nothing.
 * USED BY: src/main.c. The UUID, MAJOR and measured power must be copied into firmware/nrf52833_tag/src/ble_scan.h and
 *          firmware/esp32_tag/include/config.h; the measured power must equal tx_power_1m in config/anchors.yaml.
 */
#ifndef ANCHOR_CONFIG_H
#define ANCHOR_CONFIG_H

/* One UUID for the whole project (made up; change it once, everywhere). */
#define ANCHOR_UUID 0x8F, 0x2B, 0x6F, 0x10, 0x3C, 0x4D, 0x4A, 0x55, \
                    0x9B, 0x7E, 0x1F, 0x0A, 0x2C, 0x3D, 0x4E, 0x5F
#define ANCHOR_MAJOR 1              /* room / area number */
#define ANCHOR_MINOR 1              /* <-- the anchor number: 1, 2, 3, 4 ... (the only thing you change per board) */
#define ANCHOR_MEASURED_POWER_DBM (-59)   /* RSSI at 1 m, measure it with your tag */
#define ANCHOR_INTERVAL_MS 100      /* 100 ms while developing; 250-500 ms later to save the coin cell */

#endif
