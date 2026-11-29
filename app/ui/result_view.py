"""Tarama sonucu ekranı: sayılar, ``fazlalıklar`` özeti ve kararsızlar."""

import tkinter as tk
from pathlib import Path
from tkinter import ttk

_MAX_GROUPS = 5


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


def _names(values: object) -> str:
    items = [str(value) for value in (values or [])]
    return ", ".join(items) if items else "yok"


def create_result_view(root: tk.Misc, summary: object) -> ttk.Frame:
    """Taranan/grup/taşınan sayılarını ve kararsızları gösteren ekran."""
    frame = ttk.Frame(root, padding=16)

    title = ttk.Label(
        frame, text="Tarama tamamlandı", font=("TkDefaultFont", 14, "bold")
    )
    counts = ttk.Label(
        frame,
        text=(
            f"Taranan dosya: {summary.files_scanned}    "
            f"Grup: {summary.groups}    "
            f"Taşınan dosya: {summary.moved}"
        ),
    )
    folder_title = ttk.Label(
        frame, text="Oluşan fazlalıklar klasörü:", font=("TkDefaultFont", 10, "bold")
    )
    folder_text = ttk.Label(
        frame, text=_folder_summary(getattr(summary, "folder", None)), justify="left"
    )
    deferred = ttk.Label(
        frame, text=f"Kararsızlar: {_names(getattr(summary, 'deferred', []))}", wraplength=560
    )
    undecodable = ttk.Label(
        frame,
        text=f"Okunamayan dosyalar: {_names(getattr(summary, 'undecodable', []))}",
        wraplength=560,
    )
    note = ttk.Label(
        frame,
        text="Taşınan dosyalar fazlalıklar/ altında saklandı; hiçbir dosya silinmedi.",
    )

    title.pack(anchor="w", pady=(0, 12))
    counts.pack(anchor="w", pady=(0, 12))
    folder_title.pack(anchor="w")
    folder_text.pack(anchor="w", pady=(0, 12))
    deferred.pack(anchor="w", pady=(0, 4))
    undecodable.pack(anchor="w", pady=(0, 12))
    note.pack(anchor="w")

    return frame
