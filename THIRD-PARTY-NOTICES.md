# Third-party components

HA-Droid itself is licensed under the Apache License 2.0 (see `LICENSE`). The components below come from others and keep
their own licences.

## Shipped inside the APK

| Component | Licence | Source |
|---|---|---|
| **proot** (Termux variant), as a separate program `libproot.so` + `libproot-loader.so` | GPL-2.0-or-later | https://github.com/termux/proot – build recipe: https://github.com/termux/termux-packages/tree/master/packages/proot |
| **talloc** (`libtalloc.so`) | LGPL-3.0-or-later | https://talloc.samba.org – build recipe: https://github.com/termux/termux-packages/tree/master/packages/libtalloc |
| **libandroid-shmem** | BSD-3-Clause | https://github.com/termux/libandroid-shmem |
| **Apache Commons Compress** | Apache-2.0 | https://commons.apache.org/proper/commons-compress/ |
| **zstd-jni** (contains Zstandard) | BSD-2-Clause | https://github.com/luben/zstd-jni |
| **TensorFlow Lite** (runs the wake word models) | Apache-2.0 | https://github.com/tensorflow/tensorflow |
| **Audio preparation “micro frontend”** from TensorFlow Lite Micro, bundled by pymicro-features (`libmicrofrontend.so`) | Apache-2.0 | https://github.com/rhasspy/pymicro-features |
| ↳ contains: **KISS FFT** | BSD-3-Clause | https://github.com/mborgerding/kissfft |
| **Wake word models** (microWakeWord: “Hey Jarvis”, “Okay Nabu”, “Hey Mycroft”) | Apache-2.0 | https://github.com/esphome/micro-wake-word-models |
| **TinyASR** (speech recognition, in `tinyasr-cli`), source of the program in `localvoice/` | Apache-2.0 | https://github.com/dkaraush/tinyasr |
| **GNU C Library** (`assets/localvoice/lib`), unmodified from conda-forge | LGPL-2.1-or-later | https://www.gnu.org/software/libc/ – build recipe: https://github.com/conda-forge/linux-sysroot-feedstock |
| **GCC runtime** (`libstdc++`, `libgcc_s`), from conda-forge, debug information removed | GPL-3.0-or-later with GCC Runtime Library Exception | https://gcc.gnu.org – build recipe: https://github.com/conda-forge/ctng-compilers-feedstock |
| **Zigbee firmware for the ESP32-C6** (`zigbee-c6-factory.bin`), source in `firmware/` | MIT (based on: esp-coordinator) | https://github.com/tostmann/esp-coordinator – see `firmware/LICENSE`, `firmware/ORIGIN.md` |
| ↳ contains: ESP-IDF, NimBLE, Mbed TLS | Apache-2.0 | https://github.com/espressif/esp-idf |
| ↳ contains: esp-zigbee-lib, esp-zboss-lib (binary library only) | Espressif licence for the ZBOSS/Zigbee SDK | https://github.com/espressif/esp-zigbee-sdk, https://github.com/espressif/esp-zboss-lib |

### proot and talloc (GPL / LGPL): source code offer

proot is executed as a separate program; HA-Droid's own code is not linked against it.
proot, talloc and libandroid-shmem are shipped **unmodified** as built by the Termux project (https://packages.termux.dev).
`scripts/fetch-proot.sh` shows which packages are downloaded and how they are packed (only renaming, and adjusting the library
references with `patchelf`). The exact package versions of a build are recorded in `assets/licenses/proot-versions.txt` inside the
APK. Complete corresponding source code and build recipes are available at the URLs above; if you cannot obtain them there, open an
issue at https://github.com/hfraga-utad/HA-Droid and we will provide them.

Licence texts: https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt , https://www.gnu.org/licenses/lgpl-3.0.txt

## Downloaded on the device, not part of the APK

| Component | Licence | Source |
|---|---|---|
| **Home Assistant Core** (official container image, contains Alpine Linux and many other packages with their own licences) | Apache-2.0 | https://github.com/home-assistant/core – Image: `ghcr.io/home-assistant/home-assistant` |
| **TinyASR models** (local voice, only if switched on) | Apache-2.0 | https://github.com/dkaraush/tinyasr |
| **Silero VAD** (local voice) | MIT | https://github.com/snakers4/silero-vad |
| **sherpa-onnx** with ONNX Runtime (local voice), separate programs; contains **espeak-ng** | Apache-2.0 / MIT; espeak-ng: GPL-3.0-or-later | https://github.com/k2-fsa/sherpa-onnx, https://github.com/espeak-ng/espeak-ng |
| **FastConformer models** by NVIDIA NeMo (local voice) | see model card (mostly CC-BY-4.0) | https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models |
| **More wake words** (only if selected): ESPHome micro-wake-word-models, JohnnyPrimus Custom_V2_MicroWakeWords | Apache-2.0 | https://github.com/esphome/micro-wake-word-models, https://github.com/JohnnyPrimus/Custom_V2_MicroWakeWords |
| **More wake words**: Tater-Wake-Words, home-assistant-wakewords-collection | repository: MIT; not always stated for single models | https://github.com/TaterTotterson/Tater-Wake-Words, https://github.com/fwartner/home-assistant-wakewords-collection |
| **Wake word “Hey Dicio”** | GPL-3.0 (Dicio) | https://github.com/Stypox/dicio-android |
| **openWakeWord**, shared models (mel spectrum, features; only for wake words in this format) | Code Apache-2.0, included models according to the project CC-BY-NC-SA-4.0 | https://github.com/dscripka/openWakeWord |
| **Piper voices** (local voice) | differs per voice, included with the voice (`MODEL_CARD`); some are non-commercial only | https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models |
| **Zigbee2MQTT** (Alpine package) | GPL-3.0 | https://github.com/Koenkk/zigbee2mqtt |
| **Eclipse Mosquitto** (Alpine package) | EPL-2.0 / EDL-1.0 | https://github.com/eclipse-mosquitto/mosquitto |

The app downloads these directly from their publishers. HA-Droid does not distribute them itself.

## Trademarks

HA-Droid is an independent community project, not affiliated with, endorsed by or sponsored by Home Assistant, Nabu Casa or the
Open Home Foundation. “Home Assistant” is a trademark of its respective owner; the name is used only to describe what HA-Droid
works with.
