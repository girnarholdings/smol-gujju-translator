#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BLOOD_VER="0.0.26"
BLOOD_DIR="${BLOOD_INSTALL_DIR:-$HOME/.local/blood}"

if [ ! -x "$BLOOD_DIR/blood" ]; then
  echo "[blood] Installing official Blood v${BLOOD_VER} toolchain into ${BLOOD_DIR}..."
  platform="$(uname -sm)"
  case "$platform" in
    "Linux x86_64") host="linux-x86_64" ;;
    "Linux aarch64") host="linux-arm64" ;;
    "Darwin arm64") host="macos-arm64" ;;
    *) echo "Unsupported platform for prebuilt Blood v${BLOOD_VER}: $platform" >&2; exit 1 ;;
  esac
  mkdir -p "$(dirname "$BLOOD_DIR")"
  tmp="$(mktemp -d "${BLOOD_DIR}.XXXXXX")"
  trap 'rm -rf "$tmp" || :' EXIT
  archive="blood-${BLOOD_VER}-${host}.tar.gz"
  base="https://github.com/anomalyco/blood/releases/download/v${BLOOD_VER}"
  curl -fsSL "$base/$archive" -o "$tmp/$archive"
  curl -fsSL "$base/SHA256SUMS.txt" -o "$tmp/SHA256SUMS.txt"
  (
    cd -- "$tmp"
    grep "  ${archive}\$" SHA256SUMS.txt > archive.sha256
    if command -v sha256sum >/dev/null 2>&1; then
      sha256sum -c archive.sha256
    else
      shasum -a 256 -c archive.sha256
    fi
  )
  mkdir -m 0755 "$tmp/install"
  tar -xzf "$tmp/$archive" -C "$tmp/install"
  mv "$tmp/install" "$BLOOD_DIR"
fi

export PATH="$BLOOD_DIR:$PATH"
echo "[blood] Toolchain: $(blood --version)"

cd "$SCRIPT_DIR"
mkdir -p bin

echo "[blood] Type-checking & running unit tests on modular dual-voice package..."
blood check
blood test

echo "[blood] Building size-optimized dual-voice native CLI (--opt z --lto full)..."
blood build --release --opt z --lto full -o bin/smol_gujju_tts
strip -s bin/smol_gujju_tts 2>/dev/null || strip bin/smol_gujju_tts

echo "[blood] Building speed-optimized dual-voice native CLI (--opt 3 --lto full)..."
blood build --release --opt 3 --lto full -o bin/smol_gujju_tts_fast
strip -s bin/smol_gujju_tts_fast 2>/dev/null || strip bin/smol_gujju_tts_fast

if command -v wasm-ld >/dev/null 2>&1; then
  echo "[blood] Building browser-ready dual-voice WebAssembly WASI module (smol_gujju_tts.wasm)..."
  blood build smol_gujju_tts.wasi.main --release --opt z --lto full --target wasm32-wasi -o bin/smol_gujju_tts.wasm
  gzip -9 -n -c bin/smol_gujju_tts.wasm > bin/smol_gujju_tts.wasm.gz
  blood build smol_gujju_tts.wasi.main --release --opt 3 --lto full --target wasm32-wasi -o bin/smol_gujju_tts_opt3.wasm
  gzip -9 -n -c bin/smol_gujju_tts_opt3.wasm > bin/smol_gujju_tts_opt3.wasm.gz
fi

echo "[blood] Building sub-20.7KB single-file compact edition (native + WebAssembly WASI)..."
(
  cd "$SCRIPT_DIR/compact"
  blood check
  blood build --release --opt z --lto full -o ../bin/gu_female_compact
  strip -s ../bin/gu_female_compact 2>/dev/null || strip ../bin/gu_female_compact
  if command -v wasm-ld >/dev/null 2>&1; then
    blood build --release --opt z --lto full --target wasm32-wasi -o ../bin/gu_female.wasm
    gzip -9 -n -c ../bin/gu_female.wasm > ../bin/gu_female.wasm.gz
  fi
)

echo "[blood] Build complete:"
ls -lh "$SCRIPT_DIR/compact/main.blood" "$SCRIPT_DIR"/bin/*
