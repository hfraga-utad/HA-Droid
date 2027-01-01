#!/usr/bin/env bash
# Baut und holt, was die App für die lokale Sprache mitbringt (app/src/main/assets/localvoice):
#  - tinyasr-cli: kleines Programm um die Spracherkennung TinyASR (Quelltext in localvoice/, Apache-2.0)
#  - glibc und die GCC-Laufzeit aus conda-forge, unverändert: Das HA-Linux ist Alpine (musl), die
#    Programme brauchen glibc. Sie starten deshalb über den mitgebrachten Lader lib/ld-linux-aarch64.so.1
# Modelle, Stimmen und sherpa-onnx lädt erst das Gerät (hapocket/localvoice.py).
# Braucht: cargo mit rustup, python3 mit pip. Mit qemu-aarch64 wird das Ergebnis gleich geprüft.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/app/src/main/assets/localvoice"
LIC="$ROOT/app/src/main/assets/licenses"
TARGET=aarch64-unknown-linux-gnu
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# Zig dient nur als Linker für ARM64. Ein Argument, das rustc mitgibt, kennt er nicht.
python3 -m venv "$WORK/venv"
"$WORK/venv/bin/pip" install -q "ziglang==0.17.1" "zstandard==0.25.0"
cat > "$WORK/zcc" <<EOF
#!$WORK/venv/bin/python
import os, sys
args = [a for a in sys.argv[1:] if "fix-cortex-a53" not in a]
os.execv(sys.executable, [sys.executable, "-m", "ziglang", "cc", "-target", "aarch64-linux-gnu.2.28", *args])
EOF
chmod +x "$WORK/zcc"

[ -d "$(rustc --print target-libdir --target "$TARGET")" ] || rustup target add "$TARGET"
CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER="$WORK/zcc" \
  cargo build --release --locked --target "$TARGET" --manifest-path "$ROOT/localvoice/Cargo.toml"

rm -rf "$OUT"
mkdir -p "$OUT/lib" "$LIC"
cp "$ROOT/localvoice/target/$TARGET/release/tinyasr-cli" "$OUT/"

# Paket laden, Prüfsumme prüfen, auspacken
conda() {
  curl -fsSL "https://conda.anaconda.org/conda-forge/$1" -o "$WORK/p.conda"
  echo "$2  $WORK/p.conda" | sha256sum -c - >/dev/null
  rm -rf "$WORK/p"; mkdir -p "$WORK/p" "$WORK/root"
  python3 -m zipfile -e "$WORK/p.conda" "$WORK/p"
  "$WORK/venv/bin/python" -c 'import sys, zstandard; zstandard.ZstdDecompressor().copy_stream(sys.stdin.buffer, sys.stdout.buffer)' \
    < "$(ls "$WORK"/p/pkg-*.tar.zst)" | tar x -C "$WORK/root"
}
conda linux-aarch64/libgcc-16.2.0-h205dda4_10.conda 38a4745c743e4bb6b3bf2aaa8f9945674326389199f51c15d1ee870ea9efc1a3
conda linux-aarch64/libstdcxx-16.2.0-hef695bb_10.conda de463baacd0049a0f18818cddd40d3cedf5c2f979289284c5d67a87e7b3abbde
conda noarch/sysroot_linux-aarch64-2.39-ha02d93b_6.conda 8737a151e5ec41ef84295e35f7169c55104d3b1ad6724bd53a089e21d691a7fc

SYS="$WORK/root/aarch64-conda-linux-gnu/sysroot"
for lib in ld-linux-aarch64.so.1 libc.so.6 libm.so.6 libpthread.so.0 libdl.so.2 librt.so.1; do
  cp -L "$(find "$SYS" \( -type f -o -type l \) -name "$lib" | head -1)" "$OUT/lib/$lib"
done
cp -L "$WORK/root/lib/libstdc++.so.6" "$WORK/root/lib/libgcc_s.so.1" "$OUT/lib/"
# Fehlersuch-Angaben weglassen (23 MB → 2 MB)
STRIP="$(command -v aarch64-linux-gnu-strip || command -v llvm-strip || true)"
if [ -n "$STRIP" ]; then chmod u+w "$OUT"/lib/*; "$STRIP" --strip-unneeded "$OUT/lib/libstdc++.so.6" "$OUT/lib/libgcc_s.so.1"; fi
chmod 755 "$OUT/tinyasr-cli" "$OUT"/lib/*

ls -l "$OUT" "$OUT/lib"

# Probe: startet das Programm mit genau diesen Dateien?
QEMU="$(command -v qemu-aarch64 || command -v qemu-aarch64-static || true)"
if [ -n "$QEMU" ]; then
  MSG="$("$QEMU" "$OUT/lib/ld-linux-aarch64.so.1" --library-path "$OUT/lib" "$OUT/tinyasr-cli" 2>&1 || true)"
  echo "$MSG" | grep -q "Aufruf: tinyasr-cli" || { echo "tinyasr-cli startet nicht: $MSG"; exit 1; }
  echo "tinyasr-cli startet"
fi
