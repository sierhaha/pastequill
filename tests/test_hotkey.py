from __future__ import annotations

import sys

import pytest

from pastequill.hotkey import (
    MOD_ALT,
    MOD_CONTROL,
    MOD_SHIFT,
    MOD_WIN,
    HotkeyListener,
    parse_hotkey,
)


@pytest.mark.parametrize(
    "spec, expected",
    [
        ("win+alt+v", (MOD_WIN | MOD_ALT, ord("V"))),
        ("Ctrl+Shift+F12", (MOD_CONTROL | MOD_SHIFT, 0x7B)),
        ("ctrl+space", (MOD_CONTROL, 0x20)),
        ("alt+1", (MOD_ALT, ord("1"))),
        ("win+shift+esc", (MOD_WIN | MOD_SHIFT, 0x1B)),
        ("  Win + Alt + V ", (MOD_WIN | MOD_ALT, ord("V"))),
        ("control+alt+delete", (MOD_CONTROL | MOD_ALT, 0x2E)),
        ("win+alt+f1", (MOD_WIN | MOD_ALT, 0x70)),
        ("win+alt+`", (MOD_WIN | MOD_ALT, 0xC0)),
        ("windows+shift+f24", (MOD_WIN | MOD_SHIFT, 0x87)),
    ],
)
def test_parse_valid_hotkeys(spec, expected):
    assert parse_hotkey(spec) == expected


@pytest.mark.parametrize(
    "spec",
    ["", "v", "ctrl+", "hyper+v", "ctrl+ab", "ctrl+f25", "ctrl+f0", "ctrl+ünïcode", "ctrl+;x", "ctrl+alt+", "+v"],
)
def test_parse_invalid_hotkeys(spec):
    with pytest.raises(ValueError):
        parse_hotkey(spec)


def test_non_string_spec_is_rejected():
    with pytest.raises(ValueError):
        parse_hotkey(None)  # type: ignore[arg-type]


def test_listener_ids_are_unique_and_stable():
    a = HotkeyListener("win+alt+v")
    b = HotkeyListener("win+alt+v")
    assert a.id != b.id
    assert a.spec == "win+alt+v"
    custom = HotkeyListener("ctrl+alt+k", hotkey_id=1234)
    assert custom.id == 1234


@pytest.mark.skipif(sys.platform != "win32", reason="RegisterHotKey is Windows-only")
def test_register_and_unregister_a_real_hotkey():
    listener = HotkeyListener("ctrl+alt+shift+f9")
    try:
        listener.register()
        assert listener.poll() is False  # nothing pressed
        assert listener._registered is True
        clash = HotkeyListener("ctrl+alt+shift+f9")
        with pytest.raises(OSError):
            clash.register()
    finally:
        listener.unregister()
    listener.unregister()  # idempotent


@pytest.mark.skipif(sys.platform == "win32", reason="Not applicable on Windows")
def test_register_raises_helpful_error_off_windows():
    listener = HotkeyListener("win+alt+v")
    with pytest.raises(OSError, match="Windows"):
        listener.register()
