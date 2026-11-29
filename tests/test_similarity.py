from app.similarity import cluster_similar, perceptual_hash


def _pattern(tmp_path, name, mode, quality=95):
    from PIL import Image
    img = Image.new("L", (32, 32))
    for x in range(32):
        for y in range(32):
            axis = x if mode == "v" else y
            img.putpixel((x, y), 255 if axis % 8 < 4 else 0)
    p = tmp_path / name
    img.save(p, quality=quality)
    return p


def test_near_identical_images_cluster(tmp_path):
    a = _pattern(tmp_path, "a.jpg", "v", 95)
    b = _pattern(tmp_path, "b.jpg", "v", 70)
    ha, hb = perceptual_hash(a), perceptual_hash(b)
    assert ha is not None and hb is not None
    assert cluster_similar([(a, ha), (b, hb)]) == [[a, b]]


def test_different_images_separate(tmp_path):
    a = _pattern(tmp_path, "a.jpg", "v")
    b = _pattern(tmp_path, "b.jpg", "h")
    assert cluster_similar([(a, perceptual_hash(a)), (b, perceptual_hash(b))]) == []


def test_transitive_cluster(tmp_path):
    a = _pattern(tmp_path, "a.jpg", "v", 95)
    b = _pattern(tmp_path, "b.jpg", "v", 80)
    c = _pattern(tmp_path, "c.jpg", "v", 60)
    items = [(p, perceptual_hash(p)) for p in (a, b, c)]
    assert cluster_similar(items) == [[a, b, c]]


def test_undecodable_file_returns_none(tmp_path):
    p = tmp_path / "broken.jpg"; p.write_bytes(b"not an image")
    assert perceptual_hash(p) is None
    assert cluster_similar([(p, None)]) == []


def test_clusters_and_members_are_sorted_by_path(tmp_path):
    a = _pattern(tmp_path, "a.jpg", "v", 95)
    b = _pattern(tmp_path, "b.jpg", "v", 70)
    c = _pattern(tmp_path, "c.jpg", "h", 95)
    d = _pattern(tmp_path, "d.jpg", "h", 70)
    shuffled = [d, b, c, a]
    items = [(p, perceptual_hash(p)) for p in shuffled]
    assert cluster_similar(items) == [[a, b], [c, d]]
