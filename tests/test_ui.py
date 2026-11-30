"""Tkinter arayüz ekranlarının testleri."""

import os
from pathlib import Path

import pytest

from app.ui.group_view import create_group_view
from app.ui.result_view import create_result_view
from app.ui.start_view import create_start_view


def _all_texts(widget):
    """Widget ve altındaki tüm etiket metinlerini toplar."""
    texts = []
    for child in widget.winfo_children():
        try:
            texts.append(str(child.cget("text")))
        except Exception:
            pass
        texts.extend(_all_texts(child))
    return texts


def test_ui_modules_import_without_display():
    import app.main, app.ui.start_view, app.ui.group_view, app.ui.result_view
    assert callable(app.main.launch)


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_start_view_has_three_actions():
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    calls = {}
    def make_cb(k):
        def cb(**kw):
            calls.setdefault(k, True)
        return cb
    callbacks = {k: make_cb(k) for k in ("on_quick", "on_full", "on_resume")}
    frame = create_start_view(root, callbacks)
    labels = [w.cget("text") for w in frame.winfo_children()]
    assert any("Hızlı Ayır" in t for t in labels)
    assert any("Tam Tara" in t for t in labels)
    assert any("Kaldığın yerden devam et" in t for t in labels)
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_start_view_primary_actions_use_accent_style():
    import tkinter as tk

    root = tk.Tk(); root.withdraw()
    frame = create_start_view(root, {"on_quick": lambda **kw: None, "on_full": lambda **kw: None, "on_resume": lambda **kw: None})
    buttons = {str(w.cget("text")): str(w.cget("style")) for w in frame.winfo_children() if w.winfo_class() == "TButton"}
    assert buttons["Hızlı Ayır"] == "Fotografya.TButton"
    assert buttons["Tam Tara"] == "Fotografya.TButton"
    assert buttons["Kaldığın yerden devam et"] == "Fotografya.Secondary.TButton"
    root.destroy()


def test_app_data_lives_next_to_app():
    import app.main
    assert app.main.APP_DATA == (
        Path(app.main.__file__).resolve().parent.parent / "app_data"
    )


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_result_view_shows_counts_and_undecided():
    import tkinter as tk
    from app.scanner import RunSummary

    root = tk.Tk(); root.withdraw()
    summary = RunSummary(
        files_scanned=12, groups=3, moved=4, deferred=["kararsiz.jpg"]
    )
    frame = create_result_view(root, summary)
    texts = _all_texts(frame)
    assert any("12" in t for t in texts)
    assert any("3" in t for t in texts)
    assert any("4" in t for t in texts)
    assert any("kararsiz.jpg" in t for t in texts)
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_result_view_scrolls_long_names():
    import tkinter as tk
    from app.scanner import RunSummary

    root = tk.Tk(); root.withdraw()
    names = [f"kararsiz-{i:02d}.jpg" for i in range(30)]
    summary = RunSummary(files_scanned=12, groups=3, moved=4, deferred=names)
    frame = create_result_view(root, summary)
    canvases = [widget for widget in _walk(frame) if isinstance(widget, tk.Canvas)]
    assert len(canvases) >= 2
    assert any("kararsiz-29.jpg" in text for text in _all_texts(canvases[-1]))
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_group_view_actions_and_normalized_selection(tmp_path):
    import tkinter as tk
    from PIL import Image

    paths = []
    for name in ("a.jpg", "b.jpg", "c.jpg"):
        path = tmp_path / name
        Image.new("RGB", (16, 16), (10, 20, 30)).save(path)
        paths.append(path)

    root = tk.Tk(); root.withdraw()
    calls = {}
    callbacks = {
        "on_approve": lambda selected: calls.__setitem__("approve", selected),
        "on_defer": lambda: calls.__setitem__("defer", True),
        "on_reject": lambda: calls.__setitem__("reject", True),
        "progress": "3 / 8 grup",
    }
    frame = create_group_view(root, paths, callbacks)
    texts = _all_texts(frame)
    assert any("3 / 8 grup" in t for t in texts)
    assert any("ilerleme kaydedildi" in t for t in texts)

    previews = [
        widget
        for widget in _walk(frame)
        if getattr(widget, "_fotografya_path", None) is not None
    ]
    assert len(previews) == len(paths)
    buttons = {w.cget("text"): w for w in _walk(frame) if hasattr(w, "invoke")}
    for label in (
        "Hepsi aynı",
        "Seçili olanları grup olarak onayla",
        "Hepsi farklı",
        "Sonra karar ver",
    ):
        assert label in buttons

    previews[1].invoke()
    buttons["Seçili olanları grup olarak onayla"].invoke()
    assert calls["approve"] == [[paths[1]]]

    previews[2].invoke()
    buttons["Seçili olanları grup olarak onayla"].invoke()
    assert calls["approve"] == [[paths[1]], [paths[2]]]

    buttons["Sonra karar ver"].invoke()
    buttons["Hepsi farklı"].invoke()
    assert calls["defer"] is True
    assert calls["reject"] is True
    root.destroy()


def _walk(widget):
    """Widget ağacını derinlik öncelikli olarak dolaşır."""
    for child in widget.winfo_children():
        yield child
        yield from _walk(child)


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_partially_approved_cluster_is_reviewed_again(tmp_path):
    import tkinter as tk
    from app.main import App
    from app.mover import MoveJournal
    from app.scanner import FullSession
    from app.session import Session, save_session

    paths = [tmp_path / f"{name}.jpg" for name in ("a", "b", "c")]
    for path in paths:
        path.write_bytes(b"x")
    session = Session(
        folder=str(tmp_path),
        mode="full",
        phase="review",
        clusters=[[str(path) for path in paths]],
        decisions={"0": [[str(paths[0]), str(paths[1])]]},
    )
    journal_path = tmp_path / "app_data" / "moves.json"
    save_session(session, tmp_path / "app_data" / "oturumlar" / "test.json")
    full = FullSession(session, tmp_path, MoveJournal(), journal_path)

    root = tk.Tk(); root.withdraw()
    app = App(root)
    app.full = full
    app._start_review(full)
    root.update()
    texts = _all_texts(root)
    assert any("✓" in text for text in texts)
    assert any("1 alt grup onaylandı" in text for text in texts)
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_thumbnail_placeholder_for_undecodable_image(tmp_path):
    import tkinter as tk
    from app.ui.thumbnails import load_thumbnail

    root = tk.Tk(); root.withdraw()
    broken = tmp_path / "bozuk.jpg"
    broken.write_bytes(b"not an image")
    image = load_thumbnail(broken)
    assert image is not None
    root.destroy()


def test_start_view_and_main_share_app_data():
    import app.main
    import app.ui.start_view

    assert app.ui.start_view.APP_DATA == app.main.APP_DATA


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_start_view_resume_enabled_with_saved_session(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    import app.ui.start_view as start_view
    from app.session import Session, save_session, session_path

    app_data = tmp_path / "app_data"
    monkeypatch.setattr(start_view, "APP_DATA", app_data)

    folder = tmp_path / "kaynak"
    folder.mkdir()
    session = Session(
        folder=str(folder), mode="full", phase="review", clusters=[], decisions={}
    )
    save_session(session, session_path(folder, app_data))

    root = tk.Tk()
    root.withdraw()
    callbacks = {key: (lambda **kw: None) for key in ("on_quick", "on_full", "on_resume")}
    frame = start_view.create_start_view(root, callbacks)

    resume_buttons = [
        widget
        for widget in frame.winfo_children()
        if isinstance(widget, ttk.Button)
        and widget.cget("text") == "Kaldığın yerden devam et"
    ]
    assert len(resume_buttons) == 1
    assert str(resume_buttons[0].cget("state")) == "normal"
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_app_shell_has_persistent_status_bar():
    import tkinter as tk
    from app.main import App

    root = tk.Tk(); root.withdraw()
    app = App(root)
    assert hasattr(app, "content")
    assert app.status_var.get() == "Hazır"
    # Tk 8.6 enum seçenekleri Tcl_Obj olarak döner; metin olarak karşılaştır.
    assert str(app.progress.cget("mode")) == "indeterminate"
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_run_disables_content_and_updates_status(monkeypatch):
    import tkinter as tk
    from tkinter import ttk
    from app import main as app_main
    from app.main import App

    def fake_thread(target, daemon=None):
        target()  # kuyruğa sonucu hemen koyar; _poll çağrılana kadar _busy kalır
        return type("FakeThread", (), {"start": lambda self: None})()

    monkeypatch.setattr(app_main.threading, "Thread", fake_thread)
    root = tk.Tk(); root.withdraw()
    app = App(root)
    button = ttk.Button(app.content, text="Geçici")
    button.pack()
    called = []
    app._run(lambda: 42, lambda value: called.append(value), status="Kaydediliyor…")
    assert app._busy is True
    assert app.status_var.get() == "Kaydediliyor…"
    assert str(button.cget("state")) == "disabled"
    app._poll()
    assert called == [42]
    assert app._busy is False
    assert str(button.cget("state")) == "normal"
    assert app.status_var.get() == "Tamamlandı"
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_run_while_busy_shows_busy_status(monkeypatch):
    import tkinter as tk
    from app import main as app_main
    from app.main import App

    monkeypatch.setattr(
        app_main.threading,
        "Thread",
        lambda *a, **k: pytest.fail("busy iken yeni thread başlatıldı"),
    )
    root = tk.Tk(); root.withdraw()
    app = App(root)
    app._busy = True
    app._run(lambda: 2, lambda value: None, status="Kaydediliyor…")
    assert app.status_var.get() == "İşlem sürüyor, lütfen bekleyin"
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_error_updates_status_bar(monkeypatch):
    import tkinter as tk
    from app import main as app_main
    from app.main import App

    root = tk.Tk(); root.withdraw()
    app = App(root)
    monkeypatch.setattr(app_main.messagebox, "showerror", lambda *a, **k: None)
    app._busy = True
    app._queue.put(("error", None, RuntimeError("boom")))
    app._poll()
    assert app.status_var.get() == "Hata"
    root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_group_view_scrolls_many_thumbnails_with_visible_actions(tmp_path):
    import tkinter as tk
    from PIL import Image

    root = tk.Tk(); root.withdraw()
    paths = []
    for i in range(34):
        path = tmp_path / f"{i:02d}.jpg"
        Image.new("RGB", (16, 16), (i, i, i)).save(path)
        paths.append(path)
    callbacks = {
        "on_approve": lambda selected: None,
        "on_defer": lambda: None,
        "on_reject": lambda: None,
    }
    frame = create_group_view(root, paths, callbacks)
    canvas = frame._fotografya_scroll_inner.master
    canvas.configure(width=500, height=300)
    root.update()
    previews = [w for w in _walk(frame) if getattr(w, "_fotografya_path", None)]
    assert len(previews) == 34
    assert canvas.yview()[1] < 1.0  # kaydırılabilir içerik var
    actions = frame._fotografya_actions
    labels = [w.cget("text") for w in actions.winfo_children()]
    for label in (
        "Hepsi aynı",
        "Seçili olanları grup olarak onayla",
        "Hepsi farklı",
        "Sonra karar ver",
    ):
        assert label in labels
    assert actions not in set(_walk(frame._fotografya_scroll_inner))
    root.destroy()

@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_group_approval_shows_pending_not_saved(tmp_path):
    import tkinter as tk
    from PIL import Image

    root = tk.Tk(); root.withdraw()
    paths = []
    for name in ("a.jpg", "b.jpg"):
        path = tmp_path / name
        Image.new("RGB", (16, 16), (1, 2, 3)).save(path)
        paths.append(path)
    frame = create_group_view(root, paths, {
        "on_approve": lambda selected: None,
        "on_defer": lambda: None,
        "on_reject": lambda: None,
    })
    buttons = {w.cget("text"): w for w in _walk(frame) if hasattr(w, "invoke")}
    previews = [w for w in _walk(frame) if getattr(w, "_fotografya_path", None)]
    previews[1].invoke()
    buttons["Seçili olanları grup olarak onayla"].invoke()
    counter = next(
        text for text in _all_texts(frame) if "alt grup onaylandı" in text
    )
    assert "kaydediliyor" in counter
    assert "kaydedildi" not in counter
    root.destroy()

@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_group_approval_without_selection_uses_inline_message(tmp_path, monkeypatch):
    import tkinter as tk
    from PIL import Image
    from app.ui import group_view as group_view_module

    root = tk.Tk(); root.withdraw()
    paths = []
    for name in ("a.jpg", "b.jpg"):
        path = tmp_path / name
        Image.new("RGB", (16, 16), (1, 2, 3)).save(path)
        paths.append(path)
    monkeypatch.setattr(
        group_view_module.messagebox, "showinfo", lambda *a, **k: pytest.fail("modal")
    )
    frame = create_group_view(root, paths, {
        "on_approve": lambda selected: pytest.fail("callback called"),
        "on_defer": lambda: None,
        "on_reject": lambda: None,
    })
    buttons = {w.cget("text"): w for w in _walk(frame) if hasattr(w, "invoke")}
    buttons["Seçili olanları grup olarak onayla"].invoke()
    texts = _all_texts(frame)
    assert any("Seçim yok" in text and "görsel seçin" in text for text in texts)
    root.destroy()

@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_approve_error_rebuilds_group_from_session(tmp_path, monkeypatch):
    import tkinter as tk
    from app import main as app_main
    from app.main import App
    from app.mover import MoveJournal
    from app.scanner import FullSession
    from app.session import Session, save_session

    paths = [tmp_path / f"{name}.jpg" for name in ("a", "b", "c")]
    for path in paths:
        path.write_bytes(b"x")
    session = Session(
        folder=str(tmp_path),
        mode="full",
        phase="review",
        clusters=[[str(path) for path in paths]],
        decisions={},
    )
    journal_path = tmp_path / "app_data" / "moves.json"
    save_session(session, tmp_path / "app_data" / "oturumlar" / "test.json")
    full = FullSession(session, tmp_path, MoveJournal(), journal_path)

    root = tk.Tk(); root.withdraw()
    app = App(root)
    app.full = full
    app.index = 0
    monkeypatch.setattr(app_main.messagebox, "showerror", lambda *a, **k: None)

    def fake_run(work, done, status="Taranıyor…"):
        app._queue.put(("error", None, RuntimeError("boom")))

    monkeypatch.setattr(app, "_run", fake_run)
    app._approve(0, paths)([paths[:2]])
    app._poll()
    texts = _all_texts(root)
    assert any("3 görsel inceleniyor" in text for text in texts)
    assert any("0 alt grup onaylandı" in text for text in texts)
    assert not any("kaydediliyor" in text for text in texts)
    assert app.status_var.get() == "Hata"
    root.destroy()
