"""Algısal hash (dHash) ve geçişli benzerlik kümeleri."""

from pathlib import Path

from PIL import Image

DEFAULT_THRESHOLD: int = 10

_HASH_WIDTH = 9
_HASH_HEIGHT = 8


def perceptual_hash(path: Path) -> int | None:
    """64-bit dHash döndürür; görsel açılamazsa ``None`` döndürür."""
    try:
        with Image.open(path) as image:
            gray = image.convert("L").resize((_HASH_WIDTH, _HASH_HEIGHT))
            pixels = gray.load()
            value = 0
            for y in range(_HASH_HEIGHT):
                for x in range(_HASH_WIDTH - 1):
                    value = (value << 1) | (pixels[x, y] > pixels[x + 1, y])
            return value
    except Exception:
        return None


def cluster_similar(
    items: list[tuple[Path, int | None]],
    threshold: int = DEFAULT_THRESHOLD,
) -> list[list[Path]]:
    """Hash farkı eşiğin altında kalan görselleri geçişli kümelerde toplar.

    ``None`` hash'li öğeler atlanır; yalnızca en az iki üyeli kümeler
    döndürülür. Üyeler yol sırasına, kümeler ilk üyeye göre sıralıdır.
    """
    valid = [(path, hash_value) for path, hash_value in items if hash_value is not None]

    parent = list(range(len(valid)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for i in range(len(valid)):
        for j in range(i + 1, len(valid)):
            if (valid[i][1] ^ valid[j][1]).bit_count() <= threshold:
                root_i, root_j = find(i), find(j)
                if root_i != root_j:
                    parent[root_j] = root_i

    clusters: dict[int, list[Path]] = {}
    for index, (path, _) in enumerate(valid):
        clusters.setdefault(find(index), []).append(path)

    ordered = [
        sorted(group, key=lambda path: Path(path).as_posix())
        for group in clusters.values()
        if len(group) >= 2
    ]
    ordered.sort(key=lambda group: Path(group[0]).as_posix())
    return ordered
