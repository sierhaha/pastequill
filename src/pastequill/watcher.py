"""Clipboard watcher core plus the Windows background daemon entry point."""

from __future__ import annotations

import ctypes
import os
import queue
import re
import signal
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .config import Config, db_path, ensure_home, load_config, pid_path
from .store import Clip, ClipStore

POLL_UNIT_SECONDS = 0.02


@dataclass(frozen=True)
class ConsiderResult:
    """Outcome of feeding one clipboard text into the watcher."""

    clip: Clip | None
    created: bool = False
    reason: str = "saved"  # saved | none | empty | too_long | ignored


class WatcherCore:
    """Decides what enters the history; no Win32 or Tk imports needed."""

    def __init__(self, store: ClipStore, config: Config):
        self.store = store
        self.config = config
        self.skipped: dict[str, int] = {"none": 0, "empty": 0, "too_long": 0, "ignored": 0}
        self._patterns = [re.compile(p) for p in config.ignore_patterns]

    def consider(self, content: str | None) -> ConsiderResult:
        if content is None:
            self.skipped["none"] += 1
            return ConsiderResult(None, reason="none")
        if not content.strip():
            self.skipped["empty"] += 1
            return ConsiderResult(None, reason="empty")
        if len(content) > self.config.max_chars:
            self.skipped["too_long"] += 1
            return ConsiderResult(None, reason="too_long")
        for pattern in self._patterns:
            if pattern.search(content):
                self.skipped["ignored"] += 1
                return ConsiderResult(None, reason="ignored")
        clip, created = self.store.add(content)
        return ConsiderResult(clip, created=created, reason="saved")


# --------------------------------------------------------------------------
# Process / PID helpers. Kept free of Win32-only imports at module import time
# so `pastequill status` and the tests work on every platform.
# --------------------------------------------------------------------------


def read_pid(path: Path) -> int | None:
    try:
        raw = Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    try:
        pid = int(raw)
    except ValueError:
        return None
    return pid if pid > 0 else None


def process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        kernel32.GetExitCodeProcess.restype = ctypes.c_int
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_uint32()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def daemon_status(home: Path | None = None) -> tuple[bool, int | None]:
    """(running, pid) for the daemon belonging to ``home``."""
    path = pid_path(home)
    pid = read_pid(path)
    if pid is not None and process_alive(pid):
        return True, pid
    return False, None


def stop_daemon(home: Path | None = None, timeout: float = 3.0) -> tuple[bool, str]:
    """Terminate a running daemon. Returns (stopped, human readable message)."""
    path = pid_path(home)
    pid = read_pid(path)
    if pid is None:
        return False, "PasteQuill is not running (no PID file)."
    if not process_alive(pid):
        try:
            path.unlink()
        except OSError:
            pass
        return False, "PasteQuill is not running (removed a stale PID file)."
    # On Windows os.kill(SIGTERM) is TerminateProcess, not a catchable signal:
    # the daemon would die abruptly (exit code 15) and never run its cleanup.
    # Ask it to stop via a per-PID request file that its Tk pump polls instead.
    request_path = path.parent / f"stop-{pid}.request"
    if sys.platform == "win32":
        try:
            request_path.write_text(str(os.getpid()), encoding="utf-8")
        except OSError:
            os.kill(pid, signal.SIGTERM)
    else:
        os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not process_alive(pid):
            for artifact in (path, request_path):
                try:
                    artifact.unlink()
                except OSError:
                    pass
            return True, f"Stopped PasteQuill (pid {pid})."
        time.sleep(0.05)
    if sys.platform == "win32":
        try:
            request_path.unlink()
        except OSError:
            pass
    return False, f"PasteQuill (pid {pid}) did not stop within {timeout:.0f}s."


# --------------------------------------------------------------------------
# Windows daemon: Tk on the main thread, watching on a worker thread.
# --------------------------------------------------------------------------


def _eprint(message: str) -> None:
    stream = sys.stderr
    if stream is None:  # pythonw has no console
        return
    try:
        print(message, file=stream, flush=True)
    except Exception:
        pass


class ClipboardDaemon:
    """Long-running watcher that owns the tray-less background process.

    Threading model:
      * main thread  - owns Tk (hidden root + palette windows); only it pumps
                       UI work posted on ``self._ui_queue``;
      * worker thread - polls the clipboard sequence number and global hotkey,
                       writes to SQLite, and posts "open palette" requests.
    SQLite is therefore only opened in the main thread (palette) and in the
    worker thread (watcher), each with its own connection; WAL + busy_timeout
    handle the occasional overlap.
    """

    def __init__(self, home: Path | None = None, config: Config | None = None):
        self.home = Path(home) if home is not None else ensure_home()
        self.config = config or load_config(self.home)
        self.db_file = db_path(self.home)
        self.pid_file = pid_path(self.home)
        self._ui_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._stop = threading.Event()
        self._worker_thread: threading.Thread | None = None
        self._palette = None
        self._root = None
        self._stop_file: Path | None = None
        self._exit_code = 0

    # -- lifecycle ---------------------------------------------------------

    def run(self) -> int:
        if sys.platform != "win32":
            raise RuntimeError("`pastequill run` is currently supported on Windows only")
        # Snapshot the clipboard sequence number before any startup work, so a
        # copy made while Tk and the worker thread are still starting up is
        # never mistaken for the initial baseline and silently dropped.
        from . import winclip

        winclip.enable_dpi_awareness()
        try:
            initial_seq: int | None = winclip.sequence_number()
        except Exception:
            initial_seq = None
        self._claim_pid_file()
        try:
            import tkinter as tk

            from .palette import Palette

            root = tk.Tk()
            root.withdraw()
            self._root = root
            root.after(60, self._pump_ui)
            self._worker_thread = threading.Thread(
                target=self._worker, args=(initial_seq,), name="pastequill-watcher", daemon=True
            )
            self._worker_thread.start()
            for signame in ("SIGINT", "SIGTERM"):
                sig = getattr(signal, signame, None)
                if sig is not None:
                    try:
                        signal.signal(sig, lambda *_: self.request_stop())
                    except (ValueError, OSError):
                        pass
            _eprint(f"PasteQuill is watching the clipboard. Hotkey: {self.config.hotkey}. Press Ctrl+C to stop.")
            root.mainloop()
            return self._exit_code
        finally:
            self._stop.set()
            if self._worker_thread is not None:
                self._worker_thread.join(timeout=2.0)
            self._release_pid_file()
            self._release_stop_file()

    def request_stop(self) -> None:
        self._stop.set()
        root = self._root
        if root is not None:
            try:
                root.after(0, root.destroy)
            except Exception:
                pass

    def _claim_pid_file(self) -> None:
        running, pid = daemon_status(self.home)
        if running:
            raise RuntimeError(f"PasteQuill is already running (pid {pid}).")
        self.pid_file.parent.mkdir(parents=True, exist_ok=True)
        request_path = self.pid_file.parent / f"stop-{os.getpid()}.request"
        try:
            request_path.unlink()  # stale request from a crashed process with a recycled pid
        except OSError:
            pass
        self._stop_file = request_path
        self.pid_file.write_text(str(os.getpid()), encoding="utf-8")

    def _release_pid_file(self) -> None:
        try:
            if read_pid(self.pid_file) == os.getpid():
                self.pid_file.unlink()
        except OSError:
            pass

    def _release_stop_file(self) -> None:
        if self._stop_file is not None:
            try:
                self._stop_file.unlink()
            except OSError:
                pass

    # -- main (Tk) thread --------------------------------------------------

    def _pump_ui(self) -> None:
        if self._stop_file is not None:
            try:
                if self._stop_file.exists():
                    self.request_stop()
            except OSError:
                pass
        try:
            while True:
                kind, payload = self._ui_queue.get_nowait()
                if kind == "open_palette":
                    self._open_palette()
                elif kind == "log":
                    _eprint(str(payload))
                elif kind == "fatal":
                    self._exit_code = 1
                    self.request_stop()
        except queue.Empty:
            pass
        if self._root is not None and not self._stop.is_set():
            try:
                self._root.after(60, self._pump_ui)
            except Exception:
                pass

    def _open_palette(self) -> None:
        if self._stop.is_set() or self._root is None:
            return
        if self._palette is not None:
            self._palette.refocus()
            return
        try:
            from .palette import Palette

            self._palette = Palette(
                self._root, self.db_file, self.config, on_close=self._palette_closed
            )
        except Exception as exc:  # pragma: no cover - UI failure should not kill watching
            self._palette = None
            _eprint(f"PasteQuill: could not open the search palette: {exc}")

    def _palette_closed(self) -> None:
        self._palette = None

    # -- worker thread -----------------------------------------------------

    def _worker(self, initial_seq: int | None = None) -> None:
        from . import winclip
        from .hotkey import HotkeyListener

        store: ClipStore | None = None
        try:
            store = ClipStore(
                self.db_file,
                max_items=self.config.max_items,
                retention_days=self.config.retention_days,
            )
            core = WatcherCore(store, self.config)
        except Exception as exc:
            # A broken database or invalid regex must not leave a daemon that
            # looks healthy but silently records nothing. Report it, stop the
            # Tk loop and exit non-zero so supervisors and `status` notice.
            if store is not None:
                store.close()
            _eprint(f"PasteQuill: could not open the clipboard history at {self.db_file}: {exc}")
            self._ui_queue.put(("fatal", str(exc)))
            return
        hotkey: HotkeyListener | None = None
        spec = (self.config.hotkey or "").strip()
        if spec:
            try:
                hotkey = HotkeyListener(spec)
                hotkey.register()
            except Exception as exc:
                hotkey = None
                _eprint(f"PasteQuill: hotkey {spec!r} is unavailable ({exc}); clipboard history still works.")
        try:
            interval = max(self.config.poll_interval_ms, 50) / 1000.0
            last_seq = initial_seq
            if last_seq is None:
                try:
                    last_seq = winclip.sequence_number()
                except Exception as exc:
                    _eprint(f"PasteQuill: could not read the clipboard sequence number: {exc}")
                    last_seq = None
            next_check = time.monotonic() + interval
            while not self._stop.is_set():
                if hotkey is not None:
                    try:
                        if hotkey.poll():
                            self._ui_queue.put(("open_palette", None))
                    except Exception as exc:
                        _eprint(f"PasteQuill: hotkey polling failed: {exc}")
                now = time.monotonic()
                if now >= next_check:
                    next_check = now + interval
                    try:
                        current = winclip.sequence_number()
                        if last_seq is None:
                            last_seq = current
                        elif current != last_seq:
                            last_seq = current
                            if not winclip.clipboard_excluded():
                                text = winclip.get_text()
                                if text is not None:
                                    core.consider(text)
                    except Exception as exc:
                        _eprint(f"PasteQuill: clipboard read failed: {exc}")
                self._stop.wait(POLL_UNIT_SECONDS)
        finally:
            if hotkey is not None:
                try:
                    hotkey.unregister()
                except Exception:
                    pass
            store.close()
