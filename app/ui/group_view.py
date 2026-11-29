"""Grup inceleme ekranı: önizlemeler, seçim ve dört karar düğmesi."""

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk  # messagebox: testlerde modal çağrı kontrolü

from app.ui.scroll import bind_mousewheel, scrollable_frame
from app.ui.selection import normalize_selection
from app.ui.thumbnails import load_thumbnail
from app.ui.theme import COLORS, ui_font

_NOTE = "ilerleme kaydedildi, çıkıp devam edebilirsin"
_ALL_SAME = "Hepsi aynı"
_APPROVE_SELECTED = "Seçili olanları grup olarak onayla"
_ALL_DIFFERENT = "Hepsi farklı"
_DEFER = "Sonra karar ver"
_PENDING = "• kaydediliyor…"
_NO_SELECTION = "Seçim yok — onaylamak için bir görsel seçin."
_COLUMNS = 4


def _configure_styles(root: tk.Misc) -> None:
    """Grup ekranının etiketlerini tema token'larından kurar."""
    style = ttk.Style(root)
    style.configure(
        "Fotografya.Group.Header.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=ui_font(11, "bold"),
    )
    style.configure(
        "Fotografya.Group.Counter.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=ui_font(10),
    )
    style.configure(
        "Fotografya.Group.Note.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["muted"],
        font=ui_font(9),
    )


def create_group_view(root: tk.Misc, cluster: list[Path], callbacks: dict) -> ttk.Frame:
    """Bir kümenin tüm görsellerini kaydırılabilir ızgarada gösterir.

    ``callbacks`` içinde ``on_approve(selected)``, ``on_defer()`` ve
    ``on_reject()`` zorunludur. İsteğe bağlı ``approved`` (önceden onaylanmış
    alt gruplar), ``progress`` ve ``current``/``total`` anahtarları kullanılır.
    """
    _configure_styles(root)
    members = [Path(item) for item in cluster]
    initial = callbacks.get("approved") or []
    approved, remaining = normalize_selection(
        members, [], [[Path(item) for item in group] for group in initial]
    )
    selected: set[Path] = set()
    previews: dict[Path, tk.Button] = {}
    photos: list[object] = []
    pending = False
    notice: str | None = None

    frame = ttk.Frame(root, padding=12)

    progress = callbacks.get("progress")
    if not progress:
        current = callbacks.get("current", 1)
        total = callbacks.get("total", "?")
        progress = f"{current} / {total} grup"
    header = ttk.Label(
        frame,
        text=f"Benzer görseller  —  {progress}",
        style="Fotografya.Group.Header.TLabel",
    )
    counter = ttk.Label(frame, text="", style="Fotografya.Group.Counter.TLabel")
    note = ttk.Label(frame, text=_NOTE, style="Fotografya.Group.Note.TLabel")

    outer, inner = scrollable_frame(frame)
    actions = ttk.Frame(frame)

    # Başlık ve sayaç üstte, karar düğmeleri altta sabit; yalnızca ızgara
    # kaydırılır. Testler bu iki çapası üzerinden ulaşır.
    frame._fotografya_actions = actions  # type: ignore[attr-defined]
    frame._fotografya_scroll_inner = inner  # type: ignore[attr-defined]

    header.pack(anchor="w")
    counter.pack(anchor="w", pady=(2, 6))
    outer.pack(fill="both", expand=True, pady=(0, 8))
    note.pack(anchor="w", pady=(0, 4))
    actions.pack(anchor="w")

    def toggle(path: Path) -> None:
        nonlocal notice
        if path in selected:
            selected.discard(path)
        else:
            selected.add(path)
        notice = None
        _refresh()

    for index, path in enumerate(members):
        photo = load_thumbnail(path, master=root)
        photos.append(photo)
        button = tk.Button(
            inner,
            image=photo,
            text=path.name,
            compound="top",
            command=lambda item=path: toggle(item),
            width=16,
            relief="raised",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["border"],
            activeforeground=COLORS["text"],
            highlightbackground=COLORS["border"],
        )
        button._fotografya_path = path  # type: ignore[attr-defined]
        # Tk görselinin Python tarafındaki referansı tutulmazsa çöp toplayıcı
        # görseli serbest bırakır ve sonraki configure çağrıları TclError verir.
        button._fotografya_photo = photo  # type: ignore[attr-defined]
        button.grid(
            row=index // _COLUMNS, column=index % _COLUMNS, padx=6, pady=6
        )
        previews[path] = button

    def _refresh() -> None:
        claimed = {item for group in approved for item in group}
        if notice is not None:
            counter.configure(text=notice)
        else:
            text = (
                f"{len(remaining)} görsel inceleniyor  —  "
                f"{len(approved)} alt grup onaylandı"
            )
            if pending:
                text += f" {_PENDING}"
            counter.configure(text=text)
        for path, button in previews.items():
            if path in claimed:
                button.configure(
                    relief="sunken", bg=COLORS["success"], fg=COLORS["bg"],
                    state="disabled", text=f"✓ {path.name}",
                )
            elif path in selected:
                button.configure(
                    relief="sunken", bg=COLORS["accent"], fg=COLORS["bg"],
                    state="normal", text=f"● {path.name}",
                )
            else:
                button.configure(
                    relief="raised", bg=COLORS["panel"], fg=COLORS["text"],
                    state="normal", text=path.name,
                )

    def approve(chosen: list[Path] | None = None) -> None:
        nonlocal approved, remaining, pending, notice
        picked = list(selected if chosen is None else chosen)
        new_approved, new_remaining = normalize_selection(
            members, picked, approved
        )
        if new_approved == approved:
            # Modal pencere yerine satır içi mesaj; koşul sağlanmadıysa
            # callback çağrılmaz ve İlerleme yanıltıcı biçimde değişmez.
            notice = _NO_SELECTION
            _refresh()
            return
        approved = new_approved
        remaining = new_remaining
        selected.clear()
        notice = None
        pending = True
        callbacks["on_approve"](list(approved))
        _refresh()

    def all_same() -> None:
        approve(list(remaining))

    ttk.Button(actions, text=_ALL_SAME, command=all_same).pack(side="left", padx=(0, 6))
    ttk.Button(
        actions, text=_APPROVE_SELECTED, command=lambda: approve()
    ).pack(side="left", padx=(0, 6))
    ttk.Button(actions, text=_ALL_DIFFERENT, command=callbacks["on_reject"]).pack(
        side="left", padx=(0, 6)
    )
    ttk.Button(actions, text=_DEFER, command=callbacks["on_defer"]).pack(side="left")

    canvas = inner.master
    bind_mousewheel(inner, canvas)
    _refresh()
    return frame
