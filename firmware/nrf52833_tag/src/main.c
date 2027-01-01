/* firmware/nrf52833_tag/src/main.c
 *
 * WHAT IT MUST DO: start the scanner, then every REPORT_MS (100-200 ms) take the averages of the last window and print one JSON line.
 * DEPENDS ON: src/ble_scan.[ch], src/report.[ch], Zephyr kernel. USED BY: nobody: it is the firmware's entry point.
 * Output goes to the laptop: server/ingest/serial_reader.py (115200 baud, one JSON per line).
 */
#include <zephyr/kernel.h>
#include "ble_scan.h"
#include "report.h"

#define REPORT_MS 150

int main(void)
{
	if (ble_scan_start()) {
		printk("scan start failed\n");         /* not JSON: the laptop ignores lines that do not start with '{' */
		return 0;
	}
	struct anchor_reading readings[MAX_ANCHORS];
	while (1) {
		k_msleep(REPORT_MS);
		int n = ble_scan_snapshot(readings, MAX_ANCHORS);
		report_print(readings, n);              /* prints a line even if n == 0 (empty "ble" list) */
	}
	return 0;
}
