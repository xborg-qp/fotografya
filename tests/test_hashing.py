import hashlib

from app.discovery import discover_images
from app.hashing import file_fingerprint, group_exact


def test_same_bytes_different_names_and_extensions_group_together(tmp_path):
    a = tmp_path / "a.jpg"; a.write_bytes(b"same bytes")
    b = tmp_path / "renamed.jpeg"; b.write_bytes(b"same bytes")
    c = tmp_path / "c.jpg"; c.write_bytes(b"other bytes")
    assert group_exact([a, b, c]) == [[a, b]]


def test_unreadable_file_is_skipped(tmp_path, monkeypatch):
    p = tmp_path / "gone.jpg"; p.write_bytes(b"x")
    p.unlink()
    assert file_fingerprint(p) is None
    assert group_exact([p]) == []


def test_file_fingerprint_is_size_and_sha256_hex(tmp_path):
    p = tmp_path / "photo.jpg"
    p.write_bytes(b"abc")
    assert file_fingerprint(p) == (3, hashlib.sha256(b"abc").hexdigest())


def test_different_sizes_are_not_grouped(tmp_path):
    short = tmp_path / "short.jpg"; short.write_bytes(b"x" * 16)
    long = tmp_path / "long.jpg"; long.write_bytes(b"x" * 17)
    assert group_exact([short, long]) == []


def test_groups_and_members_follow_input_order(tmp_path):
    z1 = tmp_path / "z1.jpg"; z1.write_bytes(b"z")
    a1 = tmp_path / "a1.jpg"; a1.write_bytes(b"a")
    z2 = tmp_path / "z2.jpg"; z2.write_bytes(b"z")
    a2 = tmp_path / "a2.jpg"; a2.write_bytes(b"a")
    assert group_exact([z1, a1, z2, a2]) == [[z1, z2], [a1, a2]]


def test_group_members_are_sorted_by_path_not_input_order(tmp_path):
    b = tmp_path / "b.jpg"; b.write_bytes(b"same bytes")
    a = tmp_path / "a.jpg"; a.write_bytes(b"same bytes")
    c = tmp_path / "c.jpg"; c.write_bytes(b"same bytes")
    assert group_exact([b, a, c]) == [[a, b, c]]


def test_multi_megabyte_files_are_hashed_in_chunks(tmp_path):
    payload = b"0123456789abcdef" * (128 * 1024 + 1)  # > 1 MiB
    a = tmp_path / "a.raw"; a.write_bytes(payload)
    b = tmp_path / "b.raw"; b.write_bytes(payload)
    c = tmp_path / "c.raw"; c.write_bytes(payload + b"!")
    assert file_fingerprint(a) == (len(payload), hashlib.sha256(payload).hexdigest())
    assert group_exact([a, b, c]) == [[a, b]]


def test_directory_path_is_unreadable(tmp_path):
    assert file_fingerprint(tmp_path) is None


def test_group_exact_consumes_discover_images_output(tmp_path):
    (tmp_path / "sub").mkdir()
    first = tmp_path / "sub" / "one.jpg"; first.write_bytes(b"identical")
    copy = tmp_path / "two.jpeg"; copy.write_bytes(b"identical")
    unique = tmp_path / "three.png"; unique.write_bytes(b"unique")
    assert group_exact(discover_images(tmp_path)) == [[first, copy]]
