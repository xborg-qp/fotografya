#!/usr/bin/env bash
# Fotografya baslatici (Linux). Kendi dizinini bulur ve tasinabilir Python'u kullanir.
set -u

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR" || exit 1

PYTHON="$APP_DIR/runtime/bin/python"
if [ ! -x "$PYTHON" ]; then
    echo "HATA: runtime bulunamadi. Gelistirici iseniz once ./bootstrap.sh calistirin." >&2
    exit 1
fi

export PYTHONPATH="$APP_DIR/runtime/site-packages${PYTHONPATH:+:$PYTHONPATH}"
exec "$PYTHON" "$APP_DIR/app/main.py" "$@"
