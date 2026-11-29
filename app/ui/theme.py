"""Karanlık oda teması: renk token'ları, tipografi ve ttk stilleri."""

import sys
import tkinter as tk
from tkinter import ttk

COLORS: dict[str, str] = {
    "bg": "#171A1F",
    "panel": "#20252C",
    "border": "#39414C",
    "text": "#ECEFF1",
    "muted": "#9AA5B1",
    "accent": "#6FB3A8",
    "success": "#9BC98A",
}

_PLATFORM_FAMILIES = {"win32": "Segoe UI", "darwin": "Helvetica"}


def ui_font(size: int, weight: str = "normal") -> tuple[str, int, str]:
    """Platforma göre tek aileden font tanımı döndürür.

    Tk kökü gerektiren ``font.families()`` import sırasında çağrılmaz; bu
    yüzden modül başsız (headless) ortamda da içe aktarılabilir.
    """
    family = _PLATFORM_FAMILIES.get(sys.platform, "DejaVu Sans")
    return family, size, weight


def apply_theme(root: tk.Misc) -> None:
    """Clam temasını token'larla yapılandırır ve pencere zeminini boyar."""
    root.configure(background=COLORS["bg"])
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("TFrame", background=COLORS["bg"])
    style.configure(
        "TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=ui_font(10),
    )
    style.map("TLabel", foreground=[("disabled", COLORS["muted"])])

    style.configure(
        "TButton",
        background=COLORS["panel"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        focuscolor=COLORS["accent"],
        font=ui_font(10),
        padding=6,
    )
    style.map(
        "TButton",
        background=[("active", COLORS["border"])],
        foreground=[("disabled", COLORS["muted"])],
        bordercolor=[("focus", COLORS["accent"])],
    )

    style.configure(
        "TEntry",
        fieldbackground=COLORS["panel"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        insertcolor=COLORS["text"],
        font=ui_font(10),
    )
    style.map(
        "TEntry",
        fieldbackground=[("readonly", COLORS["bg"])],
        foreground=[("disabled", COLORS["muted"])],
    )

    style.configure(
        "Horizontal.TProgressbar",
        background=COLORS["accent"],
        troughcolor=COLORS["panel"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["accent"],
        darkcolor=COLORS["accent"],
    )
