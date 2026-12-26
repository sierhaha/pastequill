"""Start PasteQuill with the current user's Windows session (HKCU Run key).

No administrator rights are needed and nothing is copied outside the current
Python environment: the Run entry simply launches ``pythonw -m pastequill run``.
"""

from __future__ import annotations

import sys
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "PasteQuill"


def autostart_command(python_executable: str | None = None) -> str:
    """Command line stored in the registry (uses pythonw.exe when present)."""
    exe = Path(python_executable or sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else exe
    return f'"{launcher}" -m pastequill run'


def _winreg():
    if sys.platform != "win32":
        raise OSError("autostart uses the Windows registry and is only available on Windows")
    import winreg

    return winreg


def enable() -> str:
    """Add the Run entry; returns the command that was stored."""
    winreg = _winreg()
    command = autostart_command()
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command)
    return command


def disable() -> bool:
    """Remove the Run entry. Returns True if an entry was removed."""
    winreg = _winreg()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, VALUE_NAME)
    except FileNotFoundError:
        return False
    return True


def status() -> str | None:
    """Return the stored command, or None when autostart is not enabled."""
    winreg = _winreg()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE) as key:
            value, _kind = winreg.QueryValueEx(key, VALUE_NAME)
    except FileNotFoundError:
        return None
    return str(value)
