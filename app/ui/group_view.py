"""Grup inceleme ekranı: önizlemeler, seçim ve dört karar düğmesi."""

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from app.ui.selection import normalize_selection
from app.ui.thumbnails import load_thumbnail

_NOTE = "ilerleme kaydedildi, çıkıp devam edebilirsin"
_ALL_SAME = "Hepsi aynı"
_APPROVE_SELECTED = "Seçili olanları grup olarak onayla"
_ALL_DIFFERENT = "Hepsi farklı"
_DEFER = "Sonra karar ver"
_SELECTED_BG = "#cfe2ff"


def create_group_view(root: tk.Misc, cluster: list[Path], callbacks: dict) -> ttk.Frame:
    """Bir kümenin tüm görsellerini gösterir; seçimleri normalize eder.

    ``callbacks`` içinde ``on_approve(selected)``, ``on_defer()`` ve
    ``on_reject()`` zorunludur. İsteğe bağlı ``approved`` (önceden onaylanmış
    alt gruplar), ``progress`` ve ``current``/``total`` anahtarları kullanılır.
    """
    members = [Path(item) for item in cluster]
    initial = callbacks.get("approved") or []
    approved, remaining = normalize_selection(
        members, [], [[Path(item) for item in group] for group in initial]
    )
    selected: set[Path] = set()
    previews: dict[Path, tk.Button] = {}
    photos: list[object] = []

    frame = ttk.Frame(root, padding=12)

    progress = callbacks.get("progress")
    if not progress:
        current = callbacks.get("current", 1)
        total = callbacks.get("total", "?")
        progress = f"{current} / {total} grup"
    header = ttk.Label(
        frame, text=f"Benzer görseller  —  {progress}", font=("TkDefaultFont", 12, "bold")
    )
    counter = ttk.Label(frame, text="")
    note = ttk.Label(frame, text=_NOTE)

    grid = ttk.Frame(frame)
    actions = ttk.Frame(frame)

    header.pack(anchor="w")
    counter.pack(anchor="w", pady=(2, 6))
    grid.pack(fill="both", expand=True, pady=(0, 8))
    note.pack(anchor="w", pady=(0, 8))
    actions.pack(anchor="w")

    def toggle(path: Path) -> None:
        if path in selected:
            selected.discard(path)
        else:
            selected.add(path)
        _refresh()

    for index, path in enumerate(members):
        photo = load_thumbnail(path, master=root)
        photos.append(photo)
        button = tk.Button(
            grid,
            image=photo,
            text=path.name,
            compound="top",
            command=lambda item=path: toggle(item),
            width=18,
            relief="raised",
        )
        button._fotografya_path = path  # type: ignore[attr-defined]
        # Tk görselinin Python tarafındaki referansı tutulmazsa çöp toplayıcı
        # görseli serbest bırakır ve sonraki configure çağrıları TclError verir.
        button._fotografya_photo = photo  # type: ignore[attr-defined]
        button._default_bg = button.cget("bg")  # type: ignore[attr-defined]
        button.grid(row=index // 4, column=index % 4, padx=6, pady=6)
        previews[path] = button

    def _refresh() -> None:
        claimed = {item for group in approved for item in group}
        counter.configure(
            text=(
                f"{len(remaining)} görsel inceleniyor  —  "
                f"{len(approved)} alt grup onaylandı"
            )
        )
        for path, button in previews.items():
            if path in claimed:
                button.configure(relief="sunken", bg="#d7f2d7", state="disabled")
                button.configure(text=f"✓ {path.name}")
            elif path in selected:
                button.configure(relief="sunken", bg=_SELECTED_BG)
                button.configure(text=f"● {path.name}")
            else:
                button.configure(
                    relief="raised", bg=button._default_bg, text=path.name  # type: ignore[attr-defined]
                )

    def approve(chosen: list[Path] | None = None) -> None:
        nonlocal approved, remaining
        picked = list(selected if chosen is None else chosen)
        new_approved, new_remaining = normalize_selection(
            members, picked, approved
        )
        if new_approved == approved:
            messagebox.showinfo(
                "Seçim yok", "Onaylamak için bir görsel seçin.", parent=frame
            )
            return
        approved = new_approved
        remaining = new_remaining
        selected.clear()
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

    _refresh()
    return frame
