"""Command line interface for PasteQuill."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .config import (
    Config,
    ConfigError,
    config_path,
    data_home,
    db_path,
    ensure_home,
    load_config,
)
from .store import Clip, ClipStore
from .util import local_time, preview

EXAMPLES = """\
examples:
  pastequill run                 watch the clipboard and enable the hotkey (Windows)
  pastequill list -n 10          show the ten most recent clips
  pastequill search docker api   clips containing both "docker" and "api"
  pastequill get 12              print the full text of clip 12
  pastequill copy 12             put clip 12 back on the clipboard
  pastequill add "hello"         save a clip without touching the clipboard
  pastequill mcp                 speak MCP over stdio for AI agents"""


def _open_store(cfg: Config) -> ClipStore:
    return ClipStore(db_path(), max_items=cfg.max_items, retention_days=cfg.retention_days)


def _clip_to_dict(clip: Clip, *, full: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": clip.id,
        "preview": preview(clip.content, 200),
        "chars": clip.chars,
        "pinned": clip.pinned,
        "copies": clip.copies,
        "created_at": clip.created_at,
    }
    if full:
        data = {"id": clip.id, "content": clip.content, **{k: v for k, v in data.items() if k not in ("id", "preview")}}
    return data


def _print_clips(clips: list[Clip], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps([_clip_to_dict(c) for c in clips], ensure_ascii=False, indent=2))
        return
    if not clips:
        print("No clips found.")
        return
    print(f"{'ID':>5}  {'TIME':<16}  {'PIN':<3}  {'CHARS':>7}  PREVIEW")
    for clip in clips:
        pin = "yes" if clip.pinned else ""
        when = local_time(clip.created_at, "%Y-%m-%d %H:%M")
        print(f"{clip.id:>5}  {when:<16}  {pin:<3}  {clip.chars:>7}  {preview(clip.content, 70)}")


def _human_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


# -- commands ---------------------------------------------------------------


def cmd_run(_args: argparse.Namespace) -> int:
    if sys.platform != "win32":
        print("pastequill run is currently supported on Windows only.", file=sys.stderr)
        return 1
    from .watcher import ClipboardDaemon

    daemon = ClipboardDaemon(config=load_config())
    try:
        return daemon.run()
    except RuntimeError as exc:
        print(f"pastequill: {exc}", file=sys.stderr)
        return 1


def cmd_palette(_args: argparse.Namespace) -> int:
    if sys.platform != "win32":
        print("pastequill palette is currently supported on Windows only.", file=sys.stderr)
        return 1
    import tkinter as tk

    from .palette import Palette
    from .winclip import enable_dpi_awareness

    enable_dpi_awareness()
    cfg = load_config()
    root = tk.Tk()
    root.withdraw()

    def _quit() -> None:
        try:
            # With auto_paste the palette schedules Ctrl+V 90 ms after closing,
            # so keep the Tk root alive long enough for that callback to fire.
            root.after(250 if cfg.auto_paste else 20, root.destroy)
        except Exception:
            pass

    Palette(root, db_path(), cfg, on_close=_quit)
    root.mainloop()
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    cfg = load_config()
    with _open_store(cfg) as store:
        clips = store.list(limit=args.limit, offset=args.offset, pinned_only=args.pinned)
    _print_clips(clips, as_json=args.json)
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    cfg = load_config()
    query = " ".join(args.query)
    with _open_store(cfg) as store:
        clips = store.search(query, limit=args.limit)
    _print_clips(clips, as_json=args.json)
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    cfg = load_config()
    with _open_store(cfg) as store:
        clip = store.get(args.id)
    if clip is None:
        print(f"Clip {args.id} not found.", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(_clip_to_dict(clip, full=True), ensure_ascii=False, indent=2))
    else:
        sys.stdout.write(clip.content)
        if not clip.content.endswith("\n"):
            sys.stdout.write("\n")
        sys.stdout.flush()
    return 0


def cmd_copy(args: argparse.Namespace) -> int:
    if sys.platform != "win32":
        print("pastequill copy needs the Windows clipboard (unsupported platform).", file=sys.stderr)
        return 1
    cfg = load_config()
    with _open_store(cfg) as store:
        clip = store.get(args.id)
    if clip is None:
        print(f"Clip {args.id} not found.", file=sys.stderr)
        return 1
    from . import winclip

    try:
        winclip.set_text(clip.content)
    except Exception as exc:
        print(f"pastequill: could not write to the clipboard: {exc}", file=sys.stderr)
        return 1
    print(f"Copied clip {clip.id} to the clipboard ({clip.chars} chars).")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    cfg = load_config()
    if args.stdin and args.text:
        print("pastequill: use either TEXT or --stdin, not both.", file=sys.stderr)
        return 1
    if args.stdin:
        content = sys.stdin.read()
    else:
        content = " ".join(args.text)
    if content == "":
        print("pastequill: nothing to add (pass TEXT or pipe text into --stdin).", file=sys.stderr)
        return 1
    if not content.strip():
        print("pastequill: refusing to add whitespace-only text.", file=sys.stderr)
        return 1
    if len(content) > cfg.max_chars:
        print(f"pastequill: text is {len(content)} chars, above max_chars={cfg.max_chars}.", file=sys.stderr)
        return 1
    with _open_store(cfg) as store:
        clip, created = store.add(content)
    if created:
        print(f"Saved clip {clip.id} ({clip.chars} chars).")
    else:
        print(f"Clip {clip.id} already existed; bumped to the top (copies: {clip.copies}).")
    return 0


def cmd_pin(args: argparse.Namespace) -> int:
    cfg = load_config()
    pinned = not args.off
    with _open_store(cfg) as store:
        ok = store.pin(args.id, pinned)
    if not ok:
        print(f"Clip {args.id} not found.", file=sys.stderr)
        return 1
    print(f"{'Pinned' if pinned else 'Unpinned'} clip {args.id}.")
    return 0


def cmd_rm(args: argparse.Namespace) -> int:
    cfg = load_config()
    with _open_store(cfg) as store:
        ok = store.delete(args.id)
    if not ok:
        print(f"Clip {args.id} not found.", file=sys.stderr)
        return 1
    print(f"Deleted clip {args.id}.")
    return 0


def cmd_clear(args: argparse.Namespace) -> int:
    cfg = load_config()
    with _open_store(cfg) as store:
        stats = store.stats()
        targets = int(stats["total"]) if args.all else int(stats["total"]) - int(stats["pinned"])
        if targets <= 0:
            print("Nothing to delete.")
            return 0
        if not args.yes:
            scope = "all clips including pinned ones" if args.all else "all unpinned clips (pinned clips are kept)"
            if not sys.stdin.isatty():
                print(f"pastequill: refusing to clear {scope} without --yes.", file=sys.stderr)
                return 1
            try:
                answer = input(f"Delete {targets} clip(s): {scope}? [y/N] ").strip().lower()
            except EOFError:
                answer = ""
            if answer not in ("y", "yes"):
                print("Aborted.")
                return 0
        removed = store.clear(keep_pinned=not args.all)
    print(f"Deleted {removed} clip(s).")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    cfg = load_config()
    with _open_store(cfg) as store:
        stats = store.stats()
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return 0
    oldest = local_time(str(stats["oldest"]), "%Y-%m-%d %H:%M") if stats["oldest"] else "-"
    newest = local_time(str(stats["newest"]), "%Y-%m-%d %H:%M") if stats["newest"] else "-"
    print(f"Clips        : {stats['total']} ({stats['pinned']} pinned)")
    print(f"Characters   : {stats['chars']}")
    print(f"Oldest       : {oldest}")
    print(f"Newest       : {newest}")
    print(f"Database size: {_human_bytes(int(stats['db_bytes']))}")
    print(f"Data dir     : {data_home()}")
    return 0


def cmd_config(_args: argparse.Namespace) -> int:
    cfg = load_config()
    home = data_home()
    payload = {
        "config": cfg.to_dict(),
        "paths": {
            "home": str(home),
            "config": str(config_path(home)),
            "database": str(db_path(home)),
        },
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_mcp(_args: argparse.Namespace) -> int:
    from .mcp_server import run_stdio

    cfg = load_config()
    run_stdio(lambda: _open_store(cfg))
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    from .watcher import daemon_status

    running, pid = daemon_status()
    if running:
        print(f"PasteQuill is running (pid {pid}).")
        return 0
    print("PasteQuill is not running.")
    return 1


def cmd_stop(_args: argparse.Namespace) -> int:
    from .watcher import stop_daemon

    stopped, message = stop_daemon()
    print(message)
    return 0 if stopped else 1


def cmd_autostart(args: argparse.Namespace) -> int:
    from . import autostart

    try:
        if args.action == "enable":
            command = autostart.enable()
            print(f"Autostart enabled: {command}")
        elif args.action == "disable":
            removed = autostart.disable()
            print("Autostart disabled." if removed else "Autostart was not enabled.")
        else:
            stored = autostart.status()
            if stored:
                print(f"Autostart is enabled: {stored}")
            else:
                print("Autostart is not enabled.")
    except OSError as exc:
        print(f"pastequill: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str, *, warning: bool = False) -> None:
        checks.append({"name": name, "ok": bool(ok), "warning": bool(warning), "detail": detail})

    add("python", sys.version_info >= (3, 10), sys.version.split()[0])
    is_windows = sys.platform == "win32"
    if is_windows:
        add("platform", True, "Windows")
    else:
        add("platform", True, f"watcher and palette are Windows-only; current platform: {sys.platform}", warning=True)

    home_ok = True
    try:
        home = ensure_home()
        add("data directory", True, str(home))
    except Exception as exc:
        home_ok = False
        add("data directory", False, str(exc))

    cfg: Config | None = None
    try:
        cfg = load_config()
        exists = config_path().exists()
        add("config", True, f"loaded {config_path()}" if exists else "built-in defaults (no config.json)")
    except ConfigError as exc:
        add("config", False, str(exc))

    if cfg is not None and home_ok:
        try:
            with _open_store(cfg) as store:
                stats = store.stats()
            add("database", True, f"{db_path()} ({stats['total']} clips, {stats['pinned']} pinned)")
        except Exception as exc:
            add("database", False, str(exc))
    else:
        add("database", False, "skipped because the configuration or data directory is unusable")

    try:
        import tkinter

        add("tkinter", True, f"Tk {tkinter.TkVersion}")
    except Exception as exc:
        add("tkinter", is_windows, f"not available: {exc}", warning=not is_windows)

    if is_windows:
        try:
            from . import winclip

            text = winclip.get_text()
            add("clipboard", True, f"readable ({len(text)} chars)" if text is not None else "readable (no text on the clipboard)")
        except Exception as exc:
            add("clipboard", False, str(exc))
    else:
        add("clipboard", True, f"not available on {sys.platform}", warning=True)

    if cfg is not None:
        spec = cfg.hotkey.strip()
        if not spec:
            add("hotkey", True, "disabled (hotkey is empty)")
        else:
            try:
                from .hotkey import parse_hotkey

                parse_hotkey(spec)
                add("hotkey", True, spec)
            except ValueError as exc:
                add("hotkey", False, str(exc))

    from .watcher import daemon_status

    running, pid = daemon_status()
    add("daemon", True, f"running (pid {pid})" if running else "not running")

    ok = all(item["ok"] for item in checks)
    if args.json:
        print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    else:
        print(f"PasteQuill {__version__} - environment check")
        for item in checks:
            mark = "warn" if item["warning"] and item["ok"] else ("ok" if item["ok"] else "FAIL")
            print(f"  [{mark:>4}] {item['name']}: {item['detail']}")
        print("Result: " + ("OK" if ok else "issues found"))
    return 0 if ok else 1


# -- parser -----------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pastequill",
        description="PasteQuill - local, private clipboard history for Windows with a search palette, CLI and MCP server.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"pastequill {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    p = sub.add_parser("run", help="watch the clipboard and enable the search hotkey (Windows)")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("palette", help="open the search palette once without the watcher (Windows)")
    p.set_defaults(func=cmd_palette)

    p = sub.add_parser("list", help="list recent clips, newest first")
    p.add_argument("-n", "--limit", type=int, default=20, help="how many clips to show (default 20)")
    p.add_argument("--offset", type=int, default=0, help="skip this many clips (default 0)")
    p.add_argument("--pinned", action="store_true", help="only pinned clips")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("search", help="search clips; all keywords must match")
    p.add_argument("query", nargs="+", help="keywords (quoted for phrases with spaces)")
    p.add_argument("-n", "--limit", type=int, default=20, help="how many clips to show (default 20)")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("get", help="print the full text of one clip")
    p.add_argument("id", type=int, help="clip id")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("copy", help="put a stored clip back on the clipboard (Windows)")
    p.add_argument("id", type=int, help="clip id")
    p.set_defaults(func=cmd_copy)

    p = sub.add_parser("add", help="save text to the history without using the clipboard")
    p.add_argument("text", nargs="*", help="text to save (joined with spaces)")
    p.add_argument("--stdin", action="store_true", help="read the text from standard input instead")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("pin", help="pin (or unpin) a clip to the top and protect it from pruning")
    p.add_argument("id", type=int, help="clip id")
    p.add_argument("--off", action="store_true", help="unpin instead")
    p.set_defaults(func=cmd_pin)

    p = sub.add_parser("rm", help="delete one clip")
    p.add_argument("id", type=int, help="clip id")
    p.set_defaults(func=cmd_rm)

    p = sub.add_parser("clear", help="delete clips (pinned clips are kept unless --all)")
    p.add_argument("--all", action="store_true", help="also delete pinned clips")
    p.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    p.set_defaults(func=cmd_clear)

    p = sub.add_parser("stats", help="show history statistics")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("config", help="show the effective configuration and paths")
    p.set_defaults(func=cmd_config)

    p = sub.add_parser("mcp", help="run the MCP server on stdio for AI agents")
    p.set_defaults(func=cmd_mcp)

    p = sub.add_parser("status", help="report whether the watcher is running (exit 0 if running)")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("stop", help="stop a running watcher")
    p.set_defaults(func=cmd_stop)

    p = sub.add_parser("autostart", help="start the watcher automatically at Windows login")
    p.add_argument("action", nargs="?", choices=("status", "enable", "disable"), default="status")
    p.set_defaults(func=cmd_autostart)

    p = sub.add_parser("doctor", help="check the environment and configuration")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=cmd_doctor)

    return parser


def _configure_cli_streams() -> None:
    """Make piped output UTF-8 so redirects/pipes do not mojibake on Windows.

    Real consoles are left untouched: Python already talks to them through the
    wide-character console API. Only redirected streams (not a TTY) switch.
    """
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream is None:
            continue
        try:
            if not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv: Sequence[str] | None = None) -> int:
    _configure_cli_streams()
    parser = build_parser()
    args = parser.parse_args(argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 0
    try:
        return int(func(args) or 0)
    except ConfigError as exc:
        print(f"pastequill: configuration error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
