#!/usr/bin/env bash
# Fotografya gelistirme ortami: tasinabilir CPython 3.12 + gerekli paketler.
# Son kullanicilar bu dosyayi calistirmaz; release paketinde runtime/ hazir gelir.
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"

# Indirme, acma ve pip gecici dosyalari uygulama klasorunde kalir.
BOOTSTRAP_TMP="$APP_DIR/app_data/bootstrap"
EXTRACT_DIR="$BOOTSTRAP_TMP/extract"
mkdir -p "$BOOTSTRAP_TMP/tmp" "$BOOTSTRAP_TMP/pip-cache" "$EXTRACT_DIR"
cleanup() {
    rm -rf "$BOOTSTRAP_TMP"
}
trap cleanup EXIT

export TMPDIR="$BOOTSTRAP_TMP/tmp"
export TEMP="$TMPDIR"
export TMP="$TMPDIR"
export PIP_CACHE_DIR="$BOOTSTRAP_TMP/pip-cache"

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
ARCHIVE="$BOOTSTRAP_TMP/$ARCHIVE_NAME"

download() {
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 -o "$ARCHIVE" "$PY_URL"
    elif command -v wget >/dev/null 2>&1; then
        wget --no-hsts -O "$ARCHIVE" "$PY_URL"
    else
        echo "HATA: Indirmek icin curl veya wget gerekli." >&2
        exit 1
    fi
}

echo "[1/3] Python ${PBS_VERSION} indiriliyor..."
download

echo "[2/3] runtime/ icine aciliyor..."
rm -rf "$APP_DIR/runtime"
tar -xzf "$ARCHIVE" -C "$EXTRACT_DIR"
mv "$EXTRACT_DIR/python" "$APP_DIR/runtime"

echo "[3/3] Paketler runtime/site-packages icine kuruluyor..."
PIP_DISABLE_PIP_VERSION_CHECK=1 \
    "$APP_DIR/runtime/bin/python" -m pip install --no-cache-dir --upgrade \
    --target "$APP_DIR/runtime/site-packages" \
    Pillow imagehash numpy pillow-heif pillow-avif-plugin pytest

echo
echo "Hazir. ./Fotografya.sh ile uygulamayi baslatabilirsiniz."
