"""Pure helpers behind the Canvas palette: search highlighting and fitting."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from pastequill.palette import (
    _age_label,
    _compile_query,
    _fit_spans,
    _preview_text,
    _split_highlights,
)


def test_compile_query_ignores_blank_and_duplicates():
    assert _compile_query("") is None
    assert _compile_query("   ") is None
    pattern = _compile_query("docker  DOCKER   up")
    assert pattern is not None
    assert pattern.search("Docker compose UP").group(0) == "Docker"
    assert [m.group(0).lower() for m in pattern.finditer("docker up docker")] == [
        "docker",
        "up",
        "docker",
    ]


def test_split_highlights_marks_each_occurrence():
    pattern = _compile_query("docker up")
    spans = _split_highlights("docker compose up -d", pattern)
    assert spans == [
        ("docker", True),
        (" compose ", False),
        ("up", True),
        (" -d", False),
    ]
    assert _split_highlights("nothing here", pattern) == [("nothing here", False)]
    assert _split_highlights("", pattern) == [("", False)]


def test_longer_token_wins_when_tokens_overlap():
    pattern = _compile_query("deploy de")
    spans = _split_highlights("deploy the app", pattern)
    assert spans[0] == ("deploy", True)
    assert spans[1] == (" the app", False)


def test_fit_spans_returns_original_when_it_fits():
    spans = [("docker ", False), ("compose", True)]
    assert _fit_spans(spans, 100, len) == [
        ("docker ", False),
        ("compose", True),
    ]


@pytest.mark.parametrize("width", [5, 8, 12, 20, 40])
def test_fit_spans_never_exceeds_width_and_ends_with_ellipsis(width):
    spans = _split_highlights("docker compose up -d --build the whole project", _compile_query("compose up"))
    fitted = _fit_spans(spans, width, len)
    text = "".join(piece for piece, _hit in fitted)
    assert len(text) <= width
    assert text.endswith("…")


def test_fit_spans_trims_whitespace_before_ellipsis():
    fitted = _fit_spans([("hello world again", False)], 8, len)
    assert fitted == [("hello w…", False)]
    assert "".join(piece for piece, _hit in fitted) == "hello w…"


def test_fit_spans_keeps_highlight_on_partial_match():
    fitted = _fit_spans([("prefix ", False), ("docker", True)], 10, len)
    text = "".join(piece for piece, _hit in fitted)
    assert len(text) <= 10
    assert text.endswith("…")
    assert any(piece and hit for piece, hit in fitted)


def test_fit_spans_handles_empty_and_zero_width():
    assert _fit_spans([], 20, len) == []
    assert _fit_spans([("anything", False)], 0, len) == [("…", False)]


def test_preview_text_collapses_whitespace_and_limits():
    assert _preview_text("  hello\n\nworld\t!  ") == "hello world !"
    assert _preview_text("a" * 300, limit=260) == "a" * 260
    assert _preview_text("   ") == "（空白内容）"


def test_age_label_in_chinese():
    now = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)

    def stamp(delta: timedelta) -> str:
        return (now - delta).isoformat()

    assert _age_label(stamp(timedelta(seconds=30)), now) == "刚刚"
    assert _age_label(stamp(timedelta(minutes=5)), now) == "5 分钟前"
    assert _age_label(stamp(timedelta(hours=2)), now) == "2 小时前"
    assert _age_label(stamp(timedelta(days=3)), now) == "3 天前"
    # Older than a week falls back to a compact date in local time.
    old = now - timedelta(days=30)
    assert _age_label(old.isoformat(), now) == old.astimezone().strftime("%m-%d")
    older = now - timedelta(days=400)
    assert _age_label(older.isoformat(), now) == older.astimezone().strftime("%Y-%m-%d")
    assert _age_label("not-a-timestamp", now) == "not-a-timestamp"
