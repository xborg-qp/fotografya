"""Tarama orkestrasyonu: hızlı ve devam edilebilir tam tarama modları."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from app.discovery import discover_images
from app.hashing import group_exact
from app.mover import Move, MoveJournal, execute_moves, plan_moves
from app.session import Session, delete_session, save_session, session_path
from app.similarity import DEFAULT_THRESHOLD, cluster_similar, perceptual_hash

_EXCLUDED_DIRS = frozenset({"fazlalıklar", "app_data"})
_DEFER_PREFIX = "defer:"
_REJECT_PREFIX = "reject:"


@dataclass
class RunSummary:
    """Bir taramanın sonuç özeti."""

    files_scanned: int
    groups: int
    moved: int
    undecodable: list[str] = field(default_factory=list)
    deferred: list[str] = field(default_factory=list)


@dataclass
class FullSession:
    """Tam taramanın devam edilebilir durumu."""

    session: Session
    root: Path
    journal: MoveJournal
    journal_path: Path


def _discover_source_images(root: Path) -> list[Path]:
    """Kaynak görselleri keşfeder; üretim ve uygulama klasörlerini atlar."""
    root = Path(root)
    return [
        path
        for path in discover_images(root)
        if not _EXCLUDED_DIRS.intersection(path.relative_to(root).parts[:-1])
    ]


def _quick_pass(
    root: Path, journal: MoveJournal, journal_path: Path
) -> tuple[list[Path], list[list[Path]], int]:
    """Birebir aynı dosyaları bulur ve fazlalıkları taşır."""
    files = _discover_source_images(root)
    exact_groups = group_exact(files)
    moved = 0
    for group in exact_groups:
        moves = plan_moves(group[0], group[1:], root)
        moved += len(execute_moves(moves, journal, journal_path))
    return files, exact_groups, moved


def _save(full: FullSession) -> None:
    """Oturumu atomik biçimde kaydeder."""
    full.session.updated_at = datetime.now(timezone.utc).isoformat()
    save_session(full.session, session_path(full.root, full.journal_path.parent))


def _decision_keys(cluster_index: int) -> tuple[str, str, str]:
    return (
        str(cluster_index),
        f"{_DEFER_PREFIX}{cluster_index}",
        f"{_REJECT_PREFIX}{cluster_index}",
    )


def _check_index(full: FullSession, cluster_index: int) -> None:
    if not isinstance(cluster_index, int) or isinstance(cluster_index, bool):
        raise IndexError("küme indeksi bir tam sayı olmalı")
    if not 0 <= cluster_index < len(full.session.clusters):
        raise IndexError(f"küme indeksi dışında: {cluster_index}")


def _set_decision(
    full: FullSession,
    cluster_index: int,
    key: str,
    value: list[list[str]],
    clear_approval: bool,
) -> None:
    """Bir kümenin önceki kararını temizler ve yenisini yazar.

    Önceki ``defer:``/``reject:`` anahtarları her zaman silinir; sayısal onay
    kaydı yalnızca ``clear_approval`` ``True`` ise silinir (erteleme/red onayı
    korur).
    """
    numeric_key, defer_key, reject_key = _decision_keys(cluster_index)
    full.session.decisions.pop(defer_key, None)
    full.session.decisions.pop(reject_key, None)
    if clear_approval:
        full.session.decisions.pop(numeric_key, None)
    full.session.decisions[key] = value
    _save(full)


def _claimed_paths(full: FullSession) -> set[Path]:
    """Onaylanmış veya daha önce taşınmış dosyaları döndürür."""
    claimed = {
        Path(entry["src"])
        for entry in full.journal.entries
        if isinstance(entry.get("src"), str)
    }
    for key, subgroups in full.session.decisions.items():
        if not key.isdigit() or key != str(int(key)):
            continue
        for group in subgroups:
            claimed.update(Path(item) for item in group)
    return claimed


def run_quick(root: Path, app_data: Path) -> RunSummary:
    """Yalnızca bayt özdeşlerini taşıyarak hızlı tarama yapar."""
    root = Path(root)
    app_data = Path(app_data)
    journal_path = app_data / "moves.json"
    journal = MoveJournal.load(journal_path)
    files, exact_groups, moved = _quick_pass(root, journal, journal_path)
    return RunSummary(files_scanned=len(files), groups=len(exact_groups), moved=moved)


def prepare_full(
    root: Path, app_data: Path, threshold: int = DEFAULT_THRESHOLD
) -> FullSession:
    """Hızlı geçişi uygular, kalan dosyaları benzerliğe göre kümeler."""
    root = Path(root)
    app_data = Path(app_data)
    journal_path = app_data / "moves.json"
    journal = MoveJournal.load(journal_path)
    files, exact_groups, _ = _quick_pass(root, journal, journal_path)

    exact_members = {path for group in exact_groups for path in group}
    candidates = [path for path in files if path not in exact_members]
    hashes = [(path, perceptual_hash(path)) for path in candidates]
    undecodable = [path.name for path, value in hashes if value is None]
    clusters = cluster_similar(hashes, threshold)

    session = Session(
        folder=str(root),
        mode="full",
        phase="review",
        clusters=[[str(path) for path in group] for group in clusters],
        decisions={},
        undecodable=undecodable,
        files_scanned=len(files),
        groups=len(exact_groups) + len(clusters),
    )
    full = FullSession(session, root, journal, journal_path)
    _save(full)
    return full


def approve_cluster(
    full: FullSession, cluster_index: int, subgroups: list[list[Path]]
) -> list[Move]:
    """Onaylanan alt grupların fazlalıklarını taşır ve kararı kaydeder."""
    _check_index(full, cluster_index)
    claimed = _claimed_paths(full)
    done: list[Move] = []
    approved: list[list[str]] = []

    for subgroup in subgroups:
        paths = [Path(item) for item in subgroup]
        extras: list[Path] = []
        group_record: list[str] = []
        for position, path in enumerate(paths):
            group_record.append(str(path))
            if position == 0:
                claimed.add(path)
                continue
            if path in claimed:
                continue
            claimed.add(path)
            extras.append(path)
        if extras:
            moves = plan_moves(paths[0], extras, full.root)
            done.extend(execute_moves(moves, full.journal, full.journal_path))
        approved.append(group_record)

    _set_decision(full, cluster_index, str(cluster_index), approved, clear_approval=True)
    return done


def defer_cluster(full: FullSession, cluster_index: int) -> None:
    """Kümeyi kararsız olarak işaretler; dosyalara dokunmaz."""
    _check_index(full, cluster_index)
    _set_decision(full, cluster_index, f"{_DEFER_PREFIX}{cluster_index}", [], clear_approval=False)


def reject_cluster(full: FullSession, cluster_index: int) -> None:
    """Kümedeki dosyaların farklı olduğunu işaretler; taşıma yapmaz."""
    _check_index(full, cluster_index)
    _set_decision(full, cluster_index, f"{_REJECT_PREFIX}{cluster_index}", [], clear_approval=False)


def _moved_in_scope(full: FullSession) -> int:
    """Bu kaynak klasöre ait günlük kayıtlarının sayısını döndürür."""
    target = (full.root / "fazlalıklar").resolve()
    count = 0
    for entry in full.journal.entries:
        dst = entry.get("dst")
        if not isinstance(dst, str):
            continue
        try:
            Path(dst).resolve().relative_to(target)
        except (ValueError, OSError):
            continue
        count += 1
    return count


def finish_full(full: FullSession) -> RunSummary:
    """Tam taramayı tamamlar ve sonuç özetini döndürür."""
    deferred: list[str] = []
    claimed = _claimed_paths(full)
    for index, group in enumerate(full.session.clusters):
        if f"{_DEFER_PREFIX}{index}" in full.session.decisions:
            deferred.extend(
                Path(path).name for path in group if Path(path) not in claimed
            )
    moved = _moved_in_scope(full)
    files_scanned = (
        full.session.files_scanned
        if full.session.files_scanned
        else len(_discover_source_images(full.root)) + moved
    )
    groups = full.session.groups if full.session.groups else len(full.session.clusters)
    full.session.phase = "done"
    _save(full)
    return RunSummary(
        files_scanned=files_scanned,
        groups=groups,
        moved=moved,
        undecodable=list(full.session.undecodable),
        deferred=deferred,
    )


def _rebase_path(value: str, old_root: Path, new_root: Path) -> str:
    """Yolu ``old_root`` altından ``new_root`` altına sözcüksel (lexical) taşır.

    Dosya sistemine dokunulmaz; kök altında olmayan yollar değişmez.
    """
    path = Path(value)
    try:
        relative = path.relative_to(old_root)
    except ValueError:
        return value
    return str(new_root / relative)


def relocate_session(
    session: Session, old_folder: Path, new_folder: Path, app_data: Path
) -> Session:
    """Kaynak klasörü taşınmış bir oturumu yeni köke göre yeniden tabanlar.

    ``session.folder``, küme üyeleri ve karar yolları sözcüksel olarak
    ``old_folder`` -> ``new_folder`` yeniden tabanlanır; ``undecodable`` yalnızca
    dosya adı olduğu için dokunulmaz. Oturum
    ``session_path(new_folder, app_data)`` altına kaydedilir; eski oturum
    dosyası yol değiştiyse silinir. ``app_data/moves.json`` hareket günlüğünde
    eski kök altındaki ``src``/``dst`` yolları da yeniden tabanlanır ve günlük
    geçici dosya + atomik rename ile kaydedilir. Şema sürümü değişmez.
    """
    old_root = Path(old_folder)
    new_root = Path(new_folder)
    app_data = Path(app_data)

    session.folder = _rebase_path(session.folder, old_root, new_root)
    session.clusters = [
        [_rebase_path(member, old_root, new_root) for member in cluster]
        for cluster in session.clusters
    ]
    session.decisions = {
        key: [
            [_rebase_path(member, old_root, new_root) for member in group]
            for group in members
        ]
        for key, members in session.decisions.items()
    }

    old_path = session_path(old_root, app_data)
    new_path = session_path(new_root, app_data)
    save_session(session, new_path)
    if old_path != new_path:
        delete_session(old_path)

    journal_path = app_data / "moves.json"
    journal = MoveJournal.load(journal_path)
    for entry in journal.entries:
        for field_name in ("src", "dst"):
            value = entry.get(field_name)
            if isinstance(value, str):
                entry[field_name] = _rebase_path(value, old_root, new_root)
    journal.save(journal_path)

    return session
