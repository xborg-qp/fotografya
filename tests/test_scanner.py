from app.mover import MoveJournal
from app.scanner import (
    FullSession,
    approve_cluster,
    finish_full,
    prepare_full,
)
from app.session import load_session, session_path


def test_exact_files_excluded_from_similarity_clusters(tmp_path):
    a = tmp_path / "a.jpg"; a.write_bytes(b"same")
    b = tmp_path / "b.jpg"; b.write_bytes(b"same")
    full = prepare_full(tmp_path, tmp_path / "app_data")
    assert all(str(a) not in c and str(b) not in c for c in full.session.clusters)
    assert (tmp_path / "fazlalıklar" / "a" / "01_a.jpg").exists()


def test_resume_does_not_move_twice(tmp_path):
    from PIL import Image
    for name, quality in (("a.jpg", 95), ("b.jpg", 70)):
        img = Image.new("L", (32, 32))
        for x in range(32):
            for y in range(32):
                img.putpixel((x, y), 255 if x % 8 < 4 else 0)
        img.save(tmp_path / name, quality=quality)
    full = prepare_full(tmp_path, tmp_path / "app_data")
    assert full.session.clusters
    approve_cluster(full, 0, [[tmp_path / "a.jpg", tmp_path / "b.jpg"]])
    first = sorted(str(p) for p in (tmp_path / "fazlalıklar").rglob("*.jpg"))
    again = load_session(session_path(tmp_path, tmp_path / "app_data"))
    full2 = FullSession(again, tmp_path, MoveJournal.load(full.journal_path), full.journal_path)
    approve_cluster(full2, 0, [[tmp_path / "a.jpg", tmp_path / "b.jpg"]])
    assert sorted(str(p) for p in (tmp_path / "fazlalıklar").rglob("*.jpg")) == first


def test_undecodable_files_are_reported(tmp_path):
    p = tmp_path / "camera.raw"; p.write_bytes(b"unknown bytes")
    full = prepare_full(tmp_path, tmp_path / "app_data")
    assert "camera.raw" in finish_full(full).undecodable


def test_summary_counts_include_quick_groups(tmp_path):
    from PIL import Image

    a = tmp_path / "a.jpg"; a.write_bytes(b"same")
    b = tmp_path / "b.jpg"; b.write_bytes(b"same")
    Image.new("L", (32, 32), 128).save(tmp_path / "c.jpg")
    app_data = tmp_path / "app_data"

    full = prepare_full(tmp_path, app_data)
    assert full.session.clusters == []
    summary = finish_full(full)
    assert (summary.files_scanned, summary.groups, summary.moved) == (3, 1, 1)

    again = load_session(session_path(tmp_path, app_data))
    assert again is not None
    assert (again.files_scanned, again.groups) == (3, 1)


def test_approve_then_defer_keeps_moved_files_out_of_undecided(tmp_path):
    from PIL import Image

    from app.scanner import defer_cluster

    for name, quality in (("a.jpg", 95), ("b.jpg", 70), ("c.jpg", 60)):
        img = Image.new("L", (32, 32))
        for x in range(32):
            for y in range(32):
                img.putpixel((x, y), 255 if x % 8 < 4 else 0)
        img.save(tmp_path / name, quality=quality)

    full = prepare_full(tmp_path, tmp_path / "app_data")
    assert len(full.session.clusters) == 1
    assert len(full.session.clusters[0]) == 3

    a = tmp_path / "a.jpg"
    b = tmp_path / "b.jpg"
    approve_cluster(full, 0, [[a, b]])
    assert not b.exists()  # b taşındı

    defer_cluster(full, 0)
    summary = finish_full(full)

    assert "c.jpg" in summary.deferred
    assert "a.jpg" not in summary.deferred
    assert "b.jpg" not in summary.deferred
    assert summary.moved == 1
    # Onaylanan bilgi korunmalı
    assert full.session.decisions["0"] == [[str(a), str(b)]]


def test_relocate_session_rebases_paths_and_journal_and_resumes(tmp_path):
    import json
    import shutil
    from pathlib import Path

    from PIL import Image

    from app.mover import MoveJournal
    from app.scanner import FullSession, relocate_session

    photos = tmp_path / "photos"
    photos.mkdir()
    app_data = tmp_path / "app_data"

    # Birebir aynı çift (hareket günlüğü kaydı üretir)
    Image.new("L", (32, 32), 128).save(photos / "exact1.jpg")
    shutil.copyfile(photos / "exact1.jpg", photos / "exact2.jpg")

    # İki benzer görsel (bir küme oluşturur)
    for name, quality in (("sim1.jpg", 95), ("sim2.jpg", 70)):
        img = Image.new("L", (32, 32))
        for x in range(32):
            for y in range(32):
                img.putpixel((x, y), 255 if x % 8 < 4 else 0)
        img.save(photos / name, quality=quality)

    full = prepare_full(photos, app_data)
    session = full.session
    assert len(session.clusters) == 1 and len(session.clusters[0]) == 2

    journal_path = app_data / "moves.json"
    old_journal = json.loads(journal_path.read_text(encoding="utf-8"))
    assert len(old_journal["moves"]) == 1  # birebir taşıma kaydı
    old_src = old_journal["moves"][0]["src"]
    old_dst = old_journal["moves"][0]["dst"]
    assert old_src.startswith(str(photos))
    assert old_dst.startswith(str(photos))

    old_folder = photos
    new_folder = tmp_path / "photos_moved"
    shutil.move(str(old_folder), str(new_folder))

    relocated = relocate_session(session, old_folder, new_folder, app_data)

    # Oturum yeniden konumlandı ve eski dosya silindi
    old_session_path = session_path(old_folder, app_data)
    new_session_path = session_path(new_folder, app_data)
    assert new_session_path != old_session_path
    assert not old_session_path.exists()
    assert new_session_path.exists()

    loaded = load_session(new_session_path)
    assert loaded is not None
    assert loaded.folder == str(new_folder)
    assert relocated.folder == str(new_folder)
    old_prefix = str(old_folder)
    new_prefix = str(new_folder)
    for cluster in loaded.clusters:
        for member in cluster:
            assert not Path(member).is_relative_to(old_folder)
            assert Path(member).is_relative_to(new_folder)
    for members in loaded.decisions.values():
        for group in members:
            for member in group:
                assert not Path(member).is_relative_to(old_folder)

    # Küme üyeleri yeni köke taşındı
    members = sorted(loaded.clusters[0])
    assert members == [str(new_folder / "sim1.jpg"), str(new_folder / "sim2.jpg")]

    # Günlük kayıtları yeni köke göre yeniden tabanlandı
    new_journal = json.loads(journal_path.read_text(encoding="utf-8"))
    assert len(new_journal["moves"]) == 1
    entry = new_journal["moves"][0]
    assert entry["src"] == old_src.replace(old_prefix, new_prefix, 1)
    assert entry["dst"] == old_dst.replace(old_prefix, new_prefix, 1)
    assert entry["dst"].startswith(str(new_folder))

    # Yeni kökte FullSession kur ve kümeyi onayla
    journal = MoveJournal.load(journal_path)
    full2 = FullSession(loaded, new_folder, journal, journal_path)
    cluster = [sorted(loaded.clusters[0])[0], sorted(loaded.clusters[0])[1]]
    approve_cluster(full2, 0, [[Path(p) for p in cluster]])

    # (i) Fazlalıklar photos_moved/fazlalıklar altına taşındı
    fazlaliklar = new_folder / "fazlalıklar"
    moved_files = sorted(str(p) for p in fazlaliklar.rglob("*") if p.is_file())
    assert any(p.startswith(str(fazlaliklar)) for p in moved_files)
    # birebir taşıma da korundu
    assert (fazlaliklar / "exact1" / "01_exact1.jpg").exists()
    # benzerlik fazlası taşındı
    assert any("sim" in p for p in moved_files)

    # (iii) Hem birebir hem benzerlik taşımaları sayılır
    summary = finish_full(full2)
    assert summary.moved == 2
