/* firmware/nrf52833_tag/src/rf_energy.c
 *
 * WHAT IT MUST DO (later): measure raw 2.4 GHz energy at the centre of Wi-Fi channels 1, 6 and 11 (2412, 2437, 2462 MHz) with the nRF52833 radio
 *                          RSSI/energy-detect feature, so the laptop gets a second, Wi-Fi-related signal for its cross-check (server/positioning/fusion.py).
 * It cannot tell routers apart (no SSID/BSSID), and it covers 2.4 GHz only.
 * DEPENDS ON: src/rf_energy.h; the nRF radio peripheral (NRF_RADIO: FREQUENCY, RSSISTART, RSSISAMPLE) or Zephyr's 802.15.4 energy detection.
 * USED BY: src/report.c.
 * IMPORTANT: the radio is shared with the Bluetooth scanner. The sweep must run while scanning is paused (bt_le_scan_stop / bt_le_scan_start),
 *            otherwise the two fight over the radio. Keep it short (a few ms per channel).
 * STATUS: SKELETON. Returns 0 channels so the JSON contains "rf_energy":[] until you implement it.
 */
#include "rf_energy.h"

int rf_energy_sweep(struct rf_channel *out, int max)
{
	(void)out; (void)max;
	/* TODO: 1) pause the BLE scan  2) for each channel in {1, 6, 11}: set the radio frequency, start RX, trigger RSSI sampling,
	 *       read the peak/average  3) fill out[i] = {channel, rssi_dbm}  4) resume the scan  5) return the count */
	return 0;
}
