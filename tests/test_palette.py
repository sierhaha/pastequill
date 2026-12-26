"""Live checks for the Tk search palette (needs a Windows desktop session).

Skipped unless ``PASTEQUILL_LIVE=1``. The test briefly shows a real window,
writes one clip back to the clipboard and restores the previous clipboard text.
"""

from __future__ import annotations

import os
import sys
import time

import pytest

from pastequill import winclip
from pastequill.config import Config
from pastequill.palette import Palette
from pastequill.store import ClipStore

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        sys.platform != "win32" or os.environ.get("PASTEQUILL_LIVE") != "1",
        reason="live Windows GUI test: set PASTEQUILL_LIVE=1 to run",
    ),
]


def pump(root, seconds: float = 0.15) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        root.update()
        time.sleep(0.01)


def seed(db_path):
    with ClipStore(db_path) as store:
        first, _ = store.add("docker compose up -d")
        second, _ = store.add("部署清单：先备份数据库，再执行迁移")
        third, _ = store.add("hello world")
        assert store.pin(second.id, True)
    return first, second, third


def test_palette_search_navigation_and_copy(tmp_path):
    import tkinter as tk

    winclip.enable_dpi_awareness()
    original = winclip.get_text()
    db = tmp_path / "clips.db"
    first, second, third = seed(db)
    root = tk.Tk()
    root.withdraw()
    palette = None
    try:
        palette = Palette(root, db, Config(auto_paste=False, palette_limit=50))
        pump(root, 0.25)

        # Pinned first, then newest first; pinned rows carry a star.
        assert palette.win.winfo_exists()
        assert palette.width >= 780 and palette.height >= 500
        assert [c.id for c in palette._items] == [second.id, third.id, first.id]
        assert palette.listbox.size() == 3
        assert palette.listbox.get(0).startswith("★ ")
        assert not palette.listbox.get(1).startswith("★ ")
        assert palette.listbox.curselection() == (0,)

        palette.var.set("docker")
        pump(root, 0.25)
        assert [c.id for c in palette._items] == [first.id]
        assert "docker compose up -d" in palette.listbox.get(0)

        palette.var.set("不存在的关键词xyz")
        pump(root, 0.25)
        assert palette._items == []
        assert palette._empty
        assert "没有匹配" in palette.listbox.get(0)
        # Enter on an empty result must not close the palette or touch the clipboard.
        assert palette._on_return() == "break"
        assert palette.win.winfo_exists()

        palette.var.set("")
        pump(root, 0.25)
        assert len(palette._items) == 3
        palette._select_index(0)
        palette._move(-1)
        assert palette.listbox.curselection() == (2,)
        palette._move(1)
        assert palette.listbox.curselection() == (0,)
        palette._on_end()
        assert palette.listbox.curselection() == (2,)
        palette._on_home()
        assert palette.listbox.curselection() == (0,)

        # Choosing the pinned top entry writes its full text to the clipboard and closes.
        assert palette._on_return() == "break"
        pump(root, 0.2)
        assert winclip.get_text() == second.content
        assert not palette.win.winfo_exists()
    finally:
        if palette is not None and not palette._closing:
            palette.close()
        try:
            root.destroy()
        except Exception:
            pass
        if original is not None:
            winclip.set_text(original)


def test_daemon_palette_reopens_after_close(tmp_path):
    """The hotkey path opens a palette, reuses it while open, and can reopen it."""
    import tkinter as tk

    from pastequill.watcher import ClipboardDaemon

    winclip.enable_dpi_awareness()
    home = tmp_path / "daemon-home"
    home.mkdir()
    seed(home / "clips.db")
    root = tk.Tk()
    root.withdraw()
    daemon = ClipboardDaemon(home=home, config=Config(hotkey="", auto_paste=False, palette_limit=50))
    daemon._root = root
    try:
        daemon._open_palette()
        pump(root, 0.3)
        first = daemon._palette
        assert first is not None and first.win.winfo_exists()
        assert first._items[0].content.startswith("部署清单")

        # A second hotkey press while the palette is open only refocuses it.
        daemon._open_palette()
        pump(root, 0.1)
        assert daemon._palette is first

        first._on_escape()
        pump(root, 0.2)
        assert daemon._palette is None

        # Closing must release the reference so the next hotkey press opens a fresh window.
        daemon._open_palette()
        pump(root, 0.3)
        second = daemon._palette
        assert second is not None and second is not first and second.win.winfo_exists()
        second.close()
        pump(root, 0.15)
        assert daemon._palette is None
    finally:
        if daemon._palette is not None:
            daemon._palette.close()
        try:
            root.destroy()
        except Exception:
            pass
