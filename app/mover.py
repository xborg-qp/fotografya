"""Güvenli taşıma ve hareket günlüğü."""

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Move:
    """Tek bir taşıma emri: kaynak dosya ve hedef yol."""

    src: Path
    dst: Path


def group_name_for(reference: Path) -> str:
    """Referans dosya adından klasör için güvenli bir grup adı üretir."""
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(reference).stem)
    return name or "image"


def _unique_destination(dst: Path) -> Path:
    """Hedef mevcutsa ``-2``, ``-3`` … son ekiyle çakışmasız bir yol döndürür."""
    candidate = dst
    number = 2
    while candidate.exists():
        candidate = dst.with_name(f"{dst.stem}-{number}{dst.suffix}")
        number += 1
    return candidate


def plan_moves(reference: Path, extras: list[Path], root: Path) -> list[Move]:
    """Fazlalıkları ``fazlalıklar/<grup_adı>/`` içine taşıma planı kurar.

    Referans ana klasörde bırakılır; her fazlalığın uzantısı korunur ve
    mevcut bir hedefin üzerine yazılmaz.
    """
    group = group_name_for(reference)
    target_dir = Path(root) / "fazlalıklar" / group
    moves: list[Move] = []
    for index, extra in enumerate(extras, 1):
        extra = Path(extra)
        base = f"{index:02d}_{group}"
        dst = target_dir / f"{base}{extra.suffix}"
        moves.append(Move(extra, _unique_destination(dst)))
    return moves


class MoveJournal:
    """Taşınan dosyaların kaydı; ``app_data`` altında JSON olarak saklanır."""

    def __init__(self, entries: list[dict] | None = None) -> None:
        self.entries: list[dict] = entries if entries is not None else []

    @classmethod
    def load(cls, path: Path) -> "MoveJournal":
        """Günlüğü okur; dosya yoksa veya bozuksa boş günlük döndürür."""
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        if not isinstance(payload, dict):
            return cls()
        entries = payload.get("moves", [])
        if not isinstance(entries, list):
            return cls()
        return cls([entry for entry in entries if isinstance(entry, dict)])

    def save(self, path: Path) -> None:
        """Geçici dosya + atomik rename ile günlüğü yazar."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.tmp")
        tmp.write_text(
            json.dumps({"moves": self.entries}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(path)

    def has_moved(self, src: Path) -> bool:
        """Kaynak yol daha önce taşınmışsa ``True`` döndürür."""
        key = Path(src).as_posix()
        return any(
            isinstance(entry.get("src"), str)
            and Path(entry["src"]).as_posix() == key
            for entry in self.entries
        )

    def record(self, src: Path, dst: Path) -> None:
        """Bir taşımayı günlüğe ekler; aynı kaynağı iki kez kaydetmez."""
        if not self.has_moved(src):
            self.entries.append({"src": str(src), "dst": str(dst)})


def _forget_journal_entry(journal: MoveJournal, src: Path, dst: Path) -> None:
    """Tamamlanmayan taşımanın bellek içindeki kaydını kaldırır."""
    src_key = Path(src).as_posix()
    dst_key = Path(dst).as_posix()
    for index, entry in enumerate(journal.entries):
        recorded_src = entry.get("src")
        recorded_dst = entry.get("dst")
        if (
            isinstance(recorded_src, str)
            and isinstance(recorded_dst, str)
            and Path(recorded_src).as_posix() == src_key
            and Path(recorded_dst).as_posix() == dst_key
        ):
            del journal.entries[index]
            break


def execute_moves(
    moves: list[Move], journal: MoveJournal, journal_path: Path
) -> list[Move]:
    """Planı güvenle uygular ve gerçekleşen taşımaları günlüğe yazar.

    Günlükteki veya artık var olmayan kaynaklar atlanır. Hedef dizin
    oluşturulur, çakışma varsa yeni son ek seçilir; taşımadan sonra kayıt
    atomik biçimde kaydedilir. Kayıt sırasında hata oluşursa taşıma geri
    alınır; geri alma da başarısız olursa dosya hedefte kaldığı için günlük
    kaydı yeniden kurulur ve tüm hatalar birlikte yükseltilir.
    """
    done: list[Move] = []
    for move in moves:
        if journal.has_moved(move.src) or not move.src.exists():
            continue
        dst = _unique_destination(move.dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(move.src), str(dst))
        try:
            journal.record(move.src, dst)
            journal.save(journal_path)
        except Exception as error:
            if not move.src.exists() and dst.exists():
                try:
                    shutil.move(str(dst), str(move.src))
                except Exception as rollback_error:
                    # Dosya hedefte kaldı: taşıma gerçekleşti, günlük kaydı
                    # yeniden kurulmalı ki geri alınamayan taşıma kayıpsız olsun.
                    journal.record(move.src, dst)
                    save_error: Exception | None = None
                    try:
                        journal.save(journal_path)
                    except Exception as exc:
                        save_error = exc
                    detail = (
                        f"günlüğe yazma başarısız oldu ({error}); "
                        f"geri alma da başarısız oldu ({rollback_error})"
                    )
                    if save_error is not None:
                        detail += f"; günlük yeniden kaydedilemedi ({save_error})"
                    raise RuntimeError(detail) from error
            _forget_journal_entry(journal, move.src, dst)
            raise
        done.append(Move(move.src, dst))
    return done
