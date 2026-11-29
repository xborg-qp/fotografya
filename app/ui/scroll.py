"""Kaydırılabilir içerik alanı ve fare tekerleği bağları."""

import tkinter as tk
from tkinter import ttk

from app.ui.theme import COLORS

_WHEEL_EVENTS = ("<Button-4>", "<Button-5>", "<MouseWheel>")


def _wheel_handler(canvas: tk.Canvas):
    def scroll(event: tk.Event) -> str:
        delta = getattr(event, "delta", 0)
        # X11’de sentetik <Button-4>/<Button-5> olayları 8/9 olarak da gelir.
        if event.num in (4, 8) or delta > 0:
            canvas.yview("scroll", -1, "units")
        elif event.num in (5, 9) or delta < 0:
            canvas.yview("scroll", 1, "units")
        return "break"

    return scroll


def bind_mousewheel(widget: tk.Misc, canvas: tk.Canvas) -> None:
    """Tekerlek olaylarını widget ve çocuklarından canvas’a yönlendirir."""
    bound = getattr(canvas, "_fotografya_wheel_bound", None)
    if bound is None:
        bound = set()
        canvas._fotografya_wheel_bound = bound  # type: ignore[attr-defined]
    handler = _wheel_handler(canvas)
    if str(widget) not in bound:
        for event in _WHEEL_EVENTS:
            widget.bind(event, handler, add="+")
        bound.add(str(widget))
    for child in widget.winfo_children():
        bind_mousewheel(child, canvas)


def scrollable_frame(parent: tk.Misc) -> tuple[ttk.Frame, ttk.Frame]:
    """Dikey kaydırılabilir bir alan kurar ve ``(outer, inner)`` döndürür.

    ``inner`` doğrudan canvas’ın çocuğudur; böylece ``inner.master`` canvas
    olur ve çağıranlar ``scrollregion``/``yview`` üzerinde çalışabilir.
    """
    outer = ttk.Frame(parent)
    canvas = tk.Canvas(
        outer, background=COLORS["bg"], highlightthickness=0, borderwidth=0
    )
    scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    inner = ttk.Frame(canvas)
    window = canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    def on_configure(_event: tk.Event) -> None:
        bbox = canvas.bbox("all")
        if bbox is not None:
            canvas.configure(scrollregion=bbox)
        canvas.itemconfigure(window, width=inner.winfo_width())
        bind_mousewheel(inner, canvas)

    inner.bind("<Configure>", on_configure)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    bind_mousewheel(inner, canvas)
    return outer, inner
