from __future__ import annotations

from pastequill.config import Config
from pastequill.watcher import ConsiderResult, WatcherCore


def test_normal_text_is_saved(store):
    core = WatcherCore(store, Config())
    result = core.consider("hello clipboard")
    assert isinstance(result, ConsiderResult)
    assert result.reason == "saved" and result.created is True
    assert result.clip is not None and result.clip.content == "hello clipboard"
    assert store.count() == 1
    assert core.skipped == {"none": 0, "empty": 0, "too_long": 0, "ignored": 0}


def test_duplicate_is_bumped_not_duplicated(store):
    core = WatcherCore(store, Config())
    first = core.consider("same text")
    second = core.consider("same text")
    assert first.created is True and second.created is False
    assert second.reason == "saved"
    assert second.clip.id == first.clip.id
    assert second.clip.copies == 2
    assert store.count() == 1


def test_none_is_skipped(store):
    core = WatcherCore(store, Config())
    result = core.consider(None)
    assert result.clip is None and result.reason == "none"
    assert core.skipped["none"] == 1
    assert store.count() == 0


def test_blank_text_is_skipped(store):
    core = WatcherCore(store, Config())
    for text in ("", "   ", "\n\t  \r\n"):
        result = core.consider(text)
        assert result.reason == "empty" and result.clip is None
    assert core.skipped["empty"] == 3
    assert store.count() == 0


def test_too_long_text_is_skipped(store):
    core = WatcherCore(store, Config(max_chars=10))
    assert core.consider("x" * 10).reason == "saved"
    result = core.consider("y" * 11)
    assert result.reason == "too_long" and result.clip is None
    assert core.skipped["too_long"] == 1
    assert store.count() == 1


def test_ignore_patterns_skip_matching_only(store):
    cfg = Config(ignore_patterns=[r"sk-[A-Za-z0-9]{8,}", r"(?i)password\s*[:=]"])
    core = WatcherCore(store, cfg)
    assert core.consider("sk-abcdefgh1234").reason == "ignored"
    assert core.consider("Password: hunter2").reason == "ignored"
    assert core.consider("normal note about passwords").reason == "saved"
    assert core.skipped["ignored"] == 2
    # patterns are searched anywhere in the clip, not only at the start
    assert core.consider("prefix sk-abcdefgh1234 suffix").reason == "ignored"
    assert store.count() == 1


def test_whitespace_only_is_not_checked_against_patterns(store):
    core = WatcherCore(store, Config(ignore_patterns=[r".*"]))
    assert core.consider("   ").reason == "empty"
    assert core.skipped["ignored"] == 0
    assert core.consider("anything").reason == "ignored"
