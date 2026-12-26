"""A borderless Tk search palette for clipboard history.

Pure standard library (tkinter). Designed for Windows, but the code guards the
Win32-only clipboard helpers so it can be imported on other platforms.
"""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from typing import Callable

from .config import Config
from .store import Clip, ClipStore
from .util import preview, relative_time

WIDTH = 780
HEIGHT = 500

BG = "#14161c"
PANEL = "#1c1f28"
FG = "#e8eaf0"
MUTED = "#8b93a7"
ACCENT = "#6ea8fe"
SEL_BG = "#2a3a5c"
BORDER = "#3a4150"

HINT = "↑↓ 选择 · Enter 复制 · Esc 关闭 · 输入关键词筛选"
UI_FONTS = ("Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", "PingFang SC", "Noto Sans CJK SC", "DejaVu Sans")


def _pick_family(master: tk.Misc) -> str:
    try:
        available = set(tkfont.families(master))
    except tk.TclError:
        return "TkDefaultFont"
    for name in UI_FONTS:
        if name in available:
            return name
    return "TkDefaultFont"


def _dpi_scale(master: tk.Misc) -> float:
    try:
        return min(3.0, max(1.0, float(master.winfo_fpixels("1i")) / 96.0))
    except (tk.TclError, AttributeError, ValueError):
        return 1.0


class Palette:
    """A single modal-ish search window. Recreate it after ``close()``."""

    def __init__(
        self,
        master: tk.Misc,
        db_file: str | Path,
        config: Config,
        on_close: Callable[[], None] | None = None,
    ):
        self.master = master
        self.config = config
        self.on_close = on_close
        self.store = ClipStore(db_file, max_items=config.max_items, retention_days=config.retention_days)
        self._items: list[Clip] = []
        self._empty = True
        self._closing = False
        self._after_id: str | None = None
        self._status_after_id: str | None = None
        self._prev_hwnd = 0
        self._hint_text = tk.StringVar(value=HINT)

        self.family = _pick_family(master)
        # Point-sized fonts scale by themselves once the process is DPI aware;
        # pixel-based paddings and the window size need scaling here.
        self._scale = _dpi_scale(master)
        self.width = max(1, round(WIDTH * self._scale))
        self.height = max(1, round(HEIGHT * self._scale))

        self.win = tk.Toplevel(master)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.configure(bg=BORDER)
        try:
            self.win.attributes("-topmost", True)
        except tk.TclError:
            pass
        self._build_ui()
        self._bind_events()
        self._show()

    # -- construction ------------------------------------------------------

    def _build_ui(self) -> None:
        def px(value: int) -> int:
            return max(1, round(value * self._scale))

        outer = tk.Frame(self.win, bg=PANEL)
        outer.pack(fill="both", expand=True, padx=1, pady=1)

        header = tk.Frame(outer, bg=PANEL)
        header.pack(fill="x", padx=px(18), pady=(px(12), 0))
        tk.Label(header, text="PasteQuill", bg=PANEL, fg=ACCENT, font=(self.family, 10, "bold")).pack(side="left")
        tk.Label(
            header, text="本地剪贴板搜索 · 完全离线", bg=PANEL, fg=MUTED, font=(self.family, 9)
        ).pack(side="right")

        self.var = tk.StringVar(master=self.win, value="")
        self.entry = tk.Entry(
            outer,
            textvariable=self.var,
            font=(self.family, 15),
            bg=PANEL,
            fg=FG,
            insertbackground=FG,
            relief="flat",
            highlightthickness=0,
            bd=0,
        )
        self.entry.pack(fill="x", padx=px(18), pady=(px(8), px(12)))
        self.var.trace_add("write", self._on_query_changed)

        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x")

        body = tk.Frame(outer, bg=PANEL)
        body.pack(fill="both", expand=True, padx=px(8), pady=px(8))
        self.listbox = tk.Listbox(
            body,
            activestyle="none",
            exportselection=False,
            selectmode="browse",
            borderwidth=0,
            highlightthickness=0,
            bg=PANEL,
            fg=FG,
            selectbackground=SEL_BG,
            selectforeground="#ffffff",
            font=(self.family, 11),
            height=15,
        )
        self.listbox.pack(fill="both", expand=True)

        footer = tk.Frame(outer, bg=PANEL)
        footer.pack(fill="x", padx=px(18), pady=(0, px(8)))
        tk.Label(
            footer,
            textvariable=self._hint_text,
            bg=PANEL,
            fg=MUTED,
            font=(self.family, 9),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    def _bind_events(self) -> None:
        self.win.bind("<Escape>", self._on_escape)
        self.win.bind("<Return>", self._on_return)
        self.win.bind("<KP_Enter>", self._on_return)
        self.win.bind("<Up>", lambda _e: self._move(-1))
        self.win.bind("<Down>", lambda _e: self._move(1))
        self.win.bind("<Prior>", lambda _e: self._move(-5))
        self.win.bind("<Next>", lambda _e: self._move(5))
        self.win.bind("<Home>", self._on_home)
        self.win.bind("<End>", self._on_end)
        self.listbox.bind("<ButtonRelease-1>", self._on_listbox_click)
        self.listbox.bind("<Double-Button-1>", self._on_listbox_double)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

    # -- geometry / focus --------------------------------------------------

    def _place(self) -> None:
        width, height = self.width, self.height
        x, y = 120, 140
        try:
            if sys.platform == "win32":
                from .winclip import cursor_workarea

                area = cursor_workarea()
            else:
                area = None
        except Exception:
            area = None
        if area:
            left, top, right, bottom = area
            x = left + max(0, (right - left - width) // 2)
            y = top + max(36, int((bottom - top - height) * 0.28))
        else:
            try:
                sw = int(self.win.winfo_screenwidth())
                sh = int(self.win.winfo_screenheight())
                x = max(0, (sw - width) // 2)
                y = max(36, int((sh - height) * 0.28))
            except tk.TclError:
                pass
        self.win.geometry(f"{width}x{height}+{x}+{y}")

    def _show(self) -> None:
        self._place()
        if sys.platform == "win32":
            try:
                from .winclip import get_foreground_window

                self._prev_hwnd = get_foreground_window()
            except Exception:
                self._prev_hwnd = 0
        self.win.deiconify()
        self.win.update_idletasks()
        self._raise_and_focus()
        try:
            self.win.grab_set()
        except tk.TclError:
            pass
        if self._after_id is not None:
            try:
                self.win.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self.var.set("")
        if self._after_id is not None:
            try:
                self.win.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self.entry.icursor("end")
        self._refresh()
        self.win.after(40, self._ensure_focus)

    def _raise_and_focus(self) -> None:
        try:
            self.win.attributes("-topmost", True)
            self.win.lift()
            self.win.focus_force()
            self.entry.focus_force()
        except tk.TclError:
            pass

    def _ensure_focus(self) -> None:
        if self._closing:
            return
        self._raise_and_focus()

    def refocus(self) -> None:
        if self._closing:
            return
        self._raise_and_focus()
        self.entry.select_range(0, "end")
        self.entry.icursor("end")
        self._refresh()

    # -- data --------------------------------------------------------------

    def _on_query_changed(self, *_args) -> None:
        if self._closing:
            return
        if self._after_id is not None:
            try:
                self.win.after_cancel(self._after_id)
            except Exception:
                pass
        self._after_id = self.win.after(90, self._refresh_from_timer)

    def _refresh_from_timer(self) -> None:
        self._after_id = None
        self._refresh()

    def _refresh(self) -> None:
        if self._closing:
            return
        query = self.var.get().strip()
        try:
            clips = self.store.search(query, limit=self.config.palette_limit)
        except Exception as exc:
            self._set_status(f"读取历史失败：{exc}")
            return
        self._items = clips
        self.listbox.delete(0, "end")
        if not clips:
            self._empty = True
            message = "  没有匹配的剪贴板内容" if query else "  剪贴板历史为空，先复制一段文字吧"
            self.listbox.insert("end", message)
            self.listbox.itemconfigure(0, foreground=MUTED)
            return
        self._empty = False
        for index, clip in enumerate(clips):
            star = "★ " if clip.pinned else "  "
            when = relative_time(clip.created_at)
            self.listbox.insert("end", f"{star}{preview(clip.content, 70)}   ·  {when}")
            if clip.pinned:
                self.listbox.itemconfigure(index, foreground="#ffd479")
        self.listbox.selection_set(0)
        self.listbox.activate(0)
        self.listbox.see(0)

    # -- actions -----------------------------------------------------------

    def _set_status(self, message: str) -> None:
        self._hint_text.set(message)
        if self._status_after_id is not None:
            try:
                self.win.after_cancel(self._status_after_id)
            except Exception:
                pass
        try:
            self._status_after_id = self.win.after(2600, self._reset_status)
        except tk.TclError:
            self._status_after_id = None

    def _reset_status(self) -> None:
        self._status_after_id = None
        if not self._closing:
            self._hint_text.set(HINT)

    def _on_escape(self, _event=None) -> str:
        self.close()
        return "break"

    def _on_return(self, _event=None) -> str:
        return self._choose()

    def _on_home(self, _event=None) -> str:
        if not self._empty:
            self._select_index(0)
        return "break"

    def _on_end(self, _event=None) -> str:
        if not self._empty and self._items:
            self._select_index(len(self._items) - 1)
        return "break"

    def _move(self, delta: int) -> str:
        if self._empty or not self._items:
            return "break"
        selected = self.listbox.curselection()
        index = int(selected[0]) if selected else 0
        size = len(self._items)
        self._select_index((index + delta) % size)
        return "break"

    def _select_index(self, index: int) -> None:
        if self._closing:
            return
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(index)
        self.listbox.activate(index)
        self.listbox.see(index)

    def _on_listbox_click(self, _event=None) -> None:
        # Keep keyboard focus on the entry so typing always edits the query.
        if not self._closing:
            self.win.after_idle(self._refocus_entry)

    def _refocus_entry(self) -> None:
        if not self._closing:
            try:
                self.entry.focus_set()
            except tk.TclError:
                pass

    def _on_listbox_double(self, event) -> str:
        if self._empty or not self._items:
            return "break"
        try:
            index = int(self.listbox.nearest(event.y))
        except (ValueError, tk.TclError, AttributeError):
            return "break"
        return self._choose(index)

    def _choose(self, index: int | None = None) -> str:
        if self._empty or not self._items:
            return "break"
        if index is None:
            selected = self.listbox.curselection()
            if not selected:
                return "break"
            index = int(selected[0])
        if not 0 <= index < len(self._items):
            return "break"
        clip = self._items[index]
        try:
            from .winclip import set_text

            set_text(clip.content)
        except Exception as exc:
            self._set_status(f"写入剪贴板失败：{exc}")
            return "break"
        auto = bool(self.config.auto_paste) and sys.platform == "win32"
        previous = self._prev_hwnd
        master = self.master
        self.close()
        if auto:
            from .winclip import restore_and_paste

            try:
                master.after(90, lambda: restore_and_paste(previous))
            except tk.TclError:
                pass
        return "break"

    def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        for attr in ("_after_id", "_status_after_id"):
            after_id = getattr(self, attr, None)
            if after_id is not None:
                try:
                    self.win.after_cancel(after_id)
                except Exception:
                    pass
                setattr(self, attr, None)
        try:
            self.win.grab_release()
        except Exception:
            pass
        try:
            self.store.close()
        except Exception:
            pass
        try:
            self.win.destroy()
        except Exception:
            pass
        if self.on_close is not None:
            self.on_close()
