"""Minimal Win32 clipboard access via ctypes (no third-party dependencies).

Only text (``CF_UNICODETEXT``) is handled. Everything here is a thin wrapper:
the interesting logic (dedupe, filtering, retention) lives in ``store`` and
``watcher`` and is unit-tested without touching the real clipboard.
"""

from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes

IS_WINDOWS = sys.platform == "win32"

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
SW_RESTORE = 9
VK_CONTROL = 0x11
VK_V = 0x56
KEYEVENTF_KEYUP = 0x0002

EXCLUDE_FORMAT_NAME = "ExcludeClipboardContentFromMonitorProcessing"
CAN_INCLUDE_FORMAT_NAME = "CanIncludeInClipboardHistory"

_user32 = None
_kernel32 = None
_formats: dict[str, int] = {}


def enable_dpi_awareness() -> None:
    """Opt into per-monitor DPI awareness before the first Tk window exists.

    Without this, Windows scales the whole Tk palette as a bitmap on high-DPI
    displays (blurry text). Already-aware processes simply fail the API calls
    and keep their existing mode.
    """
    if not IS_WINDOWS:
        return
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        set_context = getattr(user32, "SetProcessDpiAwarenessContext", None)
        if set_context is not None:
            set_context.argtypes = [ctypes.c_void_p]
            set_context.restype = wintypes.BOOL
            if set_context(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
                return
        try:
            shcore = ctypes.WinDLL("shcore", use_last_error=True)
            shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
            shcore.SetProcessDpiAwareness.restype = ctypes.c_long
            if shcore.SetProcessDpiAwareness(2) == 0:  # PROCESS_PER_MONITOR_DPI_AWARE
                return
        except (OSError, AttributeError):
            pass
        user32.SetProcessDPIAware()  # Windows 7/8 fallback
    except Exception:
        pass


def _api():
    """Load Win32 libraries once and declare prototypes (64-bit safe)."""
    global _user32, _kernel32
    if _user32 is None:
        if not IS_WINDOWS:
            raise OSError("Clipboard access is only available on Windows")
        u = ctypes.WinDLL("user32", use_last_error=True)
        k = ctypes.WinDLL("kernel32", use_last_error=True)

        u.OpenClipboard.argtypes = [wintypes.HWND]
        u.OpenClipboard.restype = wintypes.BOOL
        u.CloseClipboard.argtypes = []
        u.CloseClipboard.restype = wintypes.BOOL
        u.EmptyClipboard.argtypes = []
        u.EmptyClipboard.restype = wintypes.BOOL
        u.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
        u.IsClipboardFormatAvailable.restype = wintypes.BOOL
        u.GetClipboardData.argtypes = [wintypes.UINT]
        u.GetClipboardData.restype = wintypes.HANDLE
        u.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        u.SetClipboardData.restype = wintypes.HANDLE
        u.GetClipboardSequenceNumber.argtypes = []
        u.GetClipboardSequenceNumber.restype = wintypes.DWORD
        u.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
        u.RegisterClipboardFormatW.restype = wintypes.UINT
        u.GetForegroundWindow.argtypes = []
        u.GetForegroundWindow.restype = wintypes.HWND
        u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.SetForegroundWindow.restype = wintypes.BOOL
        u.IsWindow.argtypes = [wintypes.HWND]
        u.IsWindow.restype = wintypes.BOOL
        u.IsIconic.argtypes = [wintypes.HWND]
        u.IsIconic.restype = wintypes.BOOL
        u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u.ShowWindow.restype = wintypes.BOOL
        u.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_void_p]
        u.keybd_event.restype = None
        u.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        u.GetCursorPos.restype = wintypes.BOOL
        u.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
        u.MonitorFromPoint.restype = wintypes.HANDLE
        u.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        u.GetMonitorInfoW.restype = wintypes.BOOL

        k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        k.GlobalAlloc.restype = wintypes.HGLOBAL
        k.GlobalLock.argtypes = [wintypes.HGLOBAL]
        k.GlobalLock.restype = wintypes.LPVOID
        k.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
        k.GlobalUnlock.restype = wintypes.BOOL
        k.GlobalFree.argtypes = [wintypes.HGLOBAL]
        k.GlobalFree.restype = wintypes.HGLOBAL
        # c_void_p (not LPCWSTR): callers pass the raw pointer returned by GlobalLock.
        k.lstrlenW.argtypes = [ctypes.c_void_p]
        k.lstrlenW.restype = ctypes.c_int

        _user32, _kernel32 = u, k
    return _user32, _kernel32


def _registered_format(name: str) -> int:
    if name not in _formats:
        u, _ = _api()
        _formats[name] = int(u.RegisterClipboardFormatW(name))
    return _formats[name]


def _open_clipboard(retries: int = 12, delay: float = 0.015) -> None:
    """Open the clipboard, retrying while another process holds it."""
    u, _ = _api()
    for attempt in range(retries):
        if u.OpenClipboard(None):
            return
        if attempt < retries - 1:
            time.sleep(delay)
    raise ctypes.WinError(ctypes.get_last_error(), "Could not open the clipboard")


def sequence_number() -> int:
    """Return the system clipboard sequence number (changes on every write)."""
    u, _ = _api()
    return int(u.GetClipboardSequenceNumber())


def clipboard_excluded() -> bool:
    """True when the clipboard owner asked monitors/history not to record it.

    Password managers and similar tools set
    ``ExcludeClipboardContentFromMonitorProcessing`` or
    ``CanIncludeInClipboardHistory = 0``. Remaining respectful of that flag is
    the main privacy guard of the watcher.
    """
    u, k = _api()
    exclude_fmt = _registered_format(EXCLUDE_FORMAT_NAME)
    can_include_fmt = _registered_format(CAN_INCLUDE_FORMAT_NAME)

    has_exclude = bool(exclude_fmt and u.IsClipboardFormatAvailable(exclude_fmt))
    has_can_include = bool(can_include_fmt and u.IsClipboardFormatAvailable(can_include_fmt))
    if not has_exclude and not has_can_include:
        return False
    if has_exclude:
        return True

    # CanIncludeInClipboardHistory is a DWORD; 0 means "do not keep".
    _open_clipboard()
    try:
        handle = u.GetClipboardData(can_include_fmt)
        if not handle:
            return False
        ptr = k.GlobalLock(handle)
        if not ptr:
            return False
        try:
            value = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_uint32)).contents.value
        finally:
            k.GlobalUnlock(handle)
        return value == 0
    finally:
        u.CloseClipboard()


def get_text() -> str | None:
    """Read clipboard text (CF_UNICODETEXT), or None when there is none."""
    u, k = _api()
    if not u.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return None
    _open_clipboard()
    try:
        handle = u.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        ptr = k.GlobalLock(handle)
        if not ptr:
            raise ctypes.WinError(ctypes.get_last_error(), "GlobalLock failed")
        try:
            length = int(k.lstrlenW(ptr))
            raw = ctypes.string_at(ptr, length * 2)
            return raw.decode("utf-16-le", errors="replace")
        finally:
            k.GlobalUnlock(handle)
    finally:
        u.CloseClipboard()


def set_text(text: str) -> None:
    """Replace the clipboard contents with ``text``."""
    u, k = _api()
    data = text.encode("utf-16-le") + b"\x00\x00"
    _open_clipboard()
    try:
        if not u.EmptyClipboard():
            raise ctypes.WinError(ctypes.get_last_error(), "EmptyClipboard failed")
        handle = k.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error(), "GlobalAlloc failed")
        ptr = k.GlobalLock(handle)
        if not ptr:
            k.GlobalFree(handle)
            raise ctypes.WinError(ctypes.get_last_error(), "GlobalLock failed")
        try:
            ctypes.memmove(ptr, data, len(data))
        finally:
            k.GlobalUnlock(handle)
        if not u.SetClipboardData(CF_UNICODETEXT, handle):
            k.GlobalFree(handle)
            raise ctypes.WinError(ctypes.get_last_error(), "SetClipboardData failed")
        # On success the system owns the memory; do not free it.
    finally:
        u.CloseClipboard()


def get_foreground_window() -> int:
    """HWND of the foreground window, or 0."""
    u, _ = _api()
    return int(u.GetForegroundWindow() or 0)


def restore_and_paste(hwnd: int, settle: float = 0.06) -> None:
    """Re-focus ``hwnd`` and send Ctrl+V (used when ``auto_paste`` is on)."""
    u, _ = _api()
    if hwnd and u.IsWindow(hwnd):
        if u.IsIconic(hwnd):
            u.ShowWindow(hwnd, SW_RESTORE)
        u.SetForegroundWindow(hwnd)
        if settle:
            time.sleep(settle)
    u.keybd_event(VK_CONTROL, 0, 0, None)
    u.keybd_event(VK_V, 0, 0, None)
    u.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, None)
    u.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, None)


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def cursor_workarea() -> tuple[int, int, int, int] | None:
    """Work area (left, top, right, bottom) of the monitor under the cursor.

    Returns None when the information is unavailable so the palette can fall
    back to Tk's primary-screen geometry.
    """
    u, _ = _api()
    point = wintypes.POINT()
    if not u.GetCursorPos(ctypes.byref(point)):
        return None
    monitor = u.MonitorFromPoint(point, 2)  # MONITOR_DEFAULTTONEAREST
    if not monitor:
        return None
    info = _MONITORINFO()
    info.cbSize = ctypes.sizeof(_MONITORINFO)
    if not u.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return None
    work = info.rcWork
    return int(work.left), int(work.top), int(work.right), int(work.bottom)
