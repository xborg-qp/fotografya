"""Uygulama kökü ve ``app_data`` dizini için tek paylaşılan sabitler."""

from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
APP_DATA = APP_ROOT / "app_data"
