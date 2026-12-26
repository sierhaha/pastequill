from __future__ import annotations

import sys

import pytest

from pastequill import autostart


def test_command_uses_pythonw_when_present(tmp_path):
    exe = tmp_path / "python.exe"
    exe.write_bytes(b"")
    (tmp_path / "pythonw.exe").write_bytes(b"")
    command = autostart.autostart_command(str(exe))
    assert command == f'"{tmp_path / "pythonw.exe"}" -m pastequill run'


def test_command_falls_back_to_given_interpreter(tmp_path):
    exe = tmp_path / "python.exe"
    command = autostart.autostart_command(str(exe))
    assert command == f'"{exe}" -m pastequill run'


def test_registry_api_reports_platform_limitations():
    if sys.platform != "win32":
        with pytest.raises(OSError, match="Windows registry"):
            autostart.status()
    else:
        assert autostart.RUN_KEY == r"Software\Microsoft\Windows\CurrentVersion\Run"
        assert autostart.VALUE_NAME == "PasteQuill"
