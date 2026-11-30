"""Başlangıç ekranı: klasör seçimi ve üç tarama eylemi."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app.paths import APP_DATA
from app.session import Session, list_sessions, session_status
from app.ui.theme import COLORS, ui_font


def _configure_styles(root: tk.Misc) -> None:
    """Başlangıç ekranının kart ve düğme stillerini token’lardan kurar."""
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
        "Fotografya.Muted.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["muted"],
        font=ui_font(9),
    )
    style.configure(
        "Fotografya.Body.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=ui_font(10),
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
        "Fotografya.TButton",
        background=COLORS["accent"],
        foreground=COLORS["bg"],
        bordercolor=COLORS["border"],
        focuscolor=COLORS["accent"],
        font=ui_font(10, "bold"),
        padding=(12, 8),
    )
    style.map(
        "Fotografya.TButton",
        background=[("active", COLORS["success"]), ("disabled", COLORS["border"])],
        foreground=[("disabled", COLORS["muted"])],
    )
    style.configure(
        "Fotografya.Secondary.TButton",
        background=COLORS["panel"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        focuscolor=COLORS["accent"],
        font=ui_font(10),
        padding=(10, 6),
    )
    style.map(
        "Fotografya.Secondary.TButton",
        background=[("active", COLORS["border"]), ("disabled", COLORS["panel"])],
        foreground=[("disabled", COLORS["muted"])],
    )
    style.configure(
        "Fotografya.TEntry",
        fieldbackground=COLORS["panel"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        insertcolor=COLORS["text"],
        font=ui_font(10),
    )
    style.configure(
        "Fotografya.TCombobox",
        background=COLORS["panel"],
        fieldbackground=COLORS["panel"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        arrowcolor=COLORS["muted"],
        font=ui_font(10),
    )


def _session_label(session: Session) -> str:
    name = Path(session.folder).name or session.folder
    suffix = " — klasör bulunamadı" if session_status(session) != "ready" else ""
    when = f" ({session.updated_at[:16]})" if session.updated_at else ""
    return f"{name}{when}{suffix}"


def _choose_session(root: tk.Misc, sessions: list[Session]) -> Session | None:
    """Birden fazla oturum arasından birini seçtiren küçük bir pencere."""
    dialog = tk.Toplevel(root)
    dialog.configure(background=COLORS["bg"])
    dialog.title("Kaldığın yerden devam et")
    dialog.transient(root)
    dialog.grab_set()
    dialog.resizable(False, False)

    ttk.Label(
        dialog,
        text="Devam edilecek oturumu seçin:",
        style="Fotografya.Section.TLabel",
        padding=(12, 12, 12, 4),
    ).pack(anchor="w")
    choices = [_session_label(session) for session in sessions]
    variable = tk.StringVar(value=choices[0])
    combo = ttk.Combobox(
        dialog,
        values=choices,
        state="readonly",
        textvariable=variable,
        width=46,
        style="Fotografya.TCombobox",
    )
    combo.pack(padx=12, pady=4)

    picked: dict[str, Session | None] = {}

    def close(session: Session | None) -> None:
        picked["session"] = session
        dialog.destroy()

    buttons = ttk.Frame(dialog, padding=(12, 8, 12, 12))
    ttk.Button(
        buttons,
        text="Devam et",
        style="Fotografya.TButton",
        command=lambda: close(sessions[choices.index(variable.get())]),
    ).pack(side="left", padx=4)
    ttk.Button(
        buttons,
        text="Vazgeç",
        style="Fotografya.Secondary.TButton",
        command=lambda: close(None),
    ).pack(side="left", padx=4)
    buttons.pack()
    dialog.protocol("WM_DELETE_WINDOW", lambda: close(None))
    combo.focus_set()
    root.wait_window(dialog)
    return picked.get("session")


def create_start_view(root: tk.Misc, callbacks: dict) -> ttk.Frame:
    """Klasör girişi, Gözat ve üç eylem düğmesiyle başlangıç ekranını kurar.

    Üç eylem düğmesi doğrudan döndürülen frame'in çocuklarıdır. Geri
    çağrılar ``on_quick(folder=...)``, ``on_full(folder=...)`` ve
    ``on_resume(session=...)`` biçiminde çağrılır.
    """
    _configure_styles(root)
    frame = ttk.Frame(root, padding=16)
    folder_var = tk.StringVar(value="")

    title = ttk.Label(frame, text="Fotografya", style="Fotografya.Title.TLabel")
    intro = ttk.Label(
        frame,
        text="Benzer fotoğrafları bir araya getir, fazlalıkları ayır.",
        style="Fotografya.Muted.TLabel",
    )
    hint = ttk.Label(
        frame,
        text="Fotoğraf klasörünü seçin, ardından bir tarama yöntemi belirleyin.",
        style="Fotografya.Body.TLabel",
    )
    entry = ttk.Entry(
        frame, textvariable=folder_var, width=52, style="Fotografya.TEntry"
    )
    browse = ttk.Button(
        frame,
        text="Gözat",
        style="Fotografya.Secondary.TButton",
        command=lambda: _browse(frame, folder_var),
    )
    method = ttk.Label(
        frame, text="Tarama yöntemi", style="Fotografya.Section.TLabel"
    )
    quick = ttk.Button(
        frame,
        text="Hızlı Ayır",
        style="Fotografya.TButton",
        command=lambda: _run("on_quick"),
    )
    full = ttk.Button(
        frame,
        text="Tam Tara",
        style="Fotografya.TButton",
        command=lambda: _run("on_full"),
    )
    quick_hint = ttk.Label(
        frame,
        text="Yalnızca birebir aynı dosyaları ayırır.",
        style="Fotografya.Card.TLabel",
        padding=(10, 6),
    )
    full_hint = ttk.Label(
        frame,
        text="Benzer görselleri de gruplar, kararını ister.",
        style="Fotografya.Card.TLabel",
        padding=(10, 6),
    )
    resume = ttk.Button(
        frame,
        text="Kaldığın yerden devam et",
        style="Fotografya.Secondary.TButton",
        command=lambda: _resume(),
        state="disabled",
    )

    title.grid(row=0, column=0, columnspan=3, sticky="w")
    intro.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 16))
    hint.grid(row=2, column=0, columnspan=3, sticky="w", pady=(0, 6))
    entry.grid(row=3, column=0, sticky="ew", ipady=4)
    browse.grid(row=3, column=1, sticky="w", padx=(8, 0))
    method.grid(row=4, column=0, columnspan=2, sticky="w", pady=(24, 8))
    quick.grid(row=5, column=0, sticky="ew")
    full.grid(row=5, column=1, sticky="ew", padx=(8, 0))
    quick_hint.grid(row=6, column=0, sticky="ew")
    full_hint.grid(row=6, column=1, sticky="ew", padx=(8, 0))
    resume.grid(row=7, column=0, columnspan=2, sticky="w", pady=(24, 0))
    frame.columnconfigure(0, weight=1, minsize=220)
    frame.columnconfigure(1, weight=1, minsize=220)

    def _run(key: str) -> None:
        folder = folder_var.get().strip().strip('"')
        if not folder:
            messagebox.showerror("Klasör gerekli", "Önce bir klasör seçin.", parent=frame)
            return
        callbacks[key](folder=Path(folder).expanduser())

    def _resume() -> None:
        sessions = list_sessions(APP_DATA)
        if not sessions:
            messagebox.showinfo(
                "Oturum yok", "Devam edilecek kayıtlı bir oturum bulunamadı.", parent=frame
            )
            return
        session = sessions[0] if len(sessions) == 1 else _choose_session(frame, sessions)
        if session is not None:
            callbacks["on_resume"](session=session)

    sessions = list_sessions(APP_DATA)
    if sessions:
        resume.configure(state="normal")

    return frame


def _browse(root: tk.Misc, folder_var: tk.StringVar) -> None:
    chosen = filedialog.askdirectory(parent=root, title="Fotoğraf klasörünü seçin")
    if chosen:
        folder_var.set(chosen)
