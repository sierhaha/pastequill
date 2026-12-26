from __future__ import annotations

import pytest

from pastequill.store import ClipStore, parse_ts


def _add(store, content, seconds):
    return store.add(content, now=f"2026-01-01T00:00:{seconds:02d}.000Z")


def test_add_and_get(store):
    clip, created = _add(store, "hello world", 1)
    assert created is True
    assert clip.id == 1
    assert clip.content == "hello world"
    assert clip.copies == 1
    assert clip.pinned is False
    assert clip.chars == 11
    assert clip.created_at == "2026-01-01T00:00:01.000Z"
    assert store.get(clip.id) == clip
    assert store.get(999) is None


def test_dedupe_bumps_to_top_and_counts_copies(store):
    first, created = _add(store, "alpha", 1)
    _add(store, "beta", 2)
    again, created_again = store.add("alpha", now="2026-01-02T00:00:00.000Z")
    assert created is True and created_again is False
    assert again.id == first.id
    assert again.copies == 2
    assert again.created_at == "2026-01-02T00:00:00.000Z"
    assert [c.content for c in store.list()] == ["alpha", "beta"]
    assert store.count() == 2


def test_identical_content_is_stored_once_even_with_unicode(store):
    c1, created1 = store.add("你好 🌍\nsecond line")
    c2, created2 = store.add("你好 🌍\nsecond line")
    assert created1 is True and created2 is False
    assert c1.id == c2.id
    assert c2.copies == 2


def test_order_pinned_first_then_newest(store):
    alpha, _ = _add(store, "alpha", 1)
    _add(store, "beta", 2)
    _add(store, "gamma", 3)
    assert [c.content for c in store.list()] == ["gamma", "beta", "alpha"]
    assert store.pin(alpha.id) is True
    assert [c.content for c in store.list()] == ["alpha", "gamma", "beta"]
    assert store.pin(alpha.id, False) is True
    assert [c.content for c in store.list()] == ["gamma", "beta", "alpha"]


def test_pin_on_missing_clip_returns_false(store):
    assert store.pin(42) is False
    assert store.delete(42) is False


def test_search_case_insensitive_multi_token(store):
    _add(store, "Docker Compose 部署 笔记", 1)
    _add(store, "docker run --rm alpine", 2)
    _add(store, "unrelated text", 3)
    assert [c.id for c in store.search("docker")] == [2, 1]
    assert [c.id for c in store.search("DOCKER COMPOSE")] == [1]
    assert [c.id for c in store.search("部署 笔记")] == [1]
    assert [c.id for c in store.search("docker 部署")] == [1]
    assert store.search("docker 不存在的词") == []
    assert store.search("no-such-token") == []
    assert store.count("docker") == 2
    assert store.count("missing") == 0


def test_search_chinese_substring_without_word_boundaries(store):
    _add(store, "今天剪贴板历史记录很好用", 1)
    _add(store, "PasteQuill 本地剪贴板", 2)
    assert [c.id for c in store.search("剪贴板")] == [2, 1]
    assert [c.id for c in store.search("历史 好用")] == [1]


def test_search_empty_query_lists_everything(store):
    _add(store, "a", 1)
    _add(store, "b", 2)
    assert [c.content for c in store.search("")] == ["b", "a"]
    assert [c.content for c in store.search("   ")] == ["b", "a"]


def test_list_offset_limit_and_pinned_only(store):
    clips = [_add(store, f"clip-{i}", i)[0] for i in range(1, 6)]
    assert [c.content for c in store.list(limit=2)] == ["clip-5", "clip-4"]
    assert [c.content for c in store.list(limit=2, offset=2)] == ["clip-3", "clip-2"]
    store.pin(clips[0].id)
    assert [c.content for c in store.list(pinned_only=True)] == ["clip-1"]
    assert store.count(pinned_only=True) == 1
    assert [c.content for c in store.list(limit=1)] == ["clip-1"]  # pinned first
    # search honours pinned_only as well
    assert [c.content for c in store.search("clip", pinned_only=True)] == ["clip-1"]


def test_search_limit_is_clamped_but_offset_is_safe(store):
    _add(store, "only", 1)
    assert store.search("only", limit=0) == []
    assert store.search("only", limit=-5) == []
    assert store.list(limit=0) == []
    assert len(store.search("only", limit=5000)) == 1
    assert store.search("only", limit=10, offset=-5) == store.search("only", limit=10, offset=0)
    assert store.search("only", offset=10) == []


def test_max_items_prunes_oldest_unpinned_but_not_pinned(tmp_path):
    s = ClipStore(tmp_path / "db.sqlite", max_items=3, retention_days=0)
    try:
        a, _ = _add(s, "a", 1)
        s.pin(a.id)
        _add(s, "b", 2)
        _add(s, "c", 3)
        _add(s, "d", 4)  # unpinned b, c, d exist -> budget 2 -> b pruned
        assert [c.content for c in s.list()] == ["a", "d", "c"]
        _add(s, "e", 5)  # c pruned
        assert [c.content for c in s.list()] == ["a", "e", "d"]
        assert s.count() == 3
        assert s.get(a.id) is not None  # pinned never pruned
    finally:
        s.close()


def test_pinned_beyond_budget_still_survives(tmp_path):
    s = ClipStore(tmp_path / "db.sqlite", max_items=2, retention_days=0)
    try:
        a, _ = _add(s, "a", 1)
        b, _ = _add(s, "b", 2)
        s.pin(a.id)
        s.pin(b.id)
        s.max_items = 1  # e.g. the user lowered max_items in config
        c, _ = _add(s, "c", 3)  # no room for unpinned clips, but the newest one is kept
        assert s.get(a.id) is not None and s.get(b.id) is not None
        assert s.get(c.id) is not None
        assert [x.content for x in s.list()] == ["b", "a", "c"]
        d, _ = _add(s, "d", 4)  # the previous newest unpinned clip gives way
        assert s.get(c.id) is None and s.get(d.id) is not None
        assert [x.content for x in s.list()] == ["b", "a", "d"]
    finally:
        s.close()


def test_retention_prunes_old_unpinned_only(store):
    old_unpinned, _ = store.add("old plain", now="2026-01-01T00:00:00.000Z")
    old_pinned, _ = store.add("old pinned", now="2026-01-01T00:00:01.000Z")
    store.pin(old_pinned.id)
    new, _ = store.add("fresh", now="2026-06-01T00:00:00.000Z")
    assert store.get(old_unpinned.id) is None
    assert store.get(old_pinned.id) is not None
    assert store.get(new.id) is not None
    removed = store.prune(now="2026-12-31T00:00:00.000Z")
    assert new.id in removed
    assert [c.content for c in store.list()] == ["old pinned"]


def test_retention_zero_and_max_items_zero_disable_pruning(tmp_path):
    s = ClipStore(tmp_path / "db.sqlite", max_items=0, retention_days=0)
    try:
        for i in range(1, 8):
            s.add(f"x{i}", now=f"2020-01-0{i}T00:00:00.000Z")
        assert s.count() == 7
        assert s.prune(now="2030-01-01T00:00:00.000Z") == []
        assert s.count() == 7
    finally:
        s.close()


def test_pinned_clip_survives_prune_by_age(tmp_path):
    s = ClipStore(tmp_path / "db.sqlite", max_items=0, retention_days=30)
    try:
        a, _ = s.add("pinned old", now="2026-01-01T00:00:00.000Z")
        s.pin(a.id)
        s.add("unpinned old", now="2026-01-01T00:00:01.000Z")
        s.add("new", now="2026-03-01T00:00:00.000Z")
        assert [c.content for c in s.list()] == ["pinned old", "new"]
    finally:
        s.close()


def test_clear_keeps_pinned_by_default(store):
    a, _ = _add(store, "a", 1)
    b, _ = _add(store, "b", 2)
    _add(store, "c", 3)
    store.pin(b.id)
    assert store.clear() == 2
    assert [c.content for c in store.list()] == ["b"]
    assert store.clear() == 0
    assert store.clear(keep_pinned=False) == 1
    assert store.count() == 0


def test_add_rejects_empty_and_non_string(store):
    with pytest.raises(ValueError):
        store.add("")
    with pytest.raises(ValueError):
        store.add(None)  # type: ignore[arg-type]


def test_empty_store_stats(store):
    stats = store.stats()
    assert stats["total"] == 0 and stats["pinned"] == 0 and stats["chars"] == 0
    assert stats["oldest"] is None and stats["newest"] is None
    assert stats["db_bytes"] > 0


def test_stats_reflect_contents(store):
    a, _ = _add(store, "12345", 1)
    _add(store, "678", 2)
    store.pin(a.id)
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["pinned"] == 1
    assert stats["chars"] == 8
    assert stats["oldest"] == "2026-01-01T00:00:01.000Z"
    assert stats["newest"] == "2026-01-01T00:00:02.000Z"


def test_reopen_keeps_data_and_settings_survive_restart(tmp_path):
    path = tmp_path / "clips.db"
    s1 = ClipStore(path, max_items=10, retention_days=1)
    s1.add("persist me", now="2026-01-01T00:00:00.000Z")
    s1.close()
    s2 = ClipStore(path, max_items=10, retention_days=1)
    try:
        assert [c.content for c in s2.list()] == ["persist me"]
    finally:
        s2.close()


def test_context_manager_closes():
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as d:
        with ClipStore(Path(d) / "x.db") as s:
            s.add("inside")
        with pytest.raises(Exception):
            s.count()


def test_large_clip_roundtrip(store):
    text = ("长文本 line\n" * 5000)
    clip, created = store.add(text)
    assert created and clip.chars == len(text)
    assert store.get(clip.id).content == text
    assert store.search("长文本")[0].id == clip.id


def test_timestamps_are_sortable_utc_strings():
    moment = parse_ts("2026-01-01T00:00:01.000Z")
    assert moment.year == 2026 and moment.microsecond == 0
