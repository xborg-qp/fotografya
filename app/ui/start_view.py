"""Başlangıç ekranı: klasör seçimi ve üç tarama eylemi."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app.session import Session, list_sessions, session_status


def _session_label(session: Session) -> str:
    name = Path(session.folder).name or session.folder
    suffix = " — klasör bulunamadı" if session_status(session) != "ready" else ""
    when = f" ({session.updated_at[:16]})" if session.updated_at else ""
    return f"{name}{when}{suffix}"


def _choose_session(root: tk.Misc, sessions: list[Session]) -> Session | None:
    """Birden fazla oturum arasından birini seçtiren küçük bir pencere."""
    dialog = tk.Toplevel(root)
    dialog.title("Kaldığın yerden devam et")
    dialog.transient(root)
    dialog.grab_set()
    dialog.resizable(False, False)

    ttk.Label(dialog, text="Devam edilecek oturumu seçin:", padding=(12, 12, 12, 4)).pack(
        anchor="w"
    )
    choices = [_session_label(session) for session in sessions]
    variable = tk.StringVar(value=choices[0])
    combo = ttk.Combobox(
        dialog, values=choices, state="readonly", textvariable=variable, width=46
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
        command=lambda: close(sessions[choices.index(variable.get())]),
    ).pack(side="left", padx=4)
    ttk.Button(buttons, text="Vazgeç", command=lambda: close(None)).pack(
        side="left", padx=4
    )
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
    frame = ttk.Frame(root, padding=16)
    folder_var = tk.StringVar(value="")

    hint = ttk.Label(
        frame,
        text="Fotoğraf klasörünü seçin, ardından bir tarama yöntemi belirleyin.",
    )
    entry = ttk.Entry(frame, textvariable=folder_var, width=52)
    browse = ttk.Button(frame, text="Gözat", command=lambda: _browse(frame, folder_var))
    quick = ttk.Button(frame, text="Hızlı Ayır", command=lambda: _run("on_quick"))
    full = ttk.Button(frame, text="Tam Tara", command=lambda: _run("on_full"))
    resume = ttk.Button(
        frame, text="Kaldığın yerden devam et", command=lambda: _resume(), state="disabled"
    )

    hint.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))
    entry.grid(row=1, column=0, sticky="ew", ipady=4)
    browse.grid(row=1, column=1, sticky="w", padx=(8, 0))
    quick.grid(row=2, column=0, sticky="w", pady=(16, 4))
    full.grid(row=2, column=1, sticky="w", padx=(8, 0), pady=(16, 4))
    resume.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
    frame.columnconfigure(0, weight=1)

    def _run(key: str) -> None:
        folder = folder_var.get().strip().strip('"')
        if not folder:
            messagebox.showerror("Klasör gerekli", "Önce bir klasör seçin.", parent=frame)
            return
        callbacks[key](folder=Path(folder).expanduser())

    def _resume() -> None:
        sessions = list_sessions(Path(__file__).resolve().parent.parent / "app_data")
        if not sessions:
            messagebox.showinfo(
                "Oturum yok", "Devam edilecek kayıtlı bir oturum bulunamadı.", parent=frame
            )
            return
        session = sessions[0] if len(sessions) == 1 else _choose_session(frame, sessions)
        if session is not None:
            callbacks["on_resume"](session=session)

    sessions = list_sessions(Path(__file__).resolve().parent.parent / "app_data")
    if sessions:
        resume.configure(state="normal")

    return frame


def _browse(root: tk.Misc, folder_var: tk.StringVar) -> None:
    chosen = filedialog.askdirectory(parent=root, title="Fotoğraf klasörünü seçin")
    if chosen:
        folder_var.set(chosen)
