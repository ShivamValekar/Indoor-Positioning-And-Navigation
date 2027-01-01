/**
 * mobile/android/.../UdpSender.kt
 * WHAT IT MUST DO: send one message as one UDP packet to the laptop. Network calls must not run on the main thread, so it uses a background executor.
 * DEPENDS ON: Settings (laptop address). USED BY: MainActivity. Received by server/ingest/udp_listener.py.
 */
package com.ips.tag

import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.util.concurrent.Executors

class UdpSender {
    private val socket = DatagramSocket()
    private val io = Executors.newSingleThreadExecutor()
    private val address = InetAddress.getByName(Settings.LAPTOP_IP)

    fun send(json: String) = io.execute {
        val bytes = json.toByteArray()
        socket.send(DatagramPacket(bytes, bytes.size, address, Settings.LAPTOP_PORT))
    }
}
