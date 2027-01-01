# Firmware for the ESP32-C6 (Zigbee coordinator)

Based on https://github.com/tostmann/esp-coordinator (MIT licence, see LICENSE), state `7843c5d`, version 1.5.80. Taken over:
`main/`, `CMakeLists.txt`, `partitions.csv`, `sdkconfig.defaults`, `version.txt`, `build_number.txt`.

Added: a Bluetooth link to the phone next to USB (`main/ble_link.cpp`).

GitHub Actions builds it with ESP-IDF (Docker image `espressif/idf`), target `esp32c6`. The finished image
(`zigbee-c6-factory.bin`, from address 0x0) is included in the app. Never burn eFuses.
