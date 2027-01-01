/**
 * mobile/android/.../WifiScanner.kt
 * WHAT IT MUST DO: keep the latest Wi-Fi scan (router address + RSSI) ready for the messages. Android allows only about 4 scans every 2 minutes
 *                  (Android 9+), so this returns the LAST result and only asks for a new scan now and then. iOS cannot do this at all.
 * DEPENDS ON: Android WifiManager (ACCESS_FINE_LOCATION, CHANGE_WIFI_STATE). USED BY: MainActivity (refresh occasionally), MessageBuilder (latest()).
 */
package com.ips.tag

import android.net.wifi.WifiManager

class WifiScanner(private val wifi: WifiManager) {
    fun refresh() { wifi.startScan() }                                           // result arrives later; throttled by Android
    fun latest(): Map<String, Int> = wifi.scanResults.associate { it.BSSID.uppercase() to it.level }
}
