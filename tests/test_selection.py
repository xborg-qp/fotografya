from pathlib import Path

from app.ui.selection import all_approved, normalize_selection


def test_normalize_selection_preserves_cluster_order():
    a, b, c = map(Path, ("a.jpg", "b.jpg", "c.jpg"))
    approved, remaining = normalize_selection([a, b, c], [c, a], [])
    assert approved == [[a, c]]
    assert remaining == [b]


def test_all_approved():
    a, b = map(Path, ("a.jpg", "b.jpg"))
    assert all_approved([a, b], [[b, a]])
    assert not all_approved([a, b], [[a]])


def test_normalize_selection_supports_multiple_subgroups_without_reapproving():
    a, b, c, d = map(Path, ("a.jpg", "b.jpg", "c.jpg", "d.jpg"))
    approved, remaining = normalize_selection([a, b, c, d], [b, a], [])
    assert approved == [[a, b]]
    assert remaining == [c, d]

    approved, remaining = normalize_selection([a, b, c, d], [d, b], approved)
    assert approved == [[a, b], [d]]
    assert remaining == [c]


def test_normalize_selection_drops_duplicates_and_paths_outside_cluster():
    a, b, c = map(Path, ("a.jpg", "b.jpg", "c.jpg"))
    outside = Path("outside.jpg")
    approved, remaining = normalize_selection([a, b, c], [c, c, outside, a], [])
    assert approved == [[a, c]]
    assert remaining == [b]


def test_normalize_selection_does_not_mutate_inputs():
    a, b = map(Path, ("a.jpg", "b.jpg"))
    cluster = [a, b]
    selected = [b]
    approved = [[a]]
    result, remaining = normalize_selection(cluster, selected, approved)
    assert result == [[a], [b]]
    assert remaining == []
    assert cluster == [a, b]
    assert selected == [b]
    assert approved == [[a]]
    assert result is not approved


def test_all_approved_requires_every_cluster_member_across_subgroups():
    a, b, c = map(Path, ("a.jpg", "b.jpg", "c.jpg"))
    assert all_approved([a, b, c], [[c, a], [b]])
    assert not all_approved([a, b, c], [[c, a]])
