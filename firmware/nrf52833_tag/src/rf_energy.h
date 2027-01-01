/* firmware/nrf52833_tag/src/rf_energy.h
 * WHAT IT MUST DO: declare the optional Wi-Fi energy sweep (RSSI per Wi-Fi channel, no router identity).
 * DEPENDS ON: nothing. USED BY: src/report.c, implemented (as a skeleton) in src/rf_energy.c.
 */
#ifndef RF_ENERGY_H
#define RF_ENERGY_H
#define RF_MAX_CHANNELS 3          /* Wi-Fi channels 1, 6, 11 */
struct rf_channel { int wifi_channel; int rssi; };
int rf_energy_sweep(struct rf_channel *out, int max);   /* returns how many channels were measured */
#endif
