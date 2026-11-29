"""Kaldığın yerden devam etmek için oturum kaydı.

Oturumlar kaynak klasör başına bir JSON dosyası olarak ``app_data/oturumlar``
altında tutulur. Yazımlar geçici dosya + atomik rename ile yapılır; bozuk veya
eksik kayıt okunamazsa ``None`` döner ve oturum listesine girmez.
"""

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

SCHEMA_VERSION = 1


@dataclass
class Session:
    """Tek bir kaynak klasöre ait devam edilebilir tarama oturumu."""

    folder: str
    mode: str
    phase: str
    clusters: list[list[str]]
    decisions: dict[str, list[list[str]]]
    undecodable: list[str] = field(default_factory=list)
    schema: int = SCHEMA_VERSION
    updated_at: str = ""
    files_scanned: int = 0
    groups: int = 0


def session_path(folder: Path, app_data: Path) -> Path:
    """Kaynak klasörün mutlak yolundan oturum dosyası yolunu türetir."""
    summary = hashlib.sha256(str(Path(folder).resolve()).encode("utf-8")).hexdigest()[:12]
    return Path(app_data) / "oturumlar" / f"{summary}.json"


def save_session(session: Session, path: Path) -> None:
    """Oturumu geçici dosya + atomik rename ile yazar."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp")
    tmp.write_text(
        json.dumps(asdict(session), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    tmp.replace(path)


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_cluster_list(value: object) -> bool:
    return isinstance(value, list) and all(_is_str_list(item) for item in value)


def _is_decision_map(value: object) -> bool:
    return isinstance(value, dict) and all(
        isinstance(key, str) and _is_cluster_list(item) for key, item in value.items()
    )


def load_session(path: Path) -> Session | None:
    """Oturumu okur; dosya yoksa, bozuksa veya eksikse ``None`` döndürür."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    if not isinstance(payload, dict):
        return None

    folder = payload.get("folder")
    mode = payload.get("mode")
    phase = payload.get("phase")
    clusters = payload.get("clusters")
    decisions = payload.get("decisions")
    undecodable = payload.get("undecodable", [])
    schema = payload.get("schema", SCHEMA_VERSION)
    updated_at = payload.get("updated_at", "")
    files_scanned = payload.get("files_scanned", 0)
    groups = payload.get("groups", 0)

    if not all(isinstance(value, str) for value in (folder, mode, phase, updated_at)):
        return None
    if not isinstance(schema, int) or isinstance(schema, bool):
        return None
    if any(
        not isinstance(value, int) or isinstance(value, bool) or value < 0
        for value in (files_scanned, groups)
    ):
        return None
    if not (
        _is_cluster_list(clusters)
        and _is_decision_map(decisions)
        and _is_str_list(undecodable)
    ):
        return None

    return Session(
        folder=folder,
        mode=mode,
        phase=phase,
        clusters=clusters,
        decisions=decisions,
        undecodable=undecodable,
        schema=schema,
        updated_at=updated_at,
        files_scanned=files_scanned,
        groups=groups,
    )


def list_sessions(app_data: Path) -> list[Session]:
    """Okunabilir oturumları en son kullanılandan eskiye doğru döndürür."""
    directory = Path(app_data) / "oturumlar"
    if not directory.is_dir():
        return []
    sessions: list[Session] = []
    for path in sorted(directory.glob("*.json")):
        session = load_session(path)
        if session is not None:
            sessions.append(session)
    return sorted(sessions, key=lambda session: session.updated_at, reverse=True)


def delete_session(path: Path) -> None:
    """Oturum dosyasını siler; zaten yoksa sessizce geçer."""
    Path(path).unlink(missing_ok=True)


def session_status(session: Session) -> str:
    """Kaynak klasör hâlâ varsa ``ready``, yoksa ``folder_missing`` döner."""
    return "ready" if Path(session.folder).is_dir() else "folder_missing"
