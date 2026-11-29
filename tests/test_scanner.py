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
