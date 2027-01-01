/* firmware/nrf52833_tag/src/report.c
 *
 * WHAT IT MUST DO: print exactly ONE line per call, in the message format the laptop accepts (docs/data-format.md):
 *   {"v":1,"tag_id":"tag01","source":"nrf52833","seq":N,"ble":[{"id":"AA:BB:CC:00:00:01","rssi":-67},...],"rf_energy":[...]}
 * Nothing else may start with '{' on the console (the laptop ignores other lines).
 * DEPENDS ON: src/report.h, src/ble_scan.h, src/rf_energy.h. USED BY: src/main.c.
 * The `id` must equal `mac` in config/anchors.yaml; `seq` goes up by one per line so the laptop can see lost lines.
 */
#include <zephyr/kernel.h>
#include "report.h"
#include "rf_energy.h"

#define TAG_ID "tag01"

void report_print(const struct anchor_reading *r, int n)
{
	static uint32_t seq;
	printk("{\"v\":1,\"tag_id\":\"%s\",\"source\":\"nrf52833\",\"seq\":%u,\"ble\":[", TAG_ID, (unsigned)seq++);
	for (int i = 0; i < n; i++) {
		printk("%s{\"id\":\"%02X:%02X:%02X:%02X:%02X:%02X\",\"rssi\":%d}", i ? "," : "",
		       r[i].addr[0], r[i].addr[1], r[i].addr[2], r[i].addr[3], r[i].addr[4], r[i].addr[5], r[i].rssi_avg);
	}
	printk("],\"rf_energy\":[");
	struct rf_channel e[RF_MAX_CHANNELS];
	int m = rf_energy_sweep(e, RF_MAX_CHANNELS);       /* 0 while the sweep is not implemented: the list is simply empty */
	for (int i = 0; i < m; i++) {
		printk("%s{\"ch\":%d,\"rssi\":%d}", i ? "," : "", e[i].wifi_channel, e[i].rssi);
	}
	printk("]}\n");
}
