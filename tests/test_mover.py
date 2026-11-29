import json
from pathlib import Path

import pytest

from app import mover
from app.mover import (
    Move,
    MoveJournal,
    execute_moves,
    group_name_for,
    plan_moves,
)


def test_plan_moves_preserves_each_extra_suffix(tmp_path):
    ref = tmp_path / "a.jpg"; ref.write_bytes(b"x")
    e1 = tmp_path / "b.jpg"; e1.write_bytes(b"x")
    e2 = tmp_path / "c.jpeg"; e2.write_bytes(b"x")
    moves = plan_moves(ref, [e1, e2], tmp_path)
    assert [m.dst.name for m in moves] == ["01_a.jpg", "02_a.jpeg"]
    assert all(m.dst.parent == tmp_path / "fazlalıklar" / "a" for m in moves)


def test_plan_moves_avoids_existing_destination(tmp_path):
    ref = tmp_path / "a.jpg"; ref.write_bytes(b"x")
    extra = tmp_path / "b.jpg"; extra.write_bytes(b"x")
    target_dir = tmp_path / "fazlalıklar" / "a"; target_dir.mkdir(parents=True)
    (target_dir / "01_a.jpg").write_text("yabancı dosya", encoding="utf-8")
    assert plan_moves(ref, [extra], tmp_path)[0].dst.name == "01_a-2.jpg"
    assert (target_dir / "01_a.jpg").read_text(encoding="utf-8") == "yabancı dosya"


def test_execute_moves_skips_journaled_source(tmp_path):
    src = tmp_path / "b.jpg"; src.write_bytes(b"x")
    move = Move(src, tmp_path / "fazlalıklar" / "a" / "01_a.jpg")
    journal = MoveJournal(); journal.record(src, move.dst)
    journal_path = tmp_path / "app_data" / "moves.json"
    assert execute_moves([move], journal, journal_path) == []
    assert src.exists()


def test_group_name_for_cleans_reference_stem():
    assert group_name_for(Path("klasor/Foto 01 (kopya).JPG")) == "Foto_01_kopya_"


def test_group_name_for_falls_back_to_image_when_stem_is_empty():
    assert group_name_for(Path("")) == "image"


def test_journal_round_trip_records_moves_and_detects_source(tmp_path):
    src = tmp_path / "b.jpg"; src.write_bytes(b"x")
    dst = tmp_path / "fazlalıklar" / "a" / "01_a.jpg"
    journal_path = tmp_path / "app_data" / "moves.json"
    journal = MoveJournal()
    assert journal.has_moved(src) is False
    journal.record(src, dst)
    assert journal.has_moved(src) is True
    journal.save(journal_path)
    reloaded = MoveJournal.load(journal_path)
    assert reloaded.has_moved(src) is True
    assert reloaded.entries == [{"src": str(src), "dst": str(dst)}]


def test_journal_save_is_atomic_without_leftover_tmp(tmp_path):
    journal_path = tmp_path / "app_data" / "moves.json"
    journal = MoveJournal()
    journal.save(journal_path)
    assert not (tmp_path / "app_data" / "moves.json.tmp").exists()
    assert json.loads(journal_path.read_text(encoding="utf-8")) == {"moves": []}


def test_execute_moves_moves_source_and_journals_destination(tmp_path):
    ref = tmp_path / "a.jpg"; ref.write_bytes(b"x")
    extra = tmp_path / "b.jpg"; extra.write_bytes(b"x")
    move = plan_moves(ref, [extra], tmp_path)[0]
    journal = MoveJournal()
    journal_path = tmp_path / "app_data" / "moves.json"
    assert execute_moves([move], journal, journal_path) == [move]
    assert not extra.exists()
    assert move.dst.read_bytes() == b"x"
    assert journal.has_moved(extra)
    assert MoveJournal.load(journal_path).has_moved(extra)
    assert execute_moves([move], journal, journal_path) == []


def test_execute_moves_does_not_overwrite_existing_destination(tmp_path):
    src = tmp_path / "b.jpg"; src.write_bytes(b"x")
    dst = tmp_path / "fazlalıklar" / "a" / "01_a.jpg"
    dst.parent.mkdir(parents=True)
    dst.write_text("yabancı dosya", encoding="utf-8")
    move = Move(src, dst)
    done = execute_moves([move], MoveJournal(), tmp_path / "app_data" / "moves.json")
    assert [m.dst.name for m in done] == ["01_a-2.jpg"]
    assert dst.read_text(encoding="utf-8") == "yabancı dosya"
    assert done[0].dst.read_bytes() == b"x"


def test_execute_moves_rolls_back_when_journal_save_fails(tmp_path, monkeypatch):
    src = tmp_path / "b.jpg"; src.write_bytes(b"x")
    dst = tmp_path / "fazlalıklar" / "a" / "01_a.jpg"
    move = Move(src, dst)
    journal = MoveJournal()
    original_save = journal.save
    calls = []

    def fail_once(path):
        calls.append(path)
        if len(calls) == 1:
            raise OSError("disk full")
        return original_save(path)

    monkeypatch.setattr(journal, "save", fail_once)
    with pytest.raises(OSError, match="disk full"):
        execute_moves([move], journal, tmp_path / "app_data" / "moves.json")
    assert src.exists()
    assert src.read_bytes() == b"x"
    assert not dst.exists()
    assert journal.has_moved(src) is False


def test_execute_moves_rejournals_when_rollback_fails(tmp_path, monkeypatch):
    src = tmp_path / "b.jpg"; src.write_bytes(b"x")
    dst = tmp_path / "fazlalıklar" / "a" / "01_a.jpg"
    move = Move(src, dst)
    journal = MoveJournal()
    journal_path = tmp_path / "app_data" / "moves.json"
    original_save = journal.save
    saves = []

    def fail_first_save(path):
        saves.append(path)
        if len(saves) == 1:
            raise OSError("disk full")
        return original_save(path)

    monkeypatch.setattr(journal, "save", fail_first_save)

    real_move = mover.shutil.move
    move_calls = []

    def fail_second_move(source, target):
        move_calls.append((Path(source), Path(target)))
        if len(move_calls) == 2:
            raise OSError("rollback failed")
        return real_move(source, target)

    monkeypatch.setattr(mover.shutil, "move", fail_second_move)

    with pytest.raises(RuntimeError) as caught:
        execute_moves([move], journal, journal_path)
    message = str(caught.value)
    assert "disk full" in message
    assert "rollback failed" in message
    assert dst.exists()
    assert dst.read_bytes() == b"x"
    assert not src.exists()
    assert journal.has_moved(src) is True
    assert json.loads(journal_path.read_text(encoding="utf-8"))["moves"] == [
        {"src": str(src), "dst": str(dst)}
    ]


def test_execute_moves_reports_second_save_failure_after_rollback_fails(tmp_path, monkeypatch):
    src = tmp_path / "b.jpg"; src.write_bytes(b"x")
    dst = tmp_path / "fazlalıklar" / "a" / "01_a.jpg"
    move = Move(src, dst)
    journal = MoveJournal()
    journal_path = tmp_path / "app_data" / "moves.json"

    def always_fail_save(path):
        raise OSError("disk full")

    monkeypatch.setattr(journal, "save", always_fail_save)

    real_move = mover.shutil.move
    move_calls = []

    def fail_second_move(source, target):
        move_calls.append((Path(source), Path(target)))
        if len(move_calls) == 2:
            raise OSError("rollback failed")
        return real_move(source, target)

    monkeypatch.setattr(mover.shutil, "move", fail_second_move)

    with pytest.raises(RuntimeError) as caught:
        execute_moves([move], journal, journal_path)
    message = str(caught.value)
    assert "disk full" in message
    assert "rollback failed" in message
    assert "yeniden kaydedilemedi" in message
    assert dst.exists()
    assert not src.exists()
    assert journal.has_moved(src) is True
