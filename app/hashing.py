"""Bayt özeti ve birebir dosya gruplama."""

import hashlib
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024


def file_fingerprint(path: Path) -> tuple[int, str] | None:
    """Dosyanın boyutunu ve SHA-256 özetini döndürür; okunamazsa ``None``."""
    try:
        digest = hashlib.sha256()
        size = 0
        with Path(path).open("rb") as stream:
            for chunk in iter(lambda: stream.read(_CHUNK_SIZE), b""):
                digest.update(chunk)
                size += len(chunk)
    except OSError:
        return None
    return size, digest.hexdigest()


def group_exact(paths: list[Path]) -> list[list[Path]]:
    """Aynı boyut ve özete sahip dosyaları gruplar.

    Yalnızca en az iki dosya içeren gruplar döndürülür; okunamayan dosyalar
    atlanır. Grup sırası ilk dosyanın girişteki sırasına, grup içi sıra
    ``as_posix()`` yol anahtarına göre belirlenir.
    """
    groups: dict[tuple[int, str], list[Path]] = {}
    for path in paths:
        fingerprint = file_fingerprint(path)
        if fingerprint is None:
            continue
        groups.setdefault(fingerprint, []).append(path)
    return [
        sorted(group, key=lambda path: path.as_posix())
        for group in groups.values()
        if len(group) >= 2
    ]
