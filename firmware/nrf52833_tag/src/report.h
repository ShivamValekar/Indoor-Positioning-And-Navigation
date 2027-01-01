/* firmware/nrf52833_tag/src/report.h
 * WHAT IT MUST DO: declare the function that turns one window of readings into one JSON line on the console.
 * DEPENDS ON: src/ble_scan.h (struct anchor_reading). USED BY: src/main.c, implemented in src/report.c.
 */
#ifndef REPORT_H
#define REPORT_H
#include "ble_scan.h"
void report_print(const struct anchor_reading *r, int n);
#endif
