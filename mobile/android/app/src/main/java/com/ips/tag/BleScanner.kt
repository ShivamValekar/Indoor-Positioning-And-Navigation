/**
 * mobile/android/.../BleScanner.kt
 * WHAT IT MUST DO: scan BLE continuously at low-latency, keep only packets that are OUR iBeacons (manufacturer data 0x004C: 02 15 + our UUID), and collect
 *                  a running average RSSI per anchor. `snapshot()` returns the averages of the current window and starts a new one.
 * DEPENDS ON: Settings (UUID), Android BluetoothLeScanner (needs BLUETOOTH_SCAN + location permission).
 * USED BY: MainActivity (start + snapshot every 200 ms); the result goes to MessageBuilder.
 * Anchor id = the device address (Android shows the real address of beacons that use a static address).
 */
package com.ips.tag

import android.bluetooth.BluetoothAdapter
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings

class BleScanner(private val adapter: BluetoothAdapter) {
    private val sums = HashMap<String, Pair<Int, Int>>()          // address -> (sum, count)

    private val callback = object : ScanCallback() {
        override fun onScanResult(type: Int, r: ScanResult) {
            val m = r.scanRecord?.getManufacturerSpecificData(0x004C) ?: return
            if (m.size < 22 || m[0].toInt() != 0x02 || m[1].toInt() != 0x15) return
            for (i in 0 until 16) if ((m[2 + i].toInt() and 0xFF) != Settings.IBEACON_UUID[i]) return     // someone else's beacon
            synchronized(sums) {
                val (s, c) = sums[r.device.address] ?: Pair(0, 0)
                sums[r.device.address] = Pair(s + r.rssi, c + 1)
            }
        }
    }

    fun start() {
        val s = ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).setReportDelay(0).build()
        adapter.bluetoothLeScanner.startScan(null, s, callback)
    }

    fun stop() = adapter.bluetoothLeScanner.stopScan(callback)

    fun snapshot(): Map<String, Int> = synchronized(sums) {
        val out = sums.mapValues { it.value.first / it.value.second }
        sums.clear()
        out
    }
}
