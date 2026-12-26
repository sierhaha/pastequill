"""Global hotkey registration on Windows.

``RegisterHotKey(NULL, ...)`` associates a hotkey with the calling thread; its
``WM_HOTKEY`` messages land in that thread's message queue. The watcher worker
thread therefore registers the hotkey and pumps its own queue with
``PeekMessageW``. No window is needed.
"""

from __future__ import annotations

import ctypes
import re
import sys
from ctypes import wintypes

IS_WINDOWS = sys.platform == "win32"

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

MODIFIER_NAMES = {
    "ctrl": MOD_CONTROL,
    "control": MOD_CONTROL,
    "alt": MOD_ALT,
    "shift": MOD_SHIFT,
    "win": MOD_WIN,
    "windows": MOD_WIN,
}

# Named keys -> virtual-key code. Single letters/digits are handled separately.
NAMED_KEYS = {
    "space": 0x20,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "backspace": 0x08,
    "insert": 0x2D,
    "ins": 0x2D,
    "delete": 0x2E,
    "del": 0x2E,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pgup": 0x21,
    "pagedown": 0x22,
    "pgdn": 0x22,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "`": 0xC0,
    "-": 0xBD,
    "=": 0xBB,
    "\\": 0xDC,
    ";": 0xBA,
    "'": 0xDE,
    ",": 0xBC,
    ".": 0xBE,
    "/": 0xBF,
    "[": 0xDB,
    "]": 0xDD,
}

_WM_HOTKEY = 0x0312
_PM_REMOVE = 0x0001

_user32 = None


def _api():
    global _user32
    if _user32 is None:
        if not IS_WINDOWS:
            raise OSError("Global hotkeys are only available on Windows")
        u = ctypes.WinDLL("user32", use_last_error=True)
        u.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        u.RegisterHotKey.restype = wintypes.BOOL
        u.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        u.UnregisterHotKey.restype = wintypes.BOOL
        u.PeekMessageW.argtypes = [
            ctypes.POINTER(wintypes.MSG),
            wintypes.HWND,
            wintypes.UINT,
            wintypes.UINT,
            wintypes.UINT,
        ]
        u.PeekMessageW.restype = wintypes.BOOL
        _user32 = u
    return _user32


def parse_hotkey(spec: str) -> tuple[int, int]:
    """Convert ``"win+alt+v"`` into ``(modifier_mask, virtual_key)``.

    Raises ValueError for malformed specs. At least one modifier is required
    so a bare letter can never be registered globally by accident.
    """
    if not isinstance(spec, str):
        raise ValueError("hotkey must be a string")
    tokens = [part.strip().lower() for part in spec.split("+") if part.strip()]
    if len(tokens) < 2:
        raise ValueError("hotkey needs at least one modifier plus a key, e.g. 'win+alt+v'")
    *modifier_parts, key = tokens
    modifiers = 0
    for name in modifier_parts:
        if name not in MODIFIER_NAMES:
            raise ValueError(f"Unknown modifier {name!r} in hotkey {spec!r}")
        modifiers |= MODIFIER_NAMES[name]
    if key in NAMED_KEYS:
        vk = NAMED_KEYS[key]
    elif len(key) == 1 and key.isascii() and key.isalnum():
        vk = ord(key.upper())
    else:
        match = re.fullmatch(r"f([1-9]|1[0-9]|2[0-4])", key)
        if match:
            vk = 0x6F + int(match.group(1))  # F1 = 0x70
        else:
            raise ValueError(f"Unsupported key {key!r} in hotkey {spec!r}")
    return modifiers, vk


class HotkeyListener:
    """Register one global hotkey on the calling thread and poll its queue."""

    _next_id = 0xC100

    def __init__(self, spec: str, hotkey_id: int | None = None):
        self.spec = spec
        self.modifiers, self.vk = parse_hotkey(spec)
        if hotkey_id is None:
            HotkeyListener._next_id += 1
            hotkey_id = HotkeyListener._next_id
        self.id = int(hotkey_id)
        self._registered = False

    def register(self) -> None:
        u = _api()
        if not u.RegisterHotKey(None, self.id, self.modifiers | MOD_NOREPEAT, self.vk):
            err = ctypes.get_last_error()
            raise OSError(err, f"Could not register hotkey {self.spec!r}; it may be in use by another program")
        self._registered = True

    def unregister(self) -> None:
        if self._registered:
            try:
                _api().UnregisterHotKey(None, self.id)
            finally:
                self._registered = False

    def poll(self) -> bool:
        """Pump this thread's message queue; True if our hotkey fired."""
        u = _api()
        msg = wintypes.MSG()
        hit = False
        while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, _PM_REMOVE):
            if msg.message == _WM_HOTKEY and int(msg.wParam) == self.id:
                hit = True
        return hit
