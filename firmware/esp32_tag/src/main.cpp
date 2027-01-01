// firmware/esp32_tag/src/main.cpp
//
// WHAT IT MUST DO: every REPORT_MS: (1) scan BLE briefly and average the RSSI of our iBeacons, (2) attach the latest Wi-Fi scan (refreshed every few seconds),
//                  (3) build one JSON message in the format of docs/data-format.md and send it over serial or UDP.
// DEPENDS ON: Arduino-ESP32 (BLEDevice, WiFi, WiFiUdp), include/config.h.
// USED BY: the laptop: server/ingest/serial_reader.py or udp_listener.py, then server/schema.py validates every message.
// NOTE: the ESP32 has one radio. BLE scanning and Wi-Fi scanning cannot run at the same moment, so they are done one after the other.
// STATUS: sample code, not compiled here.
#include <Arduino.h>
#include <BLEDevice.h>
#include <BLEScan.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <map>
#include <string>
#include "config.h"

struct Acc { long sum = 0; int count = 0; };
static std::map<std::string, Acc> ble;              // anchor address -> running sum
static String wifiJson = "[]";                      // last Wi-Fi scan, already formatted
static uint32_t seqNo = 0, lastWifiMs = 0;
static WiFiUDP udp;

class OurBeacons : public BLEAdvertisedDeviceCallbacks {   // called for every advertising packet heard
  void onResult(BLEAdvertisedDevice d) override {
    std::string m = d.getManufacturerData();
    if (m.size() < 22 || (uint8_t)m[0] != 0x4C || (uint8_t)m[1] != 0x00 || (uint8_t)m[2] != 0x02 || (uint8_t)m[3] != 0x15) return;
    if (memcmp(m.data() + 4, IBEACON_UUID, 16) != 0) return;          // not one of our anchors
    std::string addr = d.getAddress().toString();
    for (auto &c : addr) c = toupper(c);
    Acc &a = ble[addr]; a.sum += d.getRSSI(); a.count++;
  }
};

static void scanWifi() {                                               // slow (2-3 s): call rarely
  int n = WiFi.scanNetworks(false, true);
  wifiJson = "[";
  for (int i = 0; i < n; i++) {
    if (i) wifiJson += ",";
    wifiJson += "{\"bssid\":\"" + WiFi.BSSIDstr(i) + "\",\"rssi\":" + String(WiFi.RSSI(i)) + "}";
  }
  wifiJson += "]";
  WiFi.scanDelete();
}

static void send(const String &line) {
#if USE_UDP
  udp.beginPacket(LAPTOP_IP, LAPTOP_PORT); udp.print(line); udp.endPacket();
#else
  Serial.println(line);                                                // one JSON per line
#endif
}

void setup() {
  Serial.begin(115200);
#if USE_UDP
  WiFi.mode(WIFI_STA); WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) delay(200);
#endif
  BLEDevice::init("");
  BLEScan *scan = BLEDevice::getScan();
  scan->setAdvertisedDeviceCallbacks(new OurBeacons(), true);          // true = keep duplicates (we want every packet)
  scan->setActiveScan(false);
}

void loop() {
  ble.clear();
  BLEDevice::getScan()->start(REPORT_MS / 1000.0, false);              // blocks for the window length
  BLEDevice::getScan()->clearResults();
  if (millis() - lastWifiMs > 3000) { scanWifi(); lastWifiMs = millis(); }
  String line = "{\"v\":1,\"tag_id\":\"" TAG_ID "\",\"source\":\"esp32\",\"seq\":" + String(seqNo++) + ",\"ble\":[";
  bool first = true;
  for (auto &kv : ble) {
    if (!first) line += ",";
    first = false;
    line += "{\"id\":\"" + String(kv.first.c_str()) + "\",\"rssi\":" + String((int)(kv.second.sum / kv.second.count)) + "}";
  }
  line += "],\"wifi\":" + wifiJson + ",\"rf_energy\":[]}";
  send(line);
}
