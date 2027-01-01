/* firmware/nrf52833_tag/src/ble_scan.c
 *
 * WHAT IT MUST DO: scan continuously (no duplicate filtering), keep only packets that are OUR iBeacons (manufacturer data 4C 00 02 15 + our UUID),
 *                  and add each packet's RSSI to a per-anchor sum so the report code can read an average per window.
 * DEPENDS ON: Zephyr Bluetooth API, src/ble_scan.h. USED BY: src/main.c (start), src/report.c (snapshot).
 * STATUS: sample code, not compiled here.
 */
#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/bluetooth/bluetooth.h>
#include "ble_scan.h"

static const uint8_t our_uuid[16] = {IBEACON_UUID};
struct slot { uint8_t addr[6]; int sum; int count; };
static struct slot table[MAX_ANCHORS];
static int used;
static K_MUTEX_DEFINE(lock);

static bool ad_cb(struct bt_data *d, void *user)          /* called for every AD structure of a packet */
{
	bool *match = user;
	if (d->type == BT_DATA_MANUFACTURER_DATA && d->data_len >= 22 &&
	    d->data[0] == 0x4C && d->data[1] == 0x00 && d->data[2] == 0x02 && d->data[3] == 0x15 &&
	    memcmp(&d->data[4], our_uuid, 16) == 0) {
		*match = true;
		return false;                                      /* stop parsing */
	}
	return true;
}

static void scan_cb(const bt_addr_le_t *addr, int8_t rssi, uint8_t type, struct net_buf_simple *buf)
{
	bool match = false;
	bt_data_parse(buf, ad_cb, &match);
	if (!match) {
		return;
	}
	k_mutex_lock(&lock, K_FOREVER);
	struct slot *s = NULL;
	for (int i = 0; i < used; i++) {
		if (memcmp(table[i].addr, addr->a.val, 6) == 0) { s = &table[i]; break; }
	}
	if (!s && used < MAX_ANCHORS) {
		s = &table[used++]; memcpy(s->addr, addr->a.val, 6); s->sum = 0; s->count = 0;
	}
	if (s) { s->sum += rssi; s->count++; }
	k_mutex_unlock(&lock);
}

int ble_scan_start(void)
{
	int err = bt_enable(NULL);
	if (err) { return err; }
	struct bt_le_scan_param p = {
		.type = BT_LE_SCAN_TYPE_PASSIVE, .options = BT_LE_SCAN_OPT_NONE,      /* NONE = do NOT filter duplicates */
		.interval = BT_GAP_SCAN_FAST_INTERVAL, .window = BT_GAP_SCAN_FAST_WINDOW,
	};
	return bt_le_scan_start(&p, scan_cb);
}

int ble_scan_snapshot(struct anchor_reading *out, int max)
{
	int n = 0;
	k_mutex_lock(&lock, K_FOREVER);
	for (int i = 0; i < used && n < max; i++) {
		if (table[i].count == 0) { continue; }
		for (int b = 0; b < 6; b++) { out[n].addr[b] = table[i].addr[5 - b]; }    /* Zephyr stores little endian */
		out[n].rssi_avg = table[i].sum / table[i].count;
		out[n].count = table[i].count;
		table[i].sum = 0; table[i].count = 0;                                        /* new window */
		n++;
	}
	k_mutex_unlock(&lock);
	return n;
}
