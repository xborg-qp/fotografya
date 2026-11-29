"""Fotografya masaüstü uygulamasının giriş noktası.

Başlatıcı ``app/main.py`` yolunu doğrudan çalıştırdığı için paketin kökü
``sys.path``'e eklenir; böylece ``app.*`` içe aktarmaları her dizinden çalışır.
"""

import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.mover import MoveJournal  # noqa: E402
from app.paths import APP_DATA  # noqa: E402
from app.scanner import (  # noqa: E402
    FullSession,
    approve_cluster,
    defer_cluster,
    finish_full,
    prepare_full,
    reject_cluster,
    relocate_session,
    run_quick,
)
from app.session import (  # noqa: E402
    Session,
    list_sessions,
    load_session,
    session_path,
    session_status,
)
from app.ui.group_view import create_group_view  # noqa: E402
from app.ui.result_view import create_result_view  # noqa: E402
from app.ui.selection import all_approved  # noqa: E402
from app.ui.start_view import create_start_view  # noqa: E402
from app.ui.theme import COLORS, apply_theme, ui_font  # noqa: E402

_DEFER_PREFIX = "defer:"
_REJECT_PREFIX = "reject:"


def _ask_resume_or_restart(root: tk.Misc, session: Session) -> str | None:
    """Bitmemiş oturum için devam et / baştan tara / vazgeç sorusu."""
    dialog = tk.Toplevel(root)
    dialog.configure(background=COLORS["bg"])
    dialog.title("Tam Tara oturumu")
    dialog.transient(root)
    dialog.grab_set()
    dialog.resizable(False, False)

    ttk.Label(
        dialog,
        text=(
            "Bu klasör için bitmemiş bir Tam Tara oturumu var:\n"
            f"{session.folder}\n\n"
            "Kaldığın yerden devam edebilir veya baştan tarayabilirsin."
        ),
        padding=(12, 12, 12, 4),
        wraplength=440,
    ).pack(anchor="w")

    picked: dict[str, str | None] = {}

    def choose(value: str | None) -> None:
        picked["value"] = value
        dialog.destroy()

    buttons = ttk.Frame(dialog, padding=(12, 8, 12, 12))
    ttk.Button(
        buttons,
        text="Kaldığın yerden devam et",
        command=lambda: choose("resume"),
    ).pack(side="left", padx=(0, 6))
    ttk.Button(buttons, text="Baştan tara", command=lambda: choose("restart")).pack(
        side="left", padx=(0, 6)
    )
    ttk.Button(buttons, text="Vazgeç", command=lambda: choose(None)).pack(side="left")
    buttons.pack()
    dialog.protocol("WM_DELETE_WINDOW", lambda: choose(None))
    root.wait_window(dialog)
    return picked.get("value")


class App:
    """Ekranlar arası geçişi ve arka plan işlerini yönetir."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.full: FullSession | None = None
        self.index = 0
        self._queue: queue.Queue = queue.Queue()
        self._busy = False
        self._content_states: dict[tk.Misc, str] = {}

        status_bar = ttk.Frame(root, padding=(12, 6))
        self.status_var = tk.StringVar(value="Hazır")
        ttk.Label(
            status_bar, textvariable=self.status_var, font=ui_font(9), anchor="w"
        ).pack(side="left", fill="x", expand=True)
        self.progress = ttk.Progressbar(status_bar, mode="indeterminate", length=140)
        self.progress.pack(side="right", padx=(12, 0))
        status_bar.pack(side="bottom", fill="x")

        self.content = ttk.Frame(root, padding=12)
        self.content.pack(side="top", fill="both", expand=True)

        # Tk çağrıları yalnızca ana thread'de yapılabilir; sonuçlar kuyruktan
        # bu yoklayıcı ile alınır (after yine ana thread'de çağrılır).
        root.after(100, self._poll)

    def _poll(self) -> None:
        completed = False
        failed = False
        while True:
            try:
                kind, callback, value = self._queue.get_nowait()
            except queue.Empty:
                break
            self._busy = False
            completed = True
            if kind == "error":
                failed = True
                self._on_error(value)
            else:
                try:
                    callback(value)
                except Exception as error:
                    failed = True
                    self._on_error(error)
        # Geri çağrı yeni bir iş başlatmışsa durum çubuğu o işe ait kalsın.
        if completed and not self._busy:
            self._set_content_enabled(True)
            self.progress.stop()
            self.status_var.set("Hata" if failed else "Tamamlandı")
        self.root.after(100, self._poll)

    def _clear(self) -> None:
        for child in list(self.content.winfo_children()):
            child.destroy()

    def _set_content_enabled(self, enabled: bool) -> None:
        """İçerik ağacını kilitler veya ilk durumuna döndürür."""
        self._content_states = {
            widget: state
            for widget, state in self._content_states.items()
            if widget.winfo_exists()
        }

        def walk(widget: tk.Misc) -> None:
            for child in widget.winfo_children():
                if "state" in child.keys():
                    if child not in self._content_states:
                        self._content_states[child] = str(child.cget("state"))
                    child.configure(
                        state=self._content_states[child] if enabled else "disabled"
                    )
                walk(child)

        walk(self.content)

    def _on_error(self, error: Exception) -> None:
        messagebox.showerror("Hata", str(error), parent=self.root)
        self.status_var.set("Hata")
        # İyimser "kaydediliyor…" durumunu gerçek oturum kaydıyla değiştir;
        # başarısız onay/erteleme sonrası eski ekran yanlış bilgi vermesin.
        if self.full is not None and 0 <= self.index < len(self.full.session.clusters):
            self._show_group_or_finish()

    def _run(self, work, done, status: str = "Taranıyor…") -> None:
        """Uzun işi thread'de yapar, sonucu kuyruk üzerinden UI'ye döndürür.

        Çalışmakta olan bir iş varken yeni istekler yok sayılır; çift tıklama
        aynı klasörü iki kez taramaz.
        """
        if self._busy:
            self.status_var.set("İşlem sürüyor, lütfen bekleyin")
            return
        self._busy = True
        self._set_content_enabled(False)
        self.status_var.set(status)
        self.progress.start()

        def target() -> None:
            try:
                result = work()
            except Exception as error:
                self._queue.put(("error", None, error))
                return
            self._queue.put(("ok", done, result))

        threading.Thread(target=target, daemon=True).start()

    def show_start(self) -> None:
        self._clear()
        frame = create_start_view(
            self.content,
            {
                "on_quick": self.on_quick,
                "on_full": self.on_full,
                "on_resume": self.on_resume,
            },
        )
        frame.pack(fill="both", expand=True)

    def show_result(self, summary) -> None:
        self._clear()
        frame = create_result_view(self.content, summary)
        frame.pack(fill="both", expand=True)
        ttk.Button(frame, text="Başlangıç ekranına dön", command=self.show_start).pack(
            anchor="w", pady=(12, 0)
        )

    def on_quick(self, folder: Path) -> None:
        folder = Path(folder).expanduser()

        def work():
            return run_quick(folder, APP_DATA)

        def done(summary):
            summary.folder = folder
            self.show_result(summary)

        self._run(work, done, status="Taranıyor…")

    def on_full(self, folder: Path) -> None:
        folder = Path(folder).expanduser().resolve()
        unfinished = [
            session
            for session in list_sessions(APP_DATA)
            if session.mode == "full"
            and session.phase != "done"
            and session_status(session) == "ready"
            and _same_folder(session.folder, folder)
        ]
        if unfinished:
            choice = _ask_resume_or_restart(self.root, unfinished[0])
            if choice == "resume":
                self.on_resume(unfinished[0])
                return
            if choice != "restart":
                return

        def work():
            return prepare_full(folder, APP_DATA)

        self._run(work, self._start_review, status="Taranıyor…")

    def on_resume(self, session: Session) -> None:
        folder = Path(session.folder).expanduser()
        if session_status(session) != "ready":
            chosen = filedialog.askdirectory(
                parent=self.root, title="Klasörün yeni konumunu seçin"
            )
            if not chosen:
                return
            new_folder = Path(chosen).expanduser()
            relocate_session(session, folder, new_folder, APP_DATA)
            folder = new_folder

        def work():
            loaded = load_session(session_path(folder, APP_DATA))
            if loaded is None:
                raise RuntimeError("Oturum kaydı okunamadı.")
            journal_path = APP_DATA / "moves.json"
            return FullSession(
                loaded, folder, MoveJournal.load(journal_path), journal_path
            )

        self._run(work, self._start_review, status="Taranıyor…")

    def _start_review(self, full: FullSession) -> None:
        self.full = full
        self.index = self._next_pending(0)
        self._show_group_or_finish()

    def _next_pending(self, start: int) -> int:
        """İşaretsiz veya yarım kalmış ilk kümenin indeksini döndürür.

        Yalnızca tamamı onaylanmış, reddedilmiş veya ertelenmiş kümeler
        atlanır; kısmen onaylanmış küme kalan görselleriyle tekrar gösterilir.
        """
        assert self.full is not None
        clusters = self.full.session.clusters
        for index in range(start, len(clusters)):
            decisions = self.full.session.decisions
            if (
                f"{_DEFER_PREFIX}{index}" in decisions
                or f"{_REJECT_PREFIX}{index}" in decisions
            ):
                continue
            record = decisions.get(str(index))
            if record is not None:
                approved = [[Path(item) for item in group] for group in record]
                members = [Path(item) for item in clusters[index]]
                if all_approved(members, approved):
                    continue
            return index
        return len(clusters)

    def _show_group_or_finish(self) -> None:
        assert self.full is not None
        if self.index >= len(self.full.session.clusters):
            full = self.full

            def work():
                return finish_full(full)

            def done(summary):
                summary.folder = full.root
                self.show_result(summary)

            self._run(work, done, status="Kaydediliyor…")
            return

        index = self.index
        cluster = [Path(item) for item in self.full.session.clusters[index]]
        approved = [
            [Path(item) for item in group]
            for group in self.full.session.decisions.get(str(index), [])
        ]
        self._clear()
        frame = create_group_view(
            self.content,
            cluster,
            {
                "on_approve": self._approve(index, cluster),
                "on_defer": self._advance(lambda: defer_cluster(self.full, index)),
                "on_reject": self._advance(lambda: reject_cluster(self.full, index)),
                "approved": approved,
                "progress": (
                    f"{index + 1} / {len(self.full.session.clusters)} grup"
                ),
            },
        )
        frame.pack(fill="both", expand=True)

    def _approve(self, index: int, cluster: list[Path]):
        def on_approve(selected):
            full = self.full
            subgroups = [[Path(item) for item in group] for group in selected]

            def work():
                return approve_cluster(full, index, subgroups)

            def done(_moves):
                # group_view seçimi normalize ederek gönderdi; yeni alt grubun
                # tamamı onaysa otomatik olarak sonraki kümeye geçilir.
                if all_approved(cluster, subgroups):
                    self.index = self._next_pending(index + 1)
                    self._show_group_or_finish()

            self._run(work, done, status="Kaydediliyor…")

        return on_approve

    def _advance(self, work):
        def callback() -> None:
            self._run(work, self._next_group, status="Kaydediliyor…")

        return callback

    def _next_group(self, _result) -> None:
        self.index = self._next_pending(self.index + 1)
        self._show_group_or_finish()


def _same_folder(folder: str, target: Path) -> bool:
    try:
        return Path(folder).expanduser().resolve() == target
    except OSError:
        return False


def launch() -> None:
    """Uygulamayı başlatır ve Tk olay döngüsünü çalıştırır."""
    root = tk.Tk()
    apply_theme(root)
    root.title("Fotografya")
    root.minsize(860, 600)
    app = App(root)
    root.fotografya_app = app  # type: ignore[attr-defined]  # yaşam süresi
    app.show_start()
    root.mainloop()


if __name__ == "__main__":
    launch()
