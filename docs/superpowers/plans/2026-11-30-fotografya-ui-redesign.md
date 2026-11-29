# Fotografya UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fotografya’nın Tk arayüzünü, 34+ görselde de kullanılabilen kaydırılabilir bir grup ekranı, tutarlı bir “karanlık oda” teması ve gerçek durum bildirimleriyle yeniden tasarlamak.

**Architecture:** Mevcut Tk/ttk ve Pillow kullanılır; yeni Python bağımlılığı eklenmez. `ttk` `clam` teması üzerine proje renk/font token’ları uygulanır, `App` kalıcı içerik + durum çubuğu kabuğuna taşınır, grup ızgarası canvas içinde kaydırılabilir hale gelir ve aksiyonlar her zaman görünür kalır. Tasarım yönergeleri için `anthropics/skills` deposundan `frontend-design` skill’i yalnızca bu depoya vendor’lanır.

**Tech Stack:** Python 3.12 taşınabilir runtime, Tkinter/ttk (`clam`), Pillow, pytest, vendored Anthropic `frontend-design` skill.

**Spec:** `docs/superpowers/specs/2026-11-30-fotografya-ui-redesign-design.md`

## Global Constraints

- Yeni pip bağımlılığı yok; yalnızca Tkinter/ttk, Pillow ve standart kütüphane.
- ttk teması `clam` olmalı; renkler clam üzerinde geçerli olur.
- Renk token’ları birebir: `bg #171A1F`, `panel #20252C`, `border #39414C`, `text #ECEFF1`, `muted #9AA5B1`, `accent #6FB3A8`, `success #9BC98A`.
- Font ailesi platforma göre `Segoe UI` / `DejaVu Sans` / `Helvetica`; boyutlar 16 bold başlık, 11 bold bölüm, 10 gövde, 9 küçük.
- Grup düğme metinleri birebir: `Hepsi aynı`, `Seçili olanları grup olarak onayla`, `Hepsi farklı`, `Sonra karar ver`.
- Başlangıç ekranındaki üç eylem düğmesi döndürülen frame’in doğrudan çocuğu kalmalı.
- Önizleme düğmelerinde `_fotografya_path` özniteliği korunmalı.
- `normalize_selection` kullanımı ve callback imzaları değişmez: `on_approve(selected)`, `on_defer()`, `on_reject()`, `on_quick(folder)`, `on_full(folder)`, `on_resume(session)`.
- Tk çağrıları yalnızca ana thread’de; worker sonuçları `queue.Queue` + `root.after` ile döner.
- Pencere minimum boyutu 860×600; başlık `Fotografya`.
- Meşgul durum metinleri: tarama `Taranıyor…`, kaydetme/taşıma/finalize `Kaydediliyor…`; hata `Hata`; ikinci tıklama `İşlem sürüyor, lütfen bekleyin`.
- Thumbnail boyutu 128 px, ızgara 4 sütun.
- Skill kaynağı `anthropics/skills` (2026-11-30: 202.317 yıldız); yalnızca `.opencode/skills/frontend-design/` altına `SKILL.md` + `LICENSE.txt` kopyalanır; `.opencode/` release paketine girmez.
- Release whitelist’i (`app/`, `runtime/`, başlatıcı, `README.md`) ve `app_data/` dışlama kuralı değişmez.
- Test komutu: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest`. Tk testleri `DISPLAY` yoksa skip olur.

## Review Focus

- **34 görsel:** grup ekranı taşmamalı; dört aksiyon düğmesi her zaman görünür olmalı → Task 4 testi `scrollregion > viewport` ve aksiyonların scroll alanı dışında olduğunu doğrular.
- **Meşgul çift tıklama / iyimser seçim:** işlem sırasında kontroller kilitlenmeli ve ikinci tıklama satır içi uyarı vermeli; hata durumunda grup oturumdan yeniden kurulmalı → Task 2 `test_run_disables_content_and_updates_status`, `test_run_while_busy_shows_busy_status`, Task 4 `test_approve_error_rebuilds_group_from_session`.
- **Mevcut sözleşmeler:** başlangıç düğmelerinin doğrudan çocuk olması, düğme metinleri ve `_fotografya_path` korunmalı → Task 3/4 mevcut `tests/test_ui.py` testlerini olduğu gibi çalıştırır.
- **Headless güvenlik:** tema/UI modülleri `DISPLAY` olmadan import edilebilmeli, `apply_theme`/root erişimi launch içinde kalmalı → Task 2 `test_ui_modules_import_without_display` ve `test_theme_tokens_and_font`.
- **Uzun listeler:** kararsızlar/okunamayanlar uzun olsa da okunabilir kalmalı → Task 3 `test_result_view_scrolls_long_names`.
- **Boş seçim:** “Seçim yok” modal pencere değil, grup ekranındaki satır içi alanda görünmeli → Task 4 `test_group_approval_without_selection_uses_inline_message`.

---

### Task 1: frontend-design skill’ini projeye özel kur

**Files:**
- Create: `.opencode/skills/frontend-design/SKILL.md`
- Create: `.opencode/skills/frontend-design/LICENSE.txt`
- Test: `tests/test_design_skill.py`

**Interfaces:**
- Consumes: yok.
- Produces: proje yerel skill’i; OpenCode `.opencode/skills` içinden `frontend-design` ID’siyle yükler.

- [ ] **Step 1: Write the failing test**

```python
from pathlib import Path

def test_frontend_design_skill_is_vendored_project_locally():
    skill = Path(".opencode/skills/frontend-design/SKILL.md")
    text = skill.read_text(encoding="utf-8")
    assert text.startswith("---")
    assert "name: frontend-design" in text
    assert "description:" in text
    assert Path(".opencode/skills/frontend-design/LICENSE.txt").is_file()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_design_skill.py -v`
Expected: FAIL with `FileNotFoundError` for `.opencode/skills/frontend-design/SKILL.md`.

- [ ] **Step 3: Vendor the skill files**

Aşağıdaki iki URL’den içerikleri birebir kopyala (yerel dosya olarak yaz):

- `https://raw.githubusercontent.com/anthropics/skills/main/skills/frontend-design/SKILL.md`
- `https://raw.githubusercontent.com/anthropics/skills/main/skills/frontend-design/LICENSE.txt`

`README.md` veya başka bir dosyaya kütüphane bilgisini ekleme; bu task yalnızca skill dosyalarını kurar.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_design_skill.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .opencode/skills/frontend-design tests/test_design_skill.py
git commit -m "chore: vendor frontend-design skill into project"
```

---

### Task 2: Tema ve kalıcı uygulama kabuğu

**Files:**
- Create: `app/ui/theme.py`, `tests/test_theme.py`
- Modify: `app/main.py`, `tests/test_ui.py`

**Interfaces:**
- Consumes: `app/main.py` mevcut `App`, `_run`, `_poll`, `_clear`, `launch`.
- Produces:
  - `app.ui.theme.COLORS: dict[str, str]`
  - `app.ui.theme.apply_theme(root: tk.Misc) -> None`
  - `app.ui.theme.ui_font(size: int, weight: str = "normal") -> tuple[str, int, str]`
  - `App.content: ttk.Frame`, `App.status_var: tk.StringVar`, `App.progress: ttk.Progressbar`
  - `App._set_content_enabled(enabled: bool) -> None`
  - `App._run(work, done, status: str = "Taranıyor…") -> None`
  - `App._on_error(error: Exception) -> None`

- [ ] **Step 1: Write the failing tests**

`tests/test_theme.py`:

```python
from app.ui.theme import COLORS, ui_font

def test_theme_tokens_and_font():
    assert COLORS["accent"] == "#6FB3A8"
    assert COLORS["success"] == "#9BC98A"
    assert COLORS["bg"] == "#171A1F"
    font = ui_font(16, "bold")
    assert font[1] == 16
    assert font[2] == "bold"
```

`tests/test_ui.py` içine (mevcut testleri değiştirmeden ekle):

```python
@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_app_shell_has_persistent_status_bar():
    import tkinter as tk
    from app.main import App

    root = tk.Tk(); root.withdraw()
    app = App(root)
    assert hasattr(app, "content")
    assert app.status_var.get() == "Hazır"
    assert app.progress.cget("mode") == "indeterminate"
    root.destroy()

@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_run_disables_content_and_updates_status(monkeypatch):
    import tkinter as tk
    from tkinter import ttk
    from app import main as app_main
    from app.main import App

    def fake_thread(target, daemon=None):
        target()  # kuyruğa sonucu hemen koyar; _poll çağrılana kadar _busy kalır
        return object()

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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_theme.py tests/test_ui.py -v`
Expected: FAIL with missing `app.ui.theme` / missing `App.content`.

- [ ] **Step 3: Implement theme and shell**

`app/ui/theme.py`:
- `COLORS` yedi token’ı design doc’taki hex değerlerle tanımlar.
- `apply_theme(root)`: `ttk.Style(root).theme_use("clam")`; `TFrame`, `TLabel`, `TButton`, `TEntry` stillerini `COLORS` ve `ui_font` ile yapılandırır.
- `ui_font(size, weight)`: `sys.platform` ile font ailesini seçer (`win32` → `Segoe UI`, `darwin` → `Helvetica`, diğer → `DejaVu Sans`); **import sırasında `tkinter.font.families()` çağrılmaz**, `(family, size, weight)` döner.

`app/main.py`:
- `launch()` içinde `apply_theme(root)` çağrılır ve `root.minsize(860, 600)` kullanılır.
- `_ask_resume_or_restart()` Toplevel’ı `COLORS["bg"]` ile configure eder ve mevcut ttk widget’larıyla stillenir.
- `App.__init__` kök içinde kalıcı `content` frame’i ve alt durum çubuğunu (`status_var="Hazır"`, `progress` indeterminate) oluşturur; `_clear()` yalnızca `content` çocuklarını temizler; `show_start`, `show_result` ve `_show_group_or_finish` view oluşturucularına `self.root` yerine `self.content` verir.
- `_set_content_enabled(enabled)`: `content` alt ağacındaki widget’ların orijinal `state` değerlerini ilk çağrıda kaydeder; `False` iken `disabled`, `True` iken kaydedilen değere döndürür.
- `_run(work, done, status="Taranıyor…")`: meşgulken `status_var`'ı `İşlem sürüyor, lütfen bekleyin` yapıp yeni thread başlatmadan döner; aksi halde `_set_content_enabled(False)`, verilen `status` metnini yazar ve progressbar’ı `start()` eder.
- `_poll()` kuyruk boşaldığında `_set_content_enabled(True)` ve `progress.stop()` yapar; hata varsa `self._on_error(value)` çağırıp `status_var="Hata"` bırakır, hata yoksa `status_var="Tamamlandı"` yazar.
- `_on_error(error)` hata penceresini gösterir ve `status_var="Hata"` yazar; Task 4 bunu grup ekranını yeniden kuracak şekilde genişletir.
- Tüm `_run()` çağrıları uygun `status` iletir: `on_quick`/`on_full`/`on_resume` → `Taranıyor…`; `_approve`, `_advance`, `_show_group_or_finish` → `Kaydediliyor…`.

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_theme.py tests/test_ui.py -v`
Expected: PASS; mevcut Tk testleri bozulmaz.

- [ ] **Step 5: Full suite and commit**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest`
Expected: all PASS.

```bash
git add app/ui/theme.py tests/test_theme.py app/main.py tests/test_ui.py
git commit -m "feat: add themed app shell with status feedback"
```

---

### Task 3: Başlangıç ve sonuç ekranlarını yeniden tasarla

**Files:**
- Create: `app/ui/scroll.py`, `tests/test_scroll.py`
- Modify: `app/ui/start_view.py`, `app/ui/result_view.py`, `tests/test_ui.py`

**Interfaces:**
- Consumes: `app.ui.theme.COLORS`, `app.ui.theme.ui_font`, `app.ui.scroll.scrollable_frame`.
- Produces:
  - `app.ui.scroll.scrollable_frame(parent: tk.Misc) -> tuple[ttk.Frame, ttk.Frame]` — `(outer, inner)`.
  - `app.ui.scroll.bind_mousewheel(widget: tk.Misc, canvas: tk.Canvas) -> None` — widget ve çocuklarına Linux/Windows tekerlek bağlar.
  - Mevcut `create_start_view(root, callbacks) -> ttk.Frame` ve `create_result_view(root, summary) -> ttk.Frame` imzaları korunur.

- [ ] **Step 1: Write the failing tests**

`tests/test_scroll.py`:

```python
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
```

`tests/test_ui.py` içine ekle:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_scroll.py tests/test_ui.py::test_result_view_scrolls_long_names -v`
Expected: FAIL with missing `app.ui.scroll`.

- [ ] **Step 3: Implement scroll helper and restyle screens**

`app/ui/scroll.py`:
- `scrollable_frame(parent)`: dış `ttk.Frame`, içinde `tk.Canvas` + dikey `ttk.Scrollbar`, canvas içinde `inner` `ttk.Frame`; `<Configure>` ile `scrollregion` güncellenir; `bind_mousewheel` ile tekerlek bağları kurulur.
- `bind_mousewheel(widget, canvas)`: `<Button-4>`, `<Button-5>`, `<MouseWheel>` olaylarını `canvas.yview`’a bağlar; child widget’ları da kapsar.

`app/ui/start_view.py`:
- Aynı üç eylem düğmesi ve callback imzaları korunur; düğmeler hâlâ döndürülen frame’in doğrudan çocuğudur.
- `Hızlı Ayır`/`Tam Tara` yan yana; altlarına kısa açıklama etiketleri eklenir. `Kaldığın yerden devam et` altta kalır ve oturum varsa aktif olur.
- Renkler `COLORS`, fontlar `ui_font` ile uygulanır; `_choose_session()` Toplevel’ı `COLORS["bg"]` ile configure edilir; `messagebox` kullanımları korunur.

`app/ui/result_view.py`:
- Sayılar üç ayrı etiketle gösterilmeye devam eder; kart görünümü için `COLORS["panel"]` ve `border` kullanılır.
- `_names()` yardımcısı kaldırılır; kararsızlar ve okunamayanlar için `scrollable_frame` içinde birer `ttk.Label` listesi oluşturulur; boşsa `yok` etiketi yazılır.
- `fazlalıklar` özeti ve “hiçbir dosya silinmedi” notu korunur.

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_scroll.py tests/test_ui.py -v`
Expected: PASS; especially `test_start_view_has_three_actions` and `test_start_view_resume_enabled_with_saved_session`.

- [ ] **Step 5: Full suite and commit**

```bash
git add app/ui/scroll.py tests/test_scroll.py app/ui/start_view.py app/ui/result_view.py tests/test_ui.py
git commit -m "feat: restyle start and result screens"
```

---

### Task 4: Grup inceleme ekranını kaydırılabilir ve dürüst hale getir

**Files:**
- Modify: `app/ui/group_view.py`, `app/ui/thumbnails.py`, `app/main.py`, `tests/test_ui.py`

**Interfaces:**
- Consumes: `app.ui.scroll.scrollable_frame`, `app.ui.theme.COLORS`, `app.ui.theme.ui_font`, `App._on_error`.
- Produces:
  - `create_group_view(root, cluster, callbacks) -> ttk.Frame` imzası ve callback anahtarları aynı.
  - Döndürülen frame’de test doğrulama amaçlı `_fotografya_actions: ttk.Frame` ve `_fotografya_scroll_inner: ttk.Frame` öznitelikleri.
  - `App._on_error(error)` grup ekranı aktifken mevcut kümeyi oturumdan yeniden kurar.

- [ ] **Step 1: Write the failing tests**

`tests/test_ui.py` içine ekle:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_ui.py -v`
Expected: FAIL with missing `_fotografya_actions`, missing scroll canvas, and optimistic “kaydedildi” note.

- [ ] **Step 3: Implement scrollable group view**

`app/ui/group_view.py`:
- `header`/`counter` üstte sabit, `actions` altta sabit, ikisi arasında `scrollable_frame(frame)` içinden `inner` ızgara alanı.
- Döndürülen `frame` üzerinde `_fotografya_actions = actions` ve `_fotografya_scroll_inner = inner` tanımlanır.
- Thumbnail’lar `inner` içine 4 sütun olarak yerleştirilir; önizleme düğmeleri `_fotografya_path` özniteliğini korur.
- Dört aksiyon düğmesinin metni ve callback çağrıları değişmez; butonlar `actions` frame’inin çocuğu ve kaydırma alanının dışında olur.
- `approve()` çağrısından sonra counter `• kaydediliyor…` yazar; `ilerleme kaydedildi, çıkıp devam edebilirsin` notu korunur.
- Seçim yapılmadan onay tıklanırsa `messagebox.showinfo` yerine counter satırına `Seçim yok — onaylamak için bir görsel seçin.` yazılır.
- Seçili durum `accent`, onaylanmış durum `success` + `✓`, seçim `●` ile gösterilir.

`app/ui/thumbnails.py`:
- `DEFAULT_SIZE = (128, 128)`.

`app/main.py`:
- `_on_error(error)` hata penceresini gösterir, durum çubuğuna `Hata` yazar; `self.full` ve `self.index` geçerliyse `_show_group_or_finish()` ile o kümeyi oturumdan yeniden kurar (iyimser `kaydediliyor…` durumu kaybolur).
- `_approve`, `_advance` ve `_show_group_or_finish` içindeki `_run()` çağrıları `status="Kaydediliyor…"` iletir.

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_ui.py -v`
Expected: PASS; mevcut `test_group_view_actions_and_normalized_selection` ve `test_partially_approved_cluster_is_reviewed_again` bozulmaz.

- [ ] **Step 5: Full suite and commit**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest`
Expected: all PASS.

```bash
git add app/ui/group_view.py app/ui/thumbnails.py app/main.py tests/test_ui.py
git commit -m "feat: make group review scrollable and truthful"
```
