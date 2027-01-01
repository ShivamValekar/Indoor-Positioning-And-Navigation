// firmware/esp32_tag/include/config.h
//
// WHAT IT MUST DO: hold the settings that change between set-ups, so main.cpp never needs editing.
// DEPENDS ON: nothing. USED BY: src/main.cpp.
// The UUID must equal ANCHOR_UUID in ../nrf52833_anchor/include/anchor_config.h. UDP target = the laptop running scripts/run_ui.py / run_live.py (settings.yaml `udp.port`).
#pragma once

#define TAG_ID "esp01"
#define USE_UDP 0                                   // 0 = JSON lines over USB serial, 1 = UDP packets over Wi-Fi
#define WIFI_SSID "your-network"                    // only needed when USE_UDP = 1
#define WIFI_PASSWORD "your-password"
#define LAPTOP_IP "192.168.1.50"
#define LAPTOP_PORT 5005
#define REPORT_MS 200
static const uint8_t IBEACON_UUID[16] = {0x8F,0x2B,0x6F,0x10,0x3C,0x4D,0x4A,0x55,0x9B,0x7E,0x1F,0x0A,0x2C,0x3D,0x4E,0x5F};
