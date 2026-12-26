"""Live checks against the real Windows clipboard and a real daemon.

These are skipped unless ``PASTEQUILL_LIVE=1`` because they overwrite the
current clipboard (the original text is restored afterwards) and briefly
register the global hotkey. Run with:

    PASTEQUILL_LIVE=1 python -m pytest tests/test_live_windows.py
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import time

import pytest

from pastequill import winclip

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        sys.platform != "win32" or os.environ.get("PASTEQUILL_LIVE") != "1",
        reason="live Windows test: set PASTEQUILL_LIVE=1 to run",
    ),
]


def wait_until(predicate, timeout=10.0, interval=0.05):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return bool(predicate())


def read_rows(db_path):
    if not db_path.exists():
        return []
    try:
        conn = sqlite3.connect(str(db_path), timeout=1)
        try:
            return conn.execute(
                "SELECT content, copies, pinned FROM clips ORDER BY pinned DESC, created_at DESC, id DESC"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.OperationalError:
        return []


def test_winclip_roundtrip_and_sequence_number():
    original = winclip.get_text()
    first = "PasteQuill 剪贴板测试 ✅\n第二行\tTAB"
    second = "second payload"
    try:
        seq0 = winclip.sequence_number()
        winclip.set_text(first)
        assert winclip.get_text() == first
        seq1 = winclip.sequence_number()
        assert seq1 != seq0
        winclip.set_text(second)
        assert winclip.get_text() == second
        assert winclip.sequence_number() != seq1
        winclip.set_text(second)
        assert winclip.get_text() == second
    finally:
        if original is not None:
            winclip.set_text(original)


def test_real_daemon_records_clipboard_and_stops_cleanly(tmp_path):
    original = winclip.get_text()
    home = tmp_path / "live-home"
    env = os.environ.copy()
    env["PASTEQUILL_HOME"] = str(home)
    env["PYTHONUTF8"] = "1"
    env.pop("PASTEQUILL_LIVE", None)
    db = home / "clips.db"
    s1 = "PasteQuill live daemon 测试 one"
    s2 = "PasteQuill live daemon 测试 two"
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.Popen(
        [sys.executable, "-m", "pastequill", "run"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        creationflags=creationflags,
    )
    out, err = "", ""
    stop_result = None
    try:
        assert wait_until(lambda: (home / "daemon.pid").exists(), timeout=10), "daemon.pid never appeared"
        assert wait_until(lambda: db.exists() and read_rows(db) == [], timeout=10), "database never initialised"

        winclip.set_text(s1)
        assert wait_until(lambda: any(row[0] == s1 for row in read_rows(db)), timeout=10), (
            f"first clip was not captured; poll={proc.poll()} rows={read_rows(db)}"
        )

        winclip.set_text(s2)
        assert wait_until(
            lambda: [row[0] for row in read_rows(db)] == [s2, s1],
            timeout=10,
        ), f"second clip was not ordered first; rows={read_rows(db)}"

        # Copying identical text again must bump the existing clip (copies 2),
        # and the daemon's own sequence-number observation must not loop.
        winclip.set_text(s2)
        assert wait_until(
            lambda: any(row[0] == s2 and row[1] == 2 for row in read_rows(db)),
            timeout=10,
        ), f"duplicate copy did not increment copies; rows={read_rows(db)}"
        time.sleep(0.8)
        rows = read_rows(db)
        assert [row[0] for row in rows] == [s2, s1]
        assert [row[1] for row in rows] == [2, 1]

        stop_result = subprocess.run(
            [sys.executable, "-m", "pastequill", "stop"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=20,
            creationflags=creationflags,
        )
        out, err = proc.communicate(timeout=10)
        assert stop_result.returncode == 0, stop_result.stdout + stop_result.stderr
        assert proc.returncode == 0, f"daemon exit code {proc.returncode}; out={out!r} err={err!r}"
        assert "PasteQuill is watching the clipboard" in err, f"daemon never announced startup: {err!r}"
        assert "unavailable" not in err and "failed" not in err and "could not" not in err, (
            f"daemon reported problems: {err!r}"
        )
        status = subprocess.run(
            [sys.executable, "-m", "pastequill", "status"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=20,
            creationflags=creationflags,
        )
        assert status.returncode == 1 and "not running" in status.stdout
        assert not (home / "daemon.pid").exists()
    finally:
        if proc.poll() is None:
            stop_result = subprocess.run(
                [sys.executable, "-m", "pastequill", "stop"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                timeout=20,
                creationflags=creationflags,
            )
            try:
                proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
        if original is not None:
            winclip.set_text(original)


def test_daemon_reports_broken_database_and_exits_nonzero(tmp_path):
    """A daemon that cannot open its history must fail loudly instead of idling."""
    home = tmp_path / "broken-home"
    home.mkdir()
    (home / "clips.db").write_bytes(b"this is not a sqlite database " * 200)
    env = os.environ.copy()
    env["PASTEQUILL_HOME"] = str(home)
    env["PYTHONUTF8"] = "1"
    env.pop("PASTEQUILL_LIVE", None)
    proc = subprocess.run(
        [sys.executable, "-m", "pastequill", "run"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=20,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    assert proc.returncode == 1, (proc.returncode, proc.stdout, proc.stderr)
    assert "could not open the clipboard history" in proc.stderr, proc.stderr
    assert not (home / "daemon.pid").exists()
    assert not list(home.glob("stop-*.request"))
