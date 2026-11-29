import os

import pytest

from app.discovery import IMAGE_EXTENSIONS, discover_images, is_likely_non_image

JPEG = b"\xff\xd8\xff\xe0"


def test_discover_finds_nested_images_and_sorts(tmp_path):
    (tmp_path / "b").mkdir()
    (tmp_path / "a.jpg").write_bytes(JPEG)
    (tmp_path / "b" / "c.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (tmp_path / "note.txt").write_text("x")
    assert discover_images(tmp_path) == [tmp_path / "a.jpg", tmp_path / "b" / "c.png"]


def test_magic_signature_excludes_non_image(tmp_path):
    p = tmp_path / "fake.jpg"
    p.write_bytes(b"%PDF-1.7 not an image")
    assert discover_images(tmp_path) == []


def test_unknown_signature_with_image_extension_is_kept(tmp_path):
    p = tmp_path / "camera.raw"
    p.write_bytes(b"unknown camera bytes\x00\x01")
    assert discover_images(tmp_path) == [p]


def test_image_extensions_cover_documented_formats():
    assert isinstance(IMAGE_EXTENSIONS, frozenset)
    assert {
        "jpg",
        "jpeg",
        "png",
        "gif",
        "webp",
        "bmp",
        "tiff",
        "tif",
        "heic",
        "heif",
        "avif",
        "raw",
        "cr2",
        "nef",
        "arw",
        "dng",
        "ico",
        "ppm",
        "pgm",
    } == IMAGE_EXTENSIONS


def test_extension_match_is_case_insensitive(tmp_path):
    p = tmp_path / "PHOTO.JPG"
    p.write_bytes(JPEG)
    assert discover_images(tmp_path) == [p]


def test_results_are_sorted_by_relative_posix_path(tmp_path):
    (tmp_path / "z").mkdir()
    (tmp_path / "a").mkdir()
    last = tmp_path / "z" / "b.jpg"
    first = tmp_path / "a" / "c.jpg"
    middle = tmp_path / "m.jpg"
    for path in (last, first, middle):
        path.write_bytes(JPEG)
    assert discover_images(tmp_path) == [first, middle, last]


def test_symlinks_are_not_followed(tmp_path):
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    real = real_dir / "photo.jpg"
    real.write_bytes(JPEG)
    try:
        (tmp_path / "linked_dir").symlink_to(real_dir, target_is_directory=True)
        (tmp_path / "linked_file.jpg").symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available on this platform")
    assert discover_images(tmp_path) == [real]


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions required")
def test_unreadable_directory_is_skipped(tmp_path):
    if os.geteuid() == 0:
        pytest.skip("root can read any directory")
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "hidden.jpg").write_bytes(JPEG)
    visible = tmp_path / "visible.jpg"
    visible.write_bytes(JPEG)
    locked.chmod(0)
    try:
        assert discover_images(tmp_path) == [visible]
    finally:
        locked.chmod(0o700)


@pytest.mark.parametrize(
    "header",
    [
        b"%PDF-1.7",
        b"PK\x03\x04rest",
        b"MZ\x90\x00",
        b"\x7fELF\x02\x01",
        b"ID3\x04\x00",
        b"fLaC\x00\x00",
        b"OggS\x00\x02",
        b"RIFF\x24\x00\x00\x00WAVEfmt ",
    ],
)
def test_non_image_signatures_are_detected(tmp_path, header):
    p = tmp_path / "file.jpg"
    p.write_bytes(header)
    assert is_likely_non_image(p) is True


def test_unknown_header_is_not_rejected(tmp_path):
    p = tmp_path / "file.jpg"
    p.write_bytes(JPEG)
    assert is_likely_non_image(p) is False


def test_unreadable_file_is_not_rejected(tmp_path):
    assert is_likely_non_image(tmp_path / "missing.jpg") is False
