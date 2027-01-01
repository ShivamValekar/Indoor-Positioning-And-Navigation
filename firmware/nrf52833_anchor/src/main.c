/* firmware/nrf52833_anchor/src/main.c
 *
 * WHAT IT MUST DO: start Bluetooth and advertise the iBeacon packet forever (non-connectable, fixed address, all three advertising
 *                  channels). Nothing else: no connections, no data exchange, no scan response.
 * DEPENDS ON: Zephyr Bluetooth API, include/anchor_config.h, prj.conf.
 * USED BY: the tags' scanners (they filter on the same UUID) and config/anchors.yaml (the anchor's address is its id).
 * STATUS: sample code, not compiled here.
 */
#include <zephyr/kernel.h>
#include <zephyr/bluetooth/bluetooth.h>
#include "anchor_config.h"

#define ADV_UNITS ((ANCHOR_INTERVAL_MS * 1000) / 625)   /* advertising interval in 0.625 ms units: 100 ms -> 160 */

static const struct bt_data ad[] = {
	BT_DATA_BYTES(BT_DATA_FLAGS, (BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR)),          /* 02 01 06 */
	BT_DATA_BYTES(BT_DATA_MANUFACTURER_DATA,
		0x4C, 0x00, 0x02, 0x15,                                                    /* Apple id + iBeacon type/length */
		ANCHOR_UUID,
		(ANCHOR_MAJOR >> 8), (ANCHOR_MAJOR & 0xFF),
		(ANCHOR_MINOR >> 8), (ANCHOR_MINOR & 0xFF),
		(uint8_t)ANCHOR_MEASURED_POWER_DBM),                                       /* 0xC5 = -59 dBm */
};

int main(void)
{
	int err = bt_enable(NULL);
	if (err) {
		printk("Bluetooth init failed (%d)\n", err);
		return 0;
	}
	/* no CONNECTABLE / SCANNABLE option => ADV_NONCONN_IND; USE_IDENTITY => the same address after every reboot */
	err = bt_le_adv_start(BT_LE_ADV_PARAM(BT_LE_ADV_OPT_USE_IDENTITY, ADV_UNITS, ADV_UNITS, NULL),
			      ad, ARRAY_SIZE(ad), NULL, 0);
	if (err) {
		printk("Advertising failed (%d)\n", err);
		return 0;
	}
	printk("anchor minor %d advertising\n", ANCHOR_MINOR);
	return 0;   /* the Bluetooth controller keeps advertising in the background */
}
