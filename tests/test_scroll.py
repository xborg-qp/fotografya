"""Kaydırılabilir çerçeve yardımcısının testleri."""

import os

import pytest


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_scrollable_frame_exposes_inner_and_canvas():
    import tkinter as tk
    from tkinter import ttk
    from app.ui.scroll import scrollable_frame

    root = tk.Tk(); root.withdraw()
    outer, inner = scrollable_frame(root)
    assert isinstance(inner, ttk.Frame)
    assert any(isinstance(child, tk.Canvas) for child in outer.winfo_children())
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_scrollable_frame_tracks_inner_height():
    import tkinter as tk
    from tkinter import ttk
    from app.ui.scroll import scrollable_frame

    root = tk.Tk(); root.withdraw()
    outer, inner = scrollable_frame(root)
    canvas = next(
        child for child in outer.winfo_children() if isinstance(child, tk.Canvas)
    )
    canvas.configure(width=160, height=60)
    for index in range(30):
        ttk.Label(inner, text=f"kararsiz-{index:02d}.jpg").pack(anchor="w")
    root.update()
    assert canvas.yview()[1] < 1.0
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_bind_mousewheel_routes_child_events_to_canvas():
    import tkinter as tk
    from tkinter import ttk
    from app.ui.scroll import bind_mousewheel, scrollable_frame

    root = tk.Tk(); root.withdraw()
    outer, inner = scrollable_frame(root)
    canvas = next(
        child for child in outer.winfo_children() if isinstance(child, tk.Canvas)
    )
    label = ttk.Label(inner, text="kararsiz.jpg")
    label.pack(anchor="w")
    calls = []
    canvas.yview = lambda *args: calls.append(args)
    bind_mousewheel(inner, canvas)
    label.event_generate("<Button-5>")
    label.event_generate("<Button-4>")
    root.update()
    assert ("scroll", -1, "units") in calls
    assert ("scroll", 1, "units") in calls
    root.destroy()
