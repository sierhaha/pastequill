"""The search palette.

The window is drawn as one continuous surface instead of a stack of native
widgets. A Canvas owns the frame, badges, selection and footer; a single
borderless Entry owns typing. That gives us pixel-level control over the
rounded rows and the warm "ember ink" palette without adding dependencies.

Keyboard remains the primary interface. The mouse is a first-class shortcut:
click a row to select it, double-click to copy, wheel to move, click ``×`` to
clear the search.
"""

from __future__ import annotations

import re
import sys
import tkinter as tk
from datetime import datetime, timezone
from tkinter import font as tkfont
from typing import Callable, Iterable

from . import theme, winclip
from .config import Config
from .store import Clip, ClipStore
from .util import parse_ts

# -- layout (logical pixels at 96 DPI) --------------------------------------
WIDTH = 820
HEIGHT = 560
SEARCH_X = 20
SEARCH_Y = 56
SEARCH_W = WIDTH - 2 * SEARCH_X
SEARCH_H = 48
SEARCH_TEXT_X = 66
SEARCH_TEXT_W = 690
LIST_TOP = 120
ROW_H = 48
ROW_STEP = 54
ROW_RADIUS = 12
VISIBLE_ROWS = 7
PAGE_STEP = 5
FOOTER_H = 52

PLACEHOLDER = "搜索剪贴板记录…"
EMPTY_TITLE_ALL = "剪贴板历史为空"
EMPTY_HINT_ALL = "复制一段文字，下一条会出现在这里"
EMPTY_TITLE_QUERY = "没有匹配的剪贴板内容"
EMPTY_HINT_QUERY = "换个关键词试试，或按 Esc 关闭"
HINT = "↑↓ 选择 · Enter 复制 · Esc 关闭 · 输入关键词筛选"

# Published names, kept for callers that imported the old palette constants.
BG = theme.BG
PANEL = theme.BG
FG = theme.FG
MUTED = theme.MUTED
ACCENT = theme.ACCENT
SEL_BG = theme.SELECT_BG
BORDER = theme.BORDER
UI_FONTS = theme.UI_FONTS


# -- pure helpers -----------------------------------------------------------
def _pick_family(master: tk.Misc, candidates: Iterable[str]) -> str:
    """Return the first installed Tk font family from *candidates*."""
    try:
        available = set(tkfont.families(master))
    except tk.TclError:
        available = set()
    for name in candidates:
        if name in available:
            return name
    return "TkDefaultFont"


def _compile_query(query: str) -> re.Pattern[str] | None:
    """Compile the search box into a highlighter, ignoring order and repeats."""
    tokens = [token for token in dict.fromkeys(query.split()) if token]
    if not tokens:
        return None
    # Longest token first so "deploy" wins over "de" at the same position.
    tokens.sort(key=len, reverse=True)
    return re.compile("|".join(re.escape(token) for token in tokens), re.IGNORECASE)


def _split_highlights(text: str, pattern: re.Pattern[str] | None) -> list[tuple[str, bool]]:
    """Split *text* into ``(piece, is_match)`` runs."""
    if pattern is None or not text:
        return [(text, False)]
    spans: list[tuple[str, bool]] = []
    cursor = 0
    for match in pattern.finditer(text):
        start, end = match.span()
        if start > cursor:
            spans.append((text[cursor:start], False))
        if end > start:
            spans.append((match.group(0), True))
        cursor = end
    if cursor < len(text):
        spans.append((text[cursor:], False))
    return spans or [(text, False)]


def _merge_spans(spans: Iterable[tuple[str, bool]]) -> list[tuple[str, bool]]:
    merged: list[tuple[str, bool]] = []
    for text, hit in spans:
        if not text:
            continue
        if merged and merged[-1][1] == hit:
            merged[-1] = (merged[-1][0] + text, hit)
        else:
            merged.append((text, hit))
    return merged


def _fit_spans(
    spans: list[tuple[str, bool]],
    max_width: float,
    measure: Callable[[str], int],
) -> list[tuple[str, bool]]:
    """Clip highlighted spans to *max_width* pixels, ending in an ellipsis."""
    if not spans or max_width <= 0:
        return [("…", False)] if spans else []
    if sum(measure(text) for text, _ in spans) <= max_width:
        return _merge_spans(spans)

    ellipsis = "…"
    budget = max_width - measure(ellipsis)
    out: list[tuple[str, bool]] = []
    used = 0.0
    for text, hit in spans:
        if not text:
            continue
        width = measure(text)
        if used + width <= budget:
            out.append((text, hit))
            used += width
            continue
        # The first piece that does not fit is cut at the character boundary.
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if used + measure(text[:mid]) <= budget:
                lo = mid
            else:
                hi = mid - 1
        if lo > 0:
            out.append((text[:lo], hit))
        break

    # Do not leave trailing whitespace before the ellipsis.
    while out:
        text, hit = out[-1]
        stripped = text.rstrip()
        if stripped:
            out[-1] = (stripped, hit)
            break
        out.pop()
    out.append((ellipsis, False))
    return _merge_spans(out)


def _preview_text(content: str, limit: int = 260) -> str:
    text = " ".join(content.split())
    if len(text) > limit:
        text = text[:limit]
    return text or "（空白内容）"


def _age_label(created_at: str, now: datetime | None = None) -> str:
    """Chinese relative age for a palette row, falling back to a date."""
    try:
        moment = parse_ts(created_at)
    except ValueError:
        return created_at
    if now is None:
        now = datetime.now(timezone.utc)
    seconds = (now - moment).total_seconds()
    if seconds < 60:
        return "刚刚"
    if seconds < 3600:
        return f"{int(seconds // 60)} 分钟前"
    if seconds < 86400:
        return f"{int(seconds // 3600)} 小时前"
    if seconds < 7 * 86400:
        return f"{int(seconds // 86400)} 天前"
    local = moment.astimezone()
    if local.year == now.astimezone().year:
        return local.strftime("%m-%d")
    return local.strftime("%Y-%m-%d")


def _rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    radius: float,
    **kwargs,
) -> int:
    """Draw a smooth rounded rectangle and return its canvas item id."""
    radius = max(0.0, min(float(radius), (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    if radius < 0.5:
        return canvas.create_rectangle(x1, y1, x2, y2, **kwargs)
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)


# -- the palette window -----------------------------------------------------
class Palette:
    def __init__(self, master: tk.Misc, db_file: str, config: Config, on_close: Callable[[], None] | None = None):
        self.master = master
        self.db_file = db_file
        self.config = config
        self._on_close = on_close
        self._closing = False
        self._after_id: str | None = None
        self._status_after_id: str | None = None
        self._status_message: str | None = None
        self._hover: int | None = None
        self._clear_bounds: tuple[float, float, float, float] | None = None
        self._items: list[Clip] = []
        self._row_previews: list[str] = []
        self._query_pattern: re.Pattern[str] | None = None
        self._empty_title = EMPTY_TITLE_ALL
        self._empty_hint = EMPTY_HINT_ALL
        self._selected = -1
        self._offset = 0
        self._empty = True
        self._scroll_thumb: int | None = None
        self._prev_hwnd: int | None = None

        self._store = ClipStore(
            db_file,
            max_items=config.max_items,
            retention_days=config.retention_days,
        )

        self.win = tk.Toplevel(master)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.configure(bg=theme.BG)
        try:
            self.win.attributes("-topmost", True)
        except tk.TclError:
            pass

        self._scale = self._detect_scale()
        self.width = int(round(WIDTH * self._scale))
        self.height = int(round(HEIGHT * self._scale))
        self._visible_rows = VISIBLE_ROWS

        self._family = _pick_family(master, theme.UI_FONTS)
        self._latin_family = _pick_family(master, theme.LATIN_FONTS)
        self._mono_family = _pick_family(master, theme.MONO_FONTS)
        self._build_fonts()
        self._build_ui()
        self._bind_events()
        self._draw_chrome()
        self._draw_search_state()
        self._show()

    # -- geometry and fonts -------------------------------------------------
    def _detect_scale(self) -> float:
        try:
            dpi = float(self.win.winfo_fpixels("1i"))
            return max(1.0, round(dpi / 96.0, 2))
        except (tk.TclError, ValueError):
            return 1.0

    def _u(self, value: float) -> int:
        return int(round(value * self._scale))

    def _font(self, family: str, px: float, weight: str = "normal") -> tkfont.Font:
        return tkfont.Font(
            root=self.win,
            family=family,
            size=-max(1, self._u(px)),
            weight=weight,
        )

    def _build_fonts(self) -> None:
        self.font_brand = self._font(self._latin_family, 16, "bold")
        self.font_label = self._font(self._family, 11)
        self.font_entry = self._font(self._family, 16)
        self.font_row = self._font(self._family, 15)
        self.font_meta = self._font(self._family, 11)
        self.font_badge = self._font(self._mono_family, 9, "bold")
        self.font_star = self._font(self._family, 12, "bold")
        self.font_empty_title = self._font(self._family, 15, "bold")
        self.font_empty_hint = self._font(self._family, 12)
        self.font_key = self._font(self._family, 10, "bold")
        self.font_footer = self._font(self._family, 11)
        self.font_clear = self._font(self._family, 14, "bold")

    # -- widgets ------------------------------------------------------------
    def _build_ui(self) -> None:
        self.canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=self.height,
            bg=theme.BG,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.var = tk.StringVar(master=self.win, value="")

        self.entry = tk.Entry(
            self.canvas,
            textvariable=self.var,
            font=self.font_entry,
            bg=theme.SEARCH_BG,
            fg=theme.FG_STRONG,
            insertbackground=theme.ACCENT,
            insertwidth=max(1, self._u(2)),
            selectbackground="#3B2E27",
            selectforeground=theme.FG_STRONG,
            relief="flat",
            bd=0,
            highlightthickness=0,
            exportselection=False,
        )
        self._entry_window = self.canvas.create_window(
            self._u(SEARCH_TEXT_X),
            self._u(SEARCH_Y + SEARCH_H / 2),
            anchor="w",
            window=self.entry,
            width=self._u(SEARCH_TEXT_W),
        )

        self.placeholder = tk.Label(
            self.canvas,
            text=PLACEHOLDER,
            font=self.font_entry,
            bg=theme.SEARCH_BG,
            fg=theme.FAINT,
            anchor="w",
            padx=0,
            pady=0,
            bd=0,
        )
        self._placeholder_item = self.canvas.create_window(
            self._u(SEARCH_TEXT_X),
            self._u(SEARCH_Y + SEARCH_H / 2),
            anchor="w",
            window=self.placeholder,
            width=self._u(SEARCH_TEXT_W),
        )
        self.placeholder.bind("<Button-1>", self._focus_entry_from_placeholder)

    def _bind_events(self) -> None:
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        self.var.trace_add("write", self._on_var_changed)
        for sequence, handler in (
            ("<Return>", self._on_return),
            ("<KP_Enter>", self._on_return),
            ("<Escape>", self._on_escape),
            ("<Up>", lambda _event: self._move(-1)),
            ("<Down>", lambda _event: self._move(1)),
            ("<Home>", self._on_home),
            ("<End>", self._on_end),
            ("<Prior>", lambda _event: self._move(-PAGE_STEP)),
            ("<Next>", lambda _event: self._move(PAGE_STEP)),
            ("<Control-Home>", self._on_home),
            ("<Control-End>", self._on_end),
        ):
            self.entry.bind(sequence, handler)

        # Bind navigation on the toplevel as well, so it keeps working for a
        # moment while keyboard focus is moving between widgets.
        for sequence, handler in (
            ("<Escape>", self._on_escape),
            ("<Return>", self._on_return),
            ("<KP_Enter>", self._on_return),
            ("<Up>", lambda _event: self._move(-1)),
            ("<Down>", lambda _event: self._move(1)),
            ("<Home>", self._on_home),
            ("<End>", self._on_end),
            ("<Prior>", lambda _event: self._move(-PAGE_STEP)),
            ("<Next>", lambda _event: self._move(PAGE_STEP)),
        ):
            self.win.bind(sequence, handler)

        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", self._on_leave)

        # Bind the wheel once on the toplevel: every child inherits this
        # binding through its bindtags, without firing twice.
        self.win.bind("<MouseWheel>", self._on_mousewheel)
        self.win.bind("<Button-4>", self._on_wheel_up)
        self.win.bind("<Button-5>", self._on_wheel_down)

    # -- window lifecycle ---------------------------------------------------
    def _place(self) -> None:
        screen_w = self.win.winfo_screenwidth()
        screen_h = self.win.winfo_screenheight()
        x1, y1, x2, y2 = winclip.cursor_workarea()
        if not x2 or not y2:
            x1, y1, x2, y2 = 0, 0, screen_w, screen_h
        x = x1 + max(0, ((x2 - x1) - self.width) // 2)
        y = y1 + max(0, int(((y2 - y1) - self.height) * 0.28))
        self.win.geometry(f"{self.width}x{self.height}+{x}+{y}")

    def _apply_window_style(self) -> None:
        """Round the native window: DWM preference plus a region fallback."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.WinDLL("user32", use_last_error=True)
            dwmapi = ctypes.WinDLL("dwmapi")
            gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            user32.GetWindowRect.restype = wintypes.BOOL
            user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
            user32.SetWindowRgn.restype = ctypes.c_int
            gdi32.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
            gdi32.CreateRoundRectRgn.restype = wintypes.HRGN
            gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
            gdi32.DeleteObject.restype = wintypes.BOOL
            dwmapi.DwmSetWindowAttribute.argtypes = [
                wintypes.HWND,
                wintypes.DWORD,
                ctypes.c_void_p,
                wintypes.DWORD,
            ]
            dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long

            hwnd = int(self.win.winfo_id())
            parent = int(user32.GetParent(hwnd) or 0)
            preference = ctypes.c_int(2)  # DWMWCP_ROUND
            for handle in (parent, hwnd):
                if not handle:
                    continue
                dwmapi.DwmSetWindowAttribute(
                    ctypes.c_void_p(handle),
                    33,  # DWMWA_WINDOW_CORNER_PREFERENCE
                    ctypes.byref(preference),
                    ctypes.sizeof(preference),
                )
            # A borderless (overrideredirect) window is excluded from DWM's
            # rounded corners on Windows 11. Clip its native region as well so
            # the palette has soft corners on every supported Windows version.
            root_handle = parent or hwnd
            rect = wintypes.RECT()
            if user32.GetWindowRect(root_handle, ctypes.byref(rect)):
                width = rect.right - rect.left
                height = rect.bottom - rect.top
                diameter = self._u(16) * 2
                region = gdi32.CreateRoundRectRgn(0, 0, width + 1, height + 1, diameter, diameter)
                if region and not user32.SetWindowRgn(root_handle, region, True):
                    gdi32.DeleteObject(region)
        except Exception:
            # Square corners are a perfectly fine fallback.
            pass

    def _show(self) -> None:
        self._cancel_timer("_after_id")
        self.var.set("")
        self._prev_hwnd = winclip.get_foreground_window()
        self._place()
        self.win.deiconify()
        self.win.update_idletasks()
        self._apply_window_style()
        try:
            self.win.lift()
            self.win.attributes("-topmost", True)
        except tk.TclError:
            pass
        try:
            self.win.grab_set()
        except tk.TclError:
            pass
        self._refresh()
        self.win.after(40, self._ensure_focus)

    def _ensure_focus(self) -> None:
        if self._closing:
            return
        try:
            self.win.focus_force()
            self.entry.focus_set()
        except tk.TclError:
            pass

    def _refocus_entry(self) -> None:
        if self._closing:
            return
        try:
            self.entry.focus_set()
        except tk.TclError:
            pass

    def _focus_entry_from_placeholder(self, _event=None):
        self._refocus_entry()
        return "break"

    def refocus(self) -> None:
        """Bring an already-open palette back to the front and focus search."""
        if self._closing:
            return
        try:
            self.win.deiconify()
            self.win.lift()
            self.win.focus_force()
            self.entry.focus_set()
            self.entry.select_range(0, tk.END)
            self.entry.icursor(tk.END)
        except tk.TclError:
            pass
        self._refresh()

    # -- timers -------------------------------------------------------------
    def _cancel_timer(self, attr: str) -> None:
        timer = getattr(self, attr, None)
        if timer is not None:
            try:
                self.win.after_cancel(timer)
            except (tk.TclError, ValueError):
                pass
            setattr(self, attr, None)

    def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._cancel_timer("_after_id")
        self._cancel_timer("_status_after_id")
        try:
            self.win.grab_release()
        except tk.TclError:
            pass
        try:
            self._store.close()
        except Exception:
            pass
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        if self._on_close is not None:
            self._on_close()

    # -- drawing: chrome ----------------------------------------------------
    def _draw_chrome(self) -> None:
        c = self.canvas
        c.delete("chrome")
        u = self._u
        hair = max(1, int(round(self._scale)))

        # Brand tile: a warm apricot square with the ivory quill from the icon.
        _rounded_rect(
            c, u(24), u(17), u(50), u(43), u(8),
            fill=theme.ACCENT, outline="", tags=("chrome", "brand-tile"),
        )
        ox, oy = 24.0, 17.0

        def lp(x: float, y: float) -> tuple[int, int]:
            return (u(ox + x), u(oy + y))

        feather = [
            lp(20.8, 4.6), lp(17.8, 4.9), lp(13.2, 6.6), lp(9.8, 10.2),
            lp(7.9, 14.6), lp(7.2, 18.4), lp(10.8, 17.1), lp(14.2, 14.6),
            lp(17.6, 10.6), lp(20.8, 4.6),
        ]
        coords = [value for point in feather for value in point]
        c.create_polygon(
            *coords, smooth=True, splinesteps=24,
            fill="#FFF6EC", outline="", tags=("chrome", "brand-feather"),
        )
        c.create_line(
            *lp(5.6, 21.2), *lp(20.2, 5.4),
            fill="#8A3F23", width=max(1, u(1.5)), capstyle="round",
            tags=("chrome", "brand-feather"),
        )
        for start, end in (
            ((11.4, 15.8), (10.2, 12.2)),
            ((14.4, 12.7), (13.2, 9.1)),
            ((17.1, 9.5), (16.0, 6.4)),
        ):
            c.create_line(
                *lp(*start), *lp(*end),
                fill="#8A3F23", width=max(1, u(1.0)), capstyle="round",
                tags=("chrome", "brand-feather"),
            )

        c.create_text(
            u(60), u(30), text="PasteQuill", anchor="w",
            font=self.font_brand, fill=theme.FG_STRONG, tags=("chrome", "brand-name"),
        )

        # "Local · offline" pill: the green dot is the only green in the window.
        label = "本地 · 完全离线"
        text_w = self.font_label.measure(label)
        pad = u(11)
        dot_w = u(6)
        gap = u(7)
        chip_h = u(26)
        chip_y1 = u(17)
        chip_x2 = self.width - u(24)
        chip_x1 = chip_x2 - pad - dot_w - gap - text_w - pad
        _rounded_rect(
            c, chip_x1, chip_y1, chip_x2, chip_y1 + chip_h, chip_h / 2,
            fill=theme.CHIP_BG, outline=theme.CHIP_BORDER, width=hair,
            tags=("chrome", "privacy-chip"),
        )
        cy = chip_y1 + chip_h / 2
        dot_cx = chip_x1 + pad + dot_w / 2
        c.create_oval(
            dot_cx - dot_w / 2, cy - dot_w / 2, dot_cx + dot_w / 2, cy + dot_w / 2,
            fill=theme.SUCCESS, outline="", tags=("chrome", "privacy-dot"),
        )
        c.create_text(
            chip_x1 + pad + dot_w + gap, cy, text=label, anchor="w",
            font=self.font_label, fill=theme.MUTED, tags=("chrome", "privacy-text"),
        )

        # Search field: a recessed rounded capsule under the header.
        _rounded_rect(
            c, u(SEARCH_X), u(SEARCH_Y), u(SEARCH_X + SEARCH_W), u(SEARCH_Y + SEARCH_H),
            u(14), fill=theme.SEARCH_BG, outline=theme.SEARCH_BORDER, width=hair,
            tags=("chrome", "search-box"),
        )

    def _draw_search_state(self) -> None:
        c = self.canvas
        u = self._u
        c.delete("search-dynamic")

        query = self.var.get()
        active = bool(query)
        try:
            c.itemconfigure(self._placeholder_item, state="hidden" if active else "normal")
            if not active:
                c.tag_raise(self._placeholder_item)
        except tk.TclError:
            pass

        icon_color = theme.ACCENT if active else theme.MUTED
        icon_width = max(1, u(1.8))
        c.create_oval(
            u(36.6), u(72.8), u(48.4), u(84.6),
            outline=icon_color, width=icon_width, tags=("search-dynamic", "search-icon"),
        )
        c.create_line(
            u(46.8), u(82.8), u(52.2), u(88.2),
            fill=icon_color, width=icon_width, capstyle="round",
            tags=("search-dynamic", "search-icon"),
        )

        if active:
            cx = SEARCH_X + SEARCH_W - 24
            cy = SEARCH_Y + SEARCH_H / 2
            self._clear_bounds = (cx - 14, cy - 16, cx + 14, cy + 16)
            _rounded_rect(
                c, u(cx - 10), u(cy - 10), u(cx + 10), u(cy + 10), u(10),
                fill="#252C38", outline="", tags=("search-dynamic", "clear-button"),
            )
            c.create_text(
                u(cx), u(cy - 0.5), text="×", font=self.font_clear,
                fill=theme.FG_SOFT, tags=("search-dynamic", "clear-button"),
            )
        else:
            self._clear_bounds = None

    # -- drawing: rows, empty state, scrollbar ------------------------------
    def _draw_rows(self) -> None:
        c = self.canvas
        c.delete("rows")
        c.delete("scroll")
        c.delete("empty")
        self._scroll_thumb = None

        if not self._items:
            self._draw_empty(c)
            return

        u = self._u
        hair = max(1, int(round(self._scale)))
        meta_right = self.width - u(30)
        for slot in range(self._visible_rows):
            index = self._offset + slot
            if index >= len(self._items):
                break
            clip = self._items[index]
            y_top = LIST_TOP + slot * ROW_STEP
            y1, y2 = u(y_top), u(y_top + ROW_H)
            selected = index == self._selected

            if selected:
                _rounded_rect(
                    c, u(14), y1, self.width - u(14), y2, u(ROW_RADIUS),
                    fill=theme.SELECT_BG, outline=theme.SELECT_BORDER, width=hair,
                    tags=("rows", "row-bg", "row-selected"),
                )
                c.create_line(
                    u(21), u(y_top + 15), u(21), u(y_top + 33),
                    fill=theme.ACCENT, width=max(2, u(3)), capstyle="round",
                    tags=("rows", "row-selection-bar"),
                )
            elif index == self._hover:
                _rounded_rect(
                    c, u(14), y1, self.width - u(14), y2, u(ROW_RADIUS),
                    fill=theme.SURFACE_HOVER, outline="",
                    tags=("rows", "row-bg", "row-hover"),
                )

            # Kind badge: star for pinned clips, TXT for everything else.
            bx1, bx2 = u(32), u(62)
            by1, by2 = u(y_top + 13), u(y_top + 35)
            cy = u(y_top + 24)
            if clip.pinned:
                _rounded_rect(
                    c, bx1, by1, bx2, by2, u(7),
                    fill=theme.PIN_BG, outline="", tags=("rows", "row-badge", "pinned-tile"),
                )
                c.create_text(
                    u(47), cy, text="★", font=self.font_star, fill=theme.PIN_FG,
                    tags=("rows", "row-badge", "pinned-star"),
                )
            else:
                _rounded_rect(
                    c, bx1, by1, bx2, by2, u(7),
                    fill=theme.SELECT_TILE_BG if selected else theme.TILE_BG,
                    outline=theme.SELECT_TILE_BORDER if selected else theme.TILE_BORDER,
                    width=hair, tags=("rows", "row-badge", "text-tile"),
                )
                c.create_text(
                    u(47), cy, text="TXT", font=self.font_badge,
                    fill=theme.SELECT_TILE_LABEL if selected else theme.TILE_LABEL,
                    tags=("rows", "row-badge", "text-badge"),
                )

            # Content, with every query token highlighted in warm apricot.
            text_x = u(74)
            meta = _age_label(clip.created_at)
            meta_w = self.font_meta.measure(meta)
            max_width = meta_right - meta_w - u(14) - text_x
            spans = _split_highlights(self._row_previews[index], self._query_pattern)
            fitted = _fit_spans(spans, max_width, self.font_row.measure)
            base_fill = theme.FG_STRONG if selected else theme.FG
            match_fill = theme.ACCENT_BRIGHT
            x = text_x
            for piece, hit in fitted:
                if not piece:
                    continue
                c.create_text(
                    x, cy, text=piece, anchor="w", font=self.font_row,
                    fill=match_fill if hit else base_fill,
                    tags=("rows", "row-text", "match-text" if hit else "plain-text"),
                )
                x += self.font_row.measure(piece)

            c.create_text(
                meta_right, cy, text=meta, anchor="e", font=self.font_meta,
                fill=theme.META_SELECTED if selected else theme.MUTED,
                tags=("rows", "row-meta"),
            )

        self._draw_scrollbar(c)

    def _draw_empty(self, c: tk.Canvas) -> None:
        u = self._u
        hair = max(1, int(round(self._scale)))
        cx = WIDTH / 2
        tile_top = LIST_TOP + 130
        tile_size = 58
        _rounded_rect(
            c, u(cx - tile_size / 2), u(tile_top), u(cx + tile_size / 2), u(tile_top + tile_size),
            u(18), fill="#171C25", outline="#2A323F", width=hair,
            tags=("empty", "empty-tile"),
        )
        cy = tile_top + tile_size / 2
        icon = theme.ACCENT
        lw = max(1, u(2.2))
        c.create_oval(
            u(cx - 10), u(cy - 10), u(cx + 6), u(cy + 6),
            outline=icon, width=lw, tags=("empty", "empty-icon"),
        )
        c.create_line(
            u(cx + 4.4), u(cy + 4.4), u(cx + 12.5), u(cy + 12.5),
            fill=icon, width=lw, capstyle="round", tags=("empty", "empty-icon"),
        )
        c.create_text(
            u(cx), u(LIST_TOP + 210), text=self._empty_title, anchor="center",
            font=self.font_empty_title, fill=theme.FG,
            tags=("empty", "empty-title"),
        )
        c.create_text(
            u(cx), u(LIST_TOP + 236), text=self._empty_hint, anchor="center",
            font=self.font_empty_hint, fill=theme.MUTED,
            tags=("empty", "empty-hint"),
        )

    def _draw_scrollbar(self, c: tk.Canvas) -> None:
        total = len(self._items)
        if total <= self._visible_rows:
            return
        u = self._u
        x = self.width - u(8)
        track_top = LIST_TOP + 8
        track_h = self._visible_rows * ROW_STEP - 14
        c.create_line(
            x, u(track_top), x, u(track_top + track_h),
            fill=theme.SCROLL_TRACK, width=max(2, u(3)), capstyle="round",
            tags=("scroll", "scroll-track"),
        )
        thumb_h = max(22.0, track_h * self._visible_rows / total)
        max_offset = max(1, total - self._visible_rows)
        offset = max(0, min(self._offset, max_offset))
        thumb_top = track_top + (track_h - thumb_h) * (offset / max_offset)
        self._scroll_thumb = c.create_line(
            x, u(thumb_top), x, u(thumb_top + thumb_h),
            fill=theme.SCROLL_THUMB, width=max(2, u(3)), capstyle="round",
            tags=("scroll", "scroll-thumb"),
        )

    # -- drawing: footer ----------------------------------------------------
    def _draw_keycap(self, x: int, cy: int, label: str) -> int:
        c = self.canvas
        u = self._u
        hair = max(1, int(round(self._scale)))
        tw = self.font_key.measure(label)
        height = u(22)
        width = tw + 2 * u(7)
        _rounded_rect(
            c, x, cy - height / 2, x + width, cy + height / 2, u(6),
            fill=theme.KEYCAP_BG, outline=theme.KEYCAP_BORDER, width=hair,
            tags=("footer", "keycap"),
        )
        c.create_text(
            x + width / 2, cy, text=label, font=self.font_key,
            fill=theme.KEYCAP_FG, anchor="center", tags=("footer", "keycap-label"),
        )
        return x + width

    def _draw_footer(self) -> None:
        c = self.canvas
        c.delete("footer")
        u = self._u
        hair = max(1, int(round(self._scale)))
        top = HEIGHT - FOOTER_H
        cy = top + FOOTER_H / 2
        c.create_line(
            u(20), u(top), self.width - u(20), u(top),
            fill=theme.FOOTER_LINE, width=hair, tags=("footer", "footer-rule"),
        )

        if self._status_message:
            msg = self._status_message
            left = u(24)
            dot_r = max(2, u(3))
            c.create_oval(
                left, u(cy) - dot_r, left + 2 * dot_r, u(cy) + dot_r,
                fill=theme.DANGER, outline="", tags=("footer", "status-dot"),
            )
            text_x = left + 2 * dot_r + u(9)
            max_width = self.width - u(24) - text_x
            pieces = _fit_spans([(msg, False)], max_width, self.font_footer.measure)
            x = text_x
            for piece, _hit in pieces:
                c.create_text(
                    x, u(cy), text=piece, anchor="w", font=self.font_footer,
                    fill=theme.DANGER, tags=("footer", "status-text"),
                )
                x += self.font_footer.measure(piece)
            return

        x = u(22)
        for key, label in (("↑ ↓", "选择"), ("Enter", "复制"), ("Esc", "关闭")):
            x = self._draw_keycap(x, u(cy), key)
            c.create_text(
                x + u(6), u(cy), text=label, anchor="w", font=self.font_footer,
                fill=theme.MUTED, tags=("footer", "hint-label"),
            )
            x += u(6) + self.font_footer.measure(label) + u(15)

        query = self.var.get().strip()
        count = len(self._items)
        count_text = f"{count} 条结果" if query else f"{count} 条记录"
        c.create_text(
            self.width - u(24), u(cy), text=count_text, anchor="e",
            font=self.font_footer, fill=theme.MUTED, tags=("footer", "result-count"),
        )

    # -- query and state ----------------------------------------------------
    def _on_var_changed(self, *_args) -> None:
        self._on_query_changed()

    def _on_query_changed(self) -> None:
        if self._closing:
            return
        self._draw_search_state()
        self._cancel_timer("_after_id")
        try:
            self._after_id = self.win.after(90, self._refresh_from_timer)
        except tk.TclError:
            self._after_id = None

    def _refresh_from_timer(self) -> None:
        self._after_id = None
        if self._closing:
            return
        self._refresh()

    def _refresh(self) -> None:
        if self._closing:
            return
        query = self.var.get().strip()
        error: str | None = None
        try:
            if query:
                self._query_pattern = _compile_query(query)
                clips = self._store.search(query, limit=self.config.palette_limit)
                self._empty_title = EMPTY_TITLE_QUERY
                self._empty_hint = EMPTY_HINT_QUERY
            else:
                self._query_pattern = None
                clips = self._store.list(limit=self.config.palette_limit)
                self._empty_title = EMPTY_TITLE_ALL
                self._empty_hint = EMPTY_HINT_ALL
        except Exception as exc:  # sqlite3.Error or a malformed stored pattern
            clips = []
            error = f"读取剪贴板历史失败：{exc}"
            self._empty_title = EMPTY_TITLE_QUERY
            self._empty_hint = EMPTY_HINT_QUERY
        self._items = list(clips)
        self._row_previews = [_preview_text(clip.content) for clip in self._items]
        self._offset = 0
        self._hover = None
        self._selected = 0 if self._items else -1
        self._empty = not self._items
        self._draw_rows()
        self._draw_footer()
        if error:
            self._set_status(error)

    # -- status -------------------------------------------------------------
    def _set_status(self, message: str) -> None:
        if self._closing:
            return
        self._status_message = message
        self._draw_footer()
        self._cancel_timer("_status_after_id")
        try:
            self._status_after_id = self.win.after(2600, self._reset_status)
        except tk.TclError:
            self._status_after_id = None

    def _reset_status(self) -> None:
        self._status_after_id = None
        self._status_message = None
        if self._closing:
            return
        self._draw_footer()

    # -- selection and keyboard ---------------------------------------------
    def _select_index(self, index: int, reveal: bool = True) -> None:
        if not self._items:
            self._selected = -1
            return
        index = max(0, min(len(self._items) - 1, index))
        self._selected = index
        if reveal:
            if index < self._offset:
                self._offset = index
            elif index >= self._offset + self._visible_rows:
                self._offset = index - self._visible_rows + 1
            max_offset = max(0, len(self._items) - self._visible_rows)
            self._offset = max(0, min(self._offset, max_offset))
        self._draw_rows()

    def _move(self, delta: int) -> str:
        if not self._items:
            return "break"
        count = len(self._items)
        start = self._selected if self._selected >= 0 else 0
        self._select_index((start + delta) % count)
        return "break"

    def _on_home(self, _event=None) -> str:
        if self._items:
            self._select_index(0)
        return "break"

    def _on_end(self, _event=None) -> str:
        if self._items:
            self._select_index(len(self._items) - 1)
        return "break"

    def _on_escape(self, _event=None) -> str:
        self.close()
        return "break"

    def _on_return(self, _event=None) -> str:
        return self._choose()

    # -- pointer ------------------------------------------------------------
    def _hit_row(self, lx: float, ly: float) -> int | None:
        if self._empty or not self._items:
            return None
        if lx < 14 or lx > WIDTH - 14:
            return None
        rel = ly - LIST_TOP
        if rel < 0:
            return None
        slot = int(rel // ROW_STEP)
        if slot < 0 or slot >= self._visible_rows:
            return None
        if rel - slot * ROW_STEP > ROW_H:
            return None
        index = self._offset + slot
        if 0 <= index < len(self._items):
            return index
        return None

    def _hit_clear(self, lx: float, ly: float) -> bool:
        if self._clear_bounds is None:
            return False
        x1, y1, x2, y2 = self._clear_bounds
        return x1 <= lx <= x2 and y1 <= ly <= y2

    def _on_click(self, event):
        if self._closing:
            return "break"
        lx = event.x / self._scale
        ly = event.y / self._scale
        if self._hit_clear(lx, ly):
            self._clear_query()
            return "break"
        index = self._hit_row(lx, ly)
        if index is not None:
            self._select_index(index, reveal=False)
        self._refocus_entry()
        return "break"

    def _on_double_click(self, event):
        if self._closing:
            return "break"
        index = self._hit_row(event.x / self._scale, event.y / self._scale)
        if index is not None and self._items:
            return self._choose(index)
        return "break"

    def _on_motion(self, event):
        if self._closing:
            return
        lx = event.x / self._scale
        ly = event.y / self._scale
        index = self._hit_row(lx, ly)
        if index != self._hover:
            self._hover = index
            self._draw_rows()
        try:
            self.canvas.configure(cursor="hand2" if (index is not None or self._hit_clear(lx, ly)) else "")
        except tk.TclError:
            pass

    def _on_leave(self, _event=None):
        if self._closing:
            return
        if self._hover is not None:
            self._hover = None
            self._draw_rows()
        try:
            self.canvas.configure(cursor="")
        except tk.TclError:
            pass

    def _on_mousewheel(self, event):
        if self._closing or not self._items:
            return "break"
        delta = int(getattr(event, "delta", 0) or 0)
        if not delta:
            return "break"
        steps = -1 if delta > 0 else 1
        if abs(delta) >= 240:
            steps *= 2
        return self._move(steps)

    def _on_wheel_up(self, _event=None):
        if self._closing or not self._items:
            return "break"
        return self._move(-1)

    def _on_wheel_down(self, _event=None):
        if self._closing or not self._items:
            return "break"
        return self._move(1)

    def _clear_query(self) -> None:
        if self._closing:
            return
        self.var.set("")
        try:
            self.entry.icursor(tk.END)
        except tk.TclError:
            pass
        self._refocus_entry()

    # -- choosing -----------------------------------------------------------
    def _choose(self, index: int | None = None) -> str:
        if not self._items:
            return "break"
        target = self._selected if index is None else index
        if target < 0 or target >= len(self._items):
            return "break"
        clip = self._items[target]
        try:
            winclip.set_text(clip.content)
        except Exception as exc:
            self._set_status(f"写入剪贴板失败：{exc}")
            return "break"
        auto_paste = bool(getattr(self.config, "auto_paste", False))
        previous_hwnd = self._prev_hwnd
        self.close()
        if auto_paste:
            try:
                self.master.after(90, lambda hwnd=previous_hwnd: winclip.restore_and_paste(hwnd))
            except tk.TclError:
                pass
        return "break"
