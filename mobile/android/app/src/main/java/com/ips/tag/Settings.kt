/**
 * mobile/android/.../Settings.kt
 * WHAT IT MUST DO: keep the few numbers that change between set-ups in one place.
 * DEPENDS ON: nothing. USED BY: BleScanner (UUID), UdpSender (laptop address), MessageBuilder (tag id).
 * The UUID must equal ANCHOR_UUID in firmware/nrf52833_anchor/include/anchor_config.h.
 */
package com.ips.tag

object Settings {
    const val TAG_ID = "phone01"
    const val LAPTOP_IP = "192.168.1.50"     // the laptop running the server
    const val LAPTOP_PORT = 5005             // settings.yaml -> udp.port
    const val REPORT_MS = 200L
    val IBEACON_UUID = intArrayOf(0x8F, 0x2B, 0x6F, 0x10, 0x3C, 0x4D, 0x4A, 0x55, 0x9B, 0x7E, 0x1F, 0x0A, 0x2C, 0x3D, 0x4E, 0x5F)
}
