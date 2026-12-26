from __future__ import annotations

from datetime import datetime, timedelta, timezone

from pastequill import __version__
from pastequill.util import local_time, parse_ts, preview, relative_time


def test_version_is_string():
    assert isinstance(__version__, str) and __version__.count(".") == 2


def test_preview_collapses_whitespace():
    assert preview("  hello\n\tworld  again ") == "hello world again"


def test_preview_empty_and_whitespace_only():
    assert preview("") == "(whitespace)"
    assert preview(" \n\t ") == "(whitespace)"


def test_preview_truncates_with_ellipsis():
    text = "a" * 50
    out = preview(text, 20)
    assert len(out) == 20
    assert out.endswith("\u2026")
    assert out[:-1] == "a" * 19
    assert preview(text, 50) == text
    assert preview(text, 1) == "\u2026"
    assert all(len(preview(text, n)) <= n for n in range(1, 40))


def test_preview_handles_cjk_without_splitting_weirdly():
    assert preview("剪贴板历史", 4) == "剪贴板\u2026"


def test_parse_ts_roundtrip():
    moment = parse_ts("2026-01-02T03:04:05.678Z")
    assert moment == datetime(2026, 1, 2, 3, 4, 5, 678000, tzinfo=timezone.utc)


def test_local_time_falls_back_to_input_for_bad_timestamp():
    assert local_time("not-a-timestamp") == "not-a-timestamp"


def test_relative_time_buckets():
    now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)

    def iso(delta):
        return (now - delta).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    assert relative_time(iso(timedelta(seconds=5)), now=now) == "just now"
    assert relative_time(iso(timedelta(minutes=7)), now=now) == "7m"
    assert relative_time(iso(timedelta(hours=3)), now=now) == "3h"
    assert relative_time(iso(timedelta(days=2)), now=now) == "2d"
    old = relative_time(iso(timedelta(days=30)), now=now)
    assert len(old) == 5 and old[2] == "-"  # local "MM-DD"


def test_relative_time_bad_timestamp():
    assert relative_time("nope") == "nope"
