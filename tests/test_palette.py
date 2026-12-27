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


@pytest.fixture(scope="module")
def tk_root():
    """One Tk root for the whole live module, matching one GUI process per session."""
    import tkinter as tk

    winclip.enable_dpi_awareness()
    root = tk.Tk()
    root.withdraw()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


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


def test_palette_search_navigation_and_copy(tmp_path, tk_root):
    from types import SimpleNamespace

    winclip.enable_dpi_awareness()
    original = winclip.get_text()
    db = tmp_path / "clips.db"
    first, second, third = seed(db)
    root = tk_root
    palette = None
    try:
        palette = Palette(root, db, Config(auto_paste=False, palette_limit=50))
        pump(root, 0.25)

        # Pinned first, then newest first; pinned rows carry a star.
        assert palette.win.winfo_exists()
        assert palette.width >= 780 and palette.height >= 500
        assert [c.id for c in palette._items] == [second.id, third.id, first.id]
        assert palette._row_previews == [
            second.content,
            third.content,
            first.content,
        ]
        assert palette._selected == 0
        # The pinned row is the only one carrying a star; the other two are TXT badges.
        assert len(palette.canvas.find_withtag("pinned-star")) == 1
        assert len(palette.canvas.find_withtag("text-badge")) == 2
        assert "row-selected" in palette.canvas.gettags(palette.canvas.find_withtag("row-selected")[0])

        palette.var.set("docker")
        pump(root, 0.25)
        assert [c.id for c in palette._items] == [first.id]
        assert "docker compose up -d" in palette._row_previews[0]
        matched = "".join(
            palette.canvas.itemcget(item, "text")
            for item in palette.canvas.find_withtag("match-text")
        )
        assert "docker" in matched.lower()

        palette.var.set("不存在的关键词xyz")
        pump(root, 0.25)
        assert palette._items == []
        assert palette._empty
        assert palette._selected == -1
        titles = "".join(
            palette.canvas.itemcget(item, "text")
            for item in palette.canvas.find_withtag("empty-title")
        )
        assert "没有匹配" in titles
        # Enter on an empty result must not close the palette or touch the clipboard.
        assert palette._on_return() == "break"
        assert palette.win.winfo_exists()

        palette.var.set("")
        pump(root, 0.25)
        assert len(palette._items) == 3
        palette._select_index(0)
        palette._move(-1)
        assert palette._selected == 2
        palette._move(1)
        assert palette._selected == 0
        palette._on_end()
        assert palette._selected == 2
        palette._on_home()
        assert palette._selected == 0

        # Mouse: click the second row, wheel down, wheel back up, then Home.
        scale = palette._scale
        second_row_center = int((120 + 54 + 24) * scale)
        palette._on_click(SimpleNamespace(x=int(300 * scale), y=second_row_center))
        assert palette._selected == 1
        palette._on_mousewheel(SimpleNamespace(delta=-120))
        assert palette._selected == 2
        palette._on_mousewheel(SimpleNamespace(delta=120))
        assert palette._selected == 1
        palette._on_home()
        assert palette._selected == 0

        # The × inside the search box clears the query and restores every row.
        palette.var.set("docker")
        pump(root, 0.25)
        assert palette._clear_bounds is not None
        cx1, cy1, cx2, cy2 = palette._clear_bounds
        palette._on_click(
            SimpleNamespace(x=int((cx1 + cx2) / 2 * scale), y=int((cy1 + cy2) / 2 * scale))
        )
        pump(root, 0.25)
        assert palette.var.get() == ""
        assert len(palette._items) == 3
        assert len(palette.canvas.find_withtag("empty-title")) == 0
        palette._select_index(0)

        # Choosing the pinned top entry writes its full text to the clipboard and closes.
        assert palette._on_return() == "break"
        pump(root, 0.2)
        assert winclip.get_text() == second.content
        assert not palette.win.winfo_exists()
    finally:
        if palette is not None and not palette._closing:
            palette.close()
        if original is not None:
            winclip.set_text(original)


def test_daemon_palette_reopens_after_close(tmp_path, tk_root):
    """The hotkey path opens a palette, reuses it while open, and can reopen it."""
    from pastequill.watcher import ClipboardDaemon

    winclip.enable_dpi_awareness()
    home = tmp_path / "daemon-home"
    home.mkdir()
    seed(home / "clips.db")
    root = tk_root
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


def test_palette_keeps_selection_visible_when_scrolling(tmp_path, tk_root):
    """More rows than fit: wrap-around scrolls the seven-row viewport with the selection."""
    db = tmp_path / "many.db"
    with ClipStore(db) as store:
        for index in range(12):
            store.add(f"clip number {index:02d}")
    palette = Palette(tk_root, db, Config(auto_paste=False, palette_limit=50))
    try:
        pump(tk_root, 0.25)
        assert len(palette._items) == 12
        assert palette._visible_rows == 7
        assert palette._offset == 0
        assert palette._selected == 0
        assert len(palette.canvas.find_withtag("scroll-thumb")) == 1

        palette._move(-1)  # wraps to the last clip
        assert palette._selected == 11
        assert palette._offset == 5
        # Exactly seven rows are drawn, all inside the viewport.
        assert len(palette.canvas.find_withtag("row-meta")) == 7
        assert len(palette.canvas.find_withtag("row-selected")) == 1

        palette._on_home()
        assert palette._selected == 0
        assert palette._offset == 0
        palette.entry.focus_force()
        pump(tk_root, 0.05)
        palette.entry.event_generate("<Next>")
        pump(tk_root, 0.12)
        assert (palette._selected, palette._offset) == (5, 0)
        palette.entry.event_generate("<Next>")
        pump(tk_root, 0.12)
        assert (palette._selected, palette._offset) == (10, 4)
        palette.entry.event_generate("<Prior>")
        pump(tk_root, 0.12)
        assert palette._selected == 5
        palette._on_home()
        for _ in range(7):
            palette._move(1)
        assert palette._selected == 7
        assert palette._offset == 1

        palette._on_end()
        assert palette._selected == 11
        assert palette._offset == 5
    finally:
        palette.close()
