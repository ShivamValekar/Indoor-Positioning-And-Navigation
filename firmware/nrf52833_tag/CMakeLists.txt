# firmware/nrf52833_tag/CMakeLists.txt
# WHAT IT MUST DO: list the source files of the tag application for the Zephyr build.
# DEPENDS ON: Zephyr / nRF Connect SDK. USED BY: `west build`.
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(ips_tag)
target_sources(app PRIVATE src/main.c src/ble_scan.c src/report.c src/rf_energy.c)
