# firmware/nrf52833_anchor/CMakeLists.txt
# WHAT IT MUST DO: tell the Zephyr build system this is an application made of src/main.c.
# DEPENDS ON: Zephyr / nRF Connect SDK (west). USED BY: `west build`.
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(ips_anchor)
target_include_directories(app PRIVATE include)
target_sources(app PRIVATE src/main.c)
