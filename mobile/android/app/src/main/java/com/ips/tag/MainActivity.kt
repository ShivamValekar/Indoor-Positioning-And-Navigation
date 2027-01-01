/**
 * mobile/android/.../MainActivity.kt
 * WHAT IT MUST DO: ask for the permissions, start the BLE scan, and every REPORT_MS build a message from the BLE window + the latest Wi-Fi scan and send it.
 *                  (Later: show the live signal values on screen.)
 * DEPENDS ON: BleScanner, WifiScanner, MessageBuilder, UdpSender, Settings, AndroidManifest.xml permissions.
 * USED BY: Android (launcher activity). Sends to server/ingest/udp_listener.py.
 */
package com.ips.tag

import android.Manifest
import android.bluetooth.BluetoothManager
import android.content.Context
import android.net.wifi.WifiManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat

class MainActivity : AppCompatActivity() {
    private val handler = Handler(Looper.getMainLooper())
    private lateinit var ble: BleScanner
    private lateinit var wifi: WifiScanner
    private val builder = MessageBuilder()
    private val sender = UdpSender()
    private var ticks = 0

    private val loop = object : Runnable {
        override fun run() {
            if (ticks++ % 15 == 0) wifi.refresh()                                   // about every 3 s (Android throttles anyway)
            sender.send(builder.build(ble.snapshot(), wifi.latest()))
            handler.postDelayed(this, Settings.REPORT_MS)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.ACCESS_FINE_LOCATION), 1)
        ble = BleScanner((getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter)
        wifi = WifiScanner(applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager)
        // TODO: start only after the permission dialog is accepted (onRequestPermissionsResult).
        ble.start(); handler.post(loop)
    }

    override fun onDestroy() { handler.removeCallbacks(loop); ble.stop(); super.onDestroy() }
}
