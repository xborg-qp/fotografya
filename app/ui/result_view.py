"""Tarama sonucu ekranı: sayılar, ``fazlalıklar`` özeti ve kararsızlar."""

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from app.ui.scroll import bind_mousewheel, scrollable_frame
from app.ui.theme import COLORS, ui_font

_MAX_GROUPS = 5


def _configure_styles(root: tk.Misc) -> None:
    """Sonuç kartlarının stillerini tema token’larından kurar."""
    style = ttk.Style(root)
    style.configure(
        "Fotografya.Card.TFrame",
        background=COLORS["panel"],
        bordercolor=COLORS["border"],
    )
    style.configure(
        "Fotografya.Card.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["text"],
        font=ui_font(10),
    )
    style.configure(
        "Fotografya.MutedCard.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["muted"],
        font=ui_font(9),
    )
    style.configure(
        "Fotografya.Muted.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["muted"],
        font=ui_font(9),
    )
    style.configure(
        "Fotografya.Title.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=ui_font(16, "bold"),
    )
    style.configure(
        "Fotografya.Section.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=ui_font(11, "bold"),
    )
    style.configure(
        "Fotografya.Number.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["accent"],
        font=ui_font(16, "bold"),
    )


def _folder_summary(folder: Path | None) -> str:
    """Oluşan ``fazlalıklar`` klasör yapısının kısa özetini verir."""
    if folder is None:
        return "fazlalıklar/ klasörü, onaylanan her grup için ayrı bir alt klasör tutar."
    extras = Path(folder) / "fazlalıklar"
    if not extras.is_dir():
        return "fazlalıklar/ klasörü henüz oluşmadı."
    groups = sorted(path for path in extras.iterdir() if path.is_dir())
    if not groups:
        return "fazlalıklar/ klasörü henüz oluşmadı."
    lines = [f"fazlalıklar/  —  {len(groups)} grup"]
    for group in groups[:_MAX_GROUPS]:
        count = sum(1 for item in group.iterdir() if item.is_file())
        lines.append(f"  {group.name}/  —  {count} dosya")
    if len(groups) > _MAX_GROUPS:
        lines.append(f"  … ve {len(groups) - _MAX_GROUPS} grup daha")
    return "\n".join(lines)


def _stat_card(parent: tk.Misc, value: object, caption: str) -> ttk.Frame:
    card = ttk.Frame(
        parent,
        style="Fotografya.Card.TFrame",
        padding=(16, 10),
        relief="solid",
        borderwidth=1,
    )
    ttk.Label(card, text=str(value), style="Fotografya.Number.TLabel").pack(anchor="w")
    ttk.Label(card, text=caption, style="Fotografya.MutedCard.TLabel").pack(anchor="w")
    return card


def _name_list(parent: tk.Misc, title: str, values: object):
    """Başlık ve kaydırılabilir, satır satır isim listesi kurar."""
    heading = ttk.Label(parent, text=title, style="Fotografya.Section.TLabel")
    outer, inner = scrollable_frame(parent)
    inner.configure(style="Fotografya.Card.TFrame")
    canvas = inner.master
    canvas.configure(background=COLORS["panel"])

    items = [str(item) for item in (values or [])]
    if not items:
        ttk.Label(inner, text="yok", style="Fotografya.MutedCard.TLabel").pack(
            anchor="w", padx=8, pady=4
        )
        canvas.configure(height=36)
    else:
        for item in items:
            ttk.Label(inner, text=item, style="Fotografya.Card.TLabel").pack(
                anchor="w", fill="x", padx=8, pady=2
            )
        canvas.configure(height=120)
    bind_mousewheel(inner, canvas)
    return heading, outer


def create_result_view(root: tk.Misc, summary: object) -> ttk.Frame:
    """Taranan/grup/taşınan sayılarını ve kararsızları gösteren ekran."""
    _configure_styles(root)
    frame = ttk.Frame(root, padding=16)

    title = ttk.Label(frame, text="Tarama tamamlandı", style="Fotografya.Title.TLabel")
    folder_title = ttk.Label(
        frame, text="Oluşan fazlalıklar klasörü:", style="Fotografya.Section.TLabel"
    )
    folder_text = ttk.Label(
        frame,
        text=_folder_summary(getattr(summary, "folder", None)),
        style="Fotografya.Card.TLabel",
        padding=(10, 6),
        justify="left",
    )
    note = ttk.Label(
        frame,
        text="Taşınan dosyalar fazlalıklar/ altında saklandı; hiçbir dosya silinmedi.",
        style="Fotografya.Muted.TLabel",
    )

    title.pack(anchor="w", pady=(0, 16))
    cards = ttk.Frame(frame)
    cards.pack(anchor="w", fill="x", pady=(0, 20))
    for value, caption in (
        (summary.files_scanned, "taranan dosya"),
        (summary.groups, "grup"),
        (summary.moved, "taşınan dosya"),
    ):
        _stat_card(cards, value, caption).pack(side="left", padx=(0, 8))
    folder_title.pack(anchor="w")
    folder_text.pack(anchor="w", fill="x", pady=(4, 20))

    # Listeler oluşturulurken kararsızlar en sonda kalır; paketleme sırası
    # okuma sırasını (önce kararsızlar) korur.
    undecodable_heading, undecodable_list = _name_list(
        frame, "Okunamayan dosyalar", getattr(summary, "undecodable", [])
    )
    deferred_heading, deferred_list = _name_list(
        frame, "Kararsızlar", getattr(summary, "deferred", [])
    )
    deferred_heading.pack(anchor="w")
    deferred_list.pack(anchor="w", fill="x", pady=(4, 16))
    undecodable_heading.pack(anchor="w")
    undecodable_list.pack(anchor="w", fill="x", pady=(4, 16))
    note.pack(anchor="w")

    return frame
