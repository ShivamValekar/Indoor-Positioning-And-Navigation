/* firmware/nrf52833_tag/src/ble_scan.h
 * WHAT IT MUST DO: declare the scanner interface: start scanning, take a snapshot of the per-anchor averages and reset the window.
 * DEPENDS ON: nothing. USED BY: src/main.c, src/report.c, implemented in src/ble_scan.c.
 * The UUID must equal ANCHOR_UUID in ../nrf52833_anchor/include/anchor_config.h.
 */
#ifndef BLE_SCAN_H
#define BLE_SCAN_H
#include <stdint.h>

#define MAX_ANCHORS 16
#define IBEACON_UUID 0x8F, 0x2B, 0x6F, 0x10, 0x3C, 0x4D, 0x4A, 0x55, 0x9B, 0x7E, 0x1F, 0x0A, 0x2C, 0x3D, 0x4E, 0x5F

struct anchor_reading {
	uint8_t addr[6];   /* Bluetooth address, most significant byte first (for printing) */
	int rssi_avg;      /* rounded average RSSI of this window, dBm */
	int count;         /* how many packets were heard in the window */
};

int ble_scan_start(void);                                  /* returns 0 on success */
int ble_scan_snapshot(struct anchor_reading *out, int max); /* copy the window, clear it, return how many anchors were heard */
#endif
