"""Grup inceleme ekranının saf seçim mantığı (dosya sistemi/Tkinter yok)."""

from pathlib import Path


def _ordered_unique(paths: list[Path]) -> list[Path]:
    """Yolları verilen sırayla korur, tekrarları atar."""
    seen: set[Path] = set()
    unique: list[Path] = []
    for path in paths:
        if path not in seen:
            seen.add(path)
            unique.append(path)
    return unique


def _claimed_paths(approved: list[list[Path]]) -> set[Path]:
    """Onaylanmış alt gruplardaki tüm yolları döndürür."""
    return {path for group in approved for path in group}


def normalize_selection(
    cluster: list[Path], selected: list[Path], approved: list[list[Path]]
) -> tuple[list[list[Path]], list[Path]]:
    """Seçimi küme sırasıyla yeni bir alt grup olarak onaylar.

    Önceden onaylanmış bir dosya yeniden onaylanmaz; küme dışındaki yollar
    ve tekrarlar atılır. Kalan dosyalar küme sırasıyla döndürülür. Girdiler
    değiştirilmez; yeni bir ``approved`` listesi üretilir.
    """
    result = [list(group) for group in approved]
    claimed = _claimed_paths(result)
    wanted = set(selected)
    members = _ordered_unique(cluster)

    subgroup = [path for path in members if path in wanted and path not in claimed]
    if subgroup:
        result.append(subgroup)
        claimed.update(subgroup)

    remaining = [path for path in members if path not in claimed]
    return result, remaining


def all_approved(cluster: list[Path], approved: list[list[Path]]) -> bool:
    """Kümenin bütün üyelerinin onaylandığını döndürür (sıra önemli değil)."""
    claimed = _claimed_paths(approved)
    return all(path in claimed for path in cluster)
