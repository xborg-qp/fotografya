#!/usr/bin/env bash
# Fotografya gelistirme ortami: tasinabilir CPython 3.12 + gerekli paketler.
# Son kullanicilar bu dosyayi calistirmaz; release paketinde runtime/ hazir gelir.
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"

PBS_RELEASE="20261124"
PBS_VERSION="3.12.16"
BASE_URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_RELEASE}"

case "$(uname -m)" in
    x86_64|amd64) PBS_ARCH="x86_64" ;;
    aarch64|arm64) PBS_ARCH="aarch64" ;;
    *)
        echo "HATA: Desteklenmeyen islemci mimarisi: $(uname -m)" >&2
        exit 1
        ;;
esac

PBS_TRIPLE="${PBS_ARCH}-unknown-linux-gnu"
ARCHIVE_NAME="cpython-${PBS_VERSION}+${PBS_RELEASE}-${PBS_TRIPLE}-install_only.tar.gz"
PY_URL="${BASE_URL}/${ARCHIVE_NAME}"
ARCHIVE="${TMPDIR:-/tmp}/fotografya-${ARCHIVE_NAME}"

download() {
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 -o "$ARCHIVE" "$PY_URL"
    elif command -v wget >/dev/null 2>&1; then
        wget -O "$ARCHIVE" "$PY_URL"
    else
        echo "HATA: Indirmek icin curl veya wget gerekli." >&2
        exit 1
    fi
}

echo "[1/3] Python ${PBS_VERSION} indiriliyor..."
download

echo "[2/3] runtime/ icine aciliyor..."
rm -rf "$APP_DIR/runtime"
tar -xzf "$ARCHIVE" -C "$APP_DIR"
mv "$APP_DIR/python" "$APP_DIR/runtime"
rm -f "$ARCHIVE"

echo "[3/3] Paketler runtime/site-packages icine kuruluyor..."
PIP_DISABLE_PIP_VERSION_CHECK=1 \
    "$APP_DIR/runtime/bin/python" -m pip install --upgrade \
    --target "$APP_DIR/runtime/site-packages" \
    Pillow imagehash numpy pillow-heif pillow-avif-plugin pytest

echo
echo "Hazir. ./Fotografya.sh ile uygulamayi baslatabilirsiniz."
