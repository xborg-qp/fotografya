"""Görsel dosya keşfi."""

from pathlib import Path

IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {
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
    }
)

_HEADER_SIZE = 16
_NON_IMAGE_MAGIC = (
    b"%PDF",
    b"PK\x03\x04",
    b"MZ",
    b"\x7fELF",
    b"ID3",
    b"fLaC",
    b"OggS",
)


def is_likely_non_image(path: Path) -> bool:
    """İlk 16 bayt açıkça görsel olmayan bir imzayla eşleşiyorsa ``True`` döndürür."""
    try:
        with path.open("rb") as stream:
            header = stream.read(_HEADER_SIZE)
    except OSError:
        return False
    if any(magic in header for magic in _NON_IMAGE_MAGIC):
        return True
    return header[:4] == b"RIFF" and header[8:12] == b"WAVE"


def discover_images(root: Path) -> list[Path]:
    """Kök altındaki görselleri göreli POSIX yola göre sıralı listeler.

    Sembolik bağlantılar takip edilmez ve okunamayan dizinler atlanır.
    """
    root = Path(root)
    images = [
        path
        for path in root.rglob("*")
        if not path.is_symlink()
        and path.is_file()
        and path.suffix.lower().lstrip(".") in IMAGE_EXTENSIONS
        and not is_likely_non_image(path)
    ]
    images.sort(key=lambda path: path.relative_to(root).as_posix())
    return images
