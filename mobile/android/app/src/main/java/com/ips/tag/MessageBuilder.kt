/**
 * mobile/android/.../MessageBuilder.kt
 * WHAT IT MUST DO: turn the readings into the one message format of docs/data-format.md:
 *   {"v":1,"tag_id":..,"source":"phone","seq":N,"ble":[{"id","rssi"}],"wifi":[{"bssid","rssi"}],"rf_energy":[]}
 * DEPENDS ON: Settings (tag id), the maps from BleScanner.snapshot() and WifiScanner.latest(). USED BY: MainActivity -> UdpSender.
 * The laptop (server/schema.py) rejects anything that differs from this format.
 */
package com.ips.tag

import org.json.JSONArray
import org.json.JSONObject

class MessageBuilder {
    private var seq = 0

    fun build(ble: Map<String, Int>, wifi: Map<String, Int>): String {
        fun list(m: Map<String, Int>, key: String) = JSONArray().also { a -> m.forEach { (k, v) -> a.put(JSONObject().put(key, k).put("rssi", v)) } }
        return JSONObject()
            .put("v", 1).put("tag_id", Settings.TAG_ID).put("source", "phone").put("seq", seq++)
            .put("ble", list(ble, "id")).put("wifi", list(wifi, "bssid")).put("rf_energy", JSONArray())
            .toString()
    }
}
