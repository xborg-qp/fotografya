import hashlib
import json

from app.session import (
    SCHEMA_VERSION,
    Session,
    delete_session,
    list_sessions,
    load_session,
    save_session,
    session_path,
    session_status,
)


def test_roundtrip_preserves_clusters_and_decisions(tmp_path):
    s = Session(folder=str(tmp_path), mode="full", phase="review",
                clusters=[["a.jpg", "b.jpg"]], decisions={"0": [["a.jpg"]]})
    p = session_path(tmp_path, tmp_path / "app_data")
    save_session(s, p)
    assert load_session(p) == s

def test_missing_folder_status(tmp_path):
    s = Session(folder=str(tmp_path / "gone"), mode="full", phase="review", clusters=[], decisions={})
    assert session_status(s) == "folder_missing"


def test_scan_count_fields_roundtrip_defaults_and_validation(tmp_path):
    p = session_path(tmp_path, tmp_path / "app_data")
    s = Session(folder=str(tmp_path), mode="full", phase="review",
                clusters=[], decisions={}, files_scanned=3, groups=1)
    save_session(s, p)
    payload = json.loads(p.read_text(encoding="utf-8"))
    assert payload["files_scanned"] == 3 and payload["groups"] == 1
    assert load_session(p) == s

    del payload["files_scanned"]
    del payload["groups"]
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    older = load_session(p)
    assert older is not None and older.files_scanned == 0 and older.groups == 0

    for key, invalid in (
        ("files_scanned", -1), ("files_scanned", True), ("files_scanned", "3"),
        ("groups", -2), ("groups", False), ("groups", "1"),
    ):
        candidate = dict(payload, files_scanned=3, groups=1)
        candidate[key] = invalid
        p.write_text(json.dumps(candidate, ensure_ascii=False), encoding="utf-8")
        assert load_session(p) is None


def test_session_path_uses_hashed_folder_summary(tmp_path):
    folder = tmp_path / "kaynak"
    app_data = tmp_path / "app_data"
    expected = hashlib.sha256(str(folder.resolve()).encode("utf-8")).hexdigest()[:12]
    assert session_path(folder, app_data) == app_data / "oturumlar" / f"{expected}.json"


def test_save_writes_all_fields_atomically_and_status_is_ready(tmp_path):
    folder = tmp_path / "kaynak"; folder.mkdir()
    s = Session(folder=str(folder), mode="full", phase="clustering",
                clusters=[["a.jpg", "b.jpg"]], decisions={"0": [["a.jpg"]]},
                undecodable=["bad.heic"], updated_at="2026-11-30T10:00:00")
    p = session_path(folder, tmp_path / "app_data")
    save_session(s, p)
    assert not p.with_name(p.name + ".tmp").exists()
    assert json.loads(p.read_text(encoding="utf-8")) == {
        "folder": str(folder), "mode": "full", "phase": "clustering",
        "clusters": [["a.jpg", "b.jpg"]], "decisions": {"0": [["a.jpg"]]},
        "undecodable": ["bad.heic"], "schema": SCHEMA_VERSION,
        "updated_at": "2026-11-30T10:00:00", "files_scanned": 0, "groups": 0,
    }
    assert session_status(s) == "ready"


def test_schema_default_is_one_and_optional_fields_roundtrip(tmp_path):
    s = Session(folder=str(tmp_path), mode="fast", phase="moves", clusters=[], decisions={})
    assert SCHEMA_VERSION == 1
    assert s.schema == 1 and s.undecodable == [] and s.updated_at == ""
    p = tmp_path / "app_data" / "oturumlar" / "s.json"
    save_session(s, p)
    assert load_session(p) == s


def test_load_session_returns_none_for_missing_corrupt_or_incomplete(tmp_path):
    assert load_session(tmp_path / "yok.json") is None
    for index, content in enumerate(["{bozuk", "[]", '{"folder": "kaynak"}']):
        p = tmp_path / f"bozuk-{index}.json"
        p.write_text(content, encoding="utf-8")
        assert load_session(p) is None


def test_list_sessions_skips_corrupt_files_and_orders_by_recency(tmp_path):
    app_data = tmp_path / "app_data"
    old = Session(folder=str(tmp_path / "eski"), mode="full", phase="review",
                  clusters=[], decisions={}, updated_at="2026-01-01T00:00:00")
    new = Session(folder=str(tmp_path / "yeni"), mode="full", phase="review",
                  clusters=[], decisions={}, updated_at="2026-11-30T00:00:00")
    save_session(old, session_path(tmp_path / "eski", app_data))
    save_session(new, session_path(tmp_path / "yeni", app_data))
    directory = app_data / "oturumlar"
    (directory / "bozuk.json").write_text("{bozuk", encoding="utf-8")
    (directory / "not-json.txt").write_text("okunamaz", encoding="utf-8")
    assert list_sessions(app_data) == [new, old]
    assert list_sessions(tmp_path / "bos-app-data") == []


def test_delete_session_removes_file_and_tolerates_missing(tmp_path):
    p = tmp_path / "app_data" / "oturumlar" / "s.json"
    save_session(Session(folder=str(tmp_path), mode="full", phase="review",
                         clusters=[], decisions={}), p)
    assert p.exists()
    delete_session(p)
    assert not p.exists()
    delete_session(p)
