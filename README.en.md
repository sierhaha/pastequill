<p align="center">
  <a href="https://sierhaha.github.io/pastequill/">
    <img src="docs/assets/readme-banner.en.png" alt="PasteQuill — Copy it once. Find it forever." width="100%">
  </a>
</p>

<p align="center">
  <strong>English</strong> · <a href="README.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/sierhaha/pastequill/actions/workflows/ci.yml"><img src="https://github.com/sierhaha/pastequill/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/sierhaha/pastequill/releases/latest"><img src="https://img.shields.io/badge/release-v0.2.0-FF8A5C?style=flat-square&logo=github&logoColor=white" alt="Release v0.2.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-6EA8FE?style=flat-square" alt="License: MIT"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/dependencies-0-2EA44F?style=flat-square" alt="Zero runtime dependencies"></a>
  <a href="#platform-and-limitations-v010"><img src="https://img.shields.io/badge/platform-Windows-0078D4?style=flat-square&logo=windows&logoColor=white" alt="Platform: Windows"></a>
</p>

<h3 align="center">Local clipboard history, shared by you and your AI.</h3>

<p align="center">
  One shortcut finds the text you copied; a stdio MCP server lets your assistant read it too.<br>
  Windows 10 / 11 · Python 3.10+ · SQLite · zero third-party dependencies · fully offline
</p>

<p align="center">
  <a href="https://sierhaha.github.io/pastequill/"><strong>Website</strong></a>
  &nbsp;·&nbsp; <a href="#quick-start"><strong>Quick start</strong></a>
  &nbsp;·&nbsp; <a href="#features"><strong>Features</strong></a>
  &nbsp;·&nbsp; <a href="#command-line"><strong>CLI reference</strong></a>
</p>

**PasteQuill remembers the text you copy in the background.** Press `Win + Alt + V` to open a search palette, type a few keywords, and bring back an old clip. It also ships a stdio-only [MCP](https://modelcontextprotocol.io/) server so your local AI coding assistant can search and read that history.

No account, no cloud, no telemetry, no paid "pro" tier.

<p align="center">
  <img src="docs/screenshot.png" alt="The PasteQuill search palette: a search field on top, clipboard history below, and a pinned first entry marked with a star." width="860">
  <br>
  <sub>A real screenshot: the palette opened with <code>Win + Alt + V</code>. Pinned clips carry a <code>★</code>; the footer lists the available keys.</sub>
</p>

## Why PasteQuill

Copy and paste is one of the most frequent actions on a computer, yet the clipboard barely remembers anything. Windows' built-in `Win + V` has an entry point but a fixed list of entries, and AI coding tools cannot read it. PasteQuill exposes one local history through two interfaces:

- **For you:** a keyboard-first palette that opens instantly.
- **For AI assistants:** an MCP server with `search_clips`, `list_recent`, `get_clip` and `copy_clip`.

It is deliberately small: the Python standard library and SQLite, with no daemon framework, Electron or remote dependency. Small is easier to read, easier to test, and therefore easier to maintain for a long time.

## Features

| ⚡ Opens on a hotkey, closes on Enter | 🧠 Your AI assistant can read it too |
| :--- | :--- |
| Press `Win + Alt + V` by default to open the palette. Type to filter, pick with `↑` / `↓`, and press `Enter` or double-click to put the full text back on the clipboard and close it. Then `Ctrl + V` in your editor. | A zero-dependency stdio MCP server with `search_clips`, `list_recent`, `get_clip` and `copy_clip`. It reads and writes the same SQLite database directly, so it works even when `run` is not active. |
| **🔍 Search built for everyday text** | **🔒 Local-first, small enough to trust** |
| Space-separated terms are AND-ed; matching is case-insensitive. Chinese text, commands, stack traces and URLs all work with predictable, literal substring matching. | Zero third-party runtime dependencies: Python standard library + SQLite only. No network code, telemetry or auto-update. Text only, clipboard exclusion flags respected, pinned clips never pruned. |

A few more details:

- **Automatic capture and deduplication**: clips are deduplicated by a SHA-256 of their content with a copy counter; old clips are pruned by `max_items` and `retention_days`.
- **Complete local management**: pin, delete, clear and inspect statistics. One daemon per data directory, and `pastequill stop` asks it to exit gracefully.
- **Per-user log-in autostart**: `pastequill autostart enable` writes an `HKCU\...\Run` value; no administrator rights needed.
- **One-command self-check**: `pastequill doctor` verifies Python, Tk, the data directory, config, database, clipboard and hotkey.
- **Optional auto-paste**: off by default. When enabled, choosing a clip tries to refocus the previous window and send `Ctrl + V`.

## Install

Requirements: Windows 10/11 and Python 3.10+ (verified on 3.12). From source, no administrator rights needed:

```powershell
git clone https://github.com/sierhaha/pastequill.git
cd pastequill
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
```

If PowerShell refuses to activate the virtual environment, call its executables directly. If you activate it with `.\.venv\Scripts\Activate.ps1`, you can type `pastequill` directly. The examples below assume `pastequill` is on your PATH; otherwise use `.\.venv\Scripts\pastequill.exe` or `python -m pastequill`.

> PasteQuill is not on PyPI yet; install it from source, or grab the `v0.2.0` wheel or source archive from [Releases](https://github.com/sierhaha/pastequill/releases/latest). For development and tests see [CONTRIBUTING.md](CONTRIBUTING.md).

## Quick start

```powershell
pastequill doctor      # check Python, config, Tk, clipboard and hotkey
pastequill run         # start clipboard watching in the foreground
```

1. Copy a couple of pieces of text: a command, an error message, a sentence.
2. Press **`Win + Alt + V`**. The palette appears on the display under the mouse pointer.
3. Type keywords (all terms must appear), pick an entry with `↑` / `↓`, then press `Enter` or double-click. The full text is back on the clipboard and the palette closes.
4. `Ctrl + V` in your editor.

Press `Ctrl + C` in the terminal running `run`, or run `pastequill stop` from another terminal, to stop the daemon gracefully.

To start it in the background when you log in:

```powershell
pastequill autostart enable
pastequill status
```

### Keys inside the palette

| Key | Action |
| --- | --- |
| typing | filter; results refresh after a ~90 ms pause |
| `↑` / `↓` | move the selection (wraps around) |
| `PageUp` / `PageDown` | move five rows at a time |
| `Home` / `End` | first / last entry |
| `Enter` | copy the selected full text to the clipboard and close |
| double-click | same as `Enter` |
| click / wheel | select the clicked row / move one row up or down |
| `×` in the search box | clear the filter and show every clip again |
| `Esc` | close |

Pinned entries come first and carry a `★`. The palette is a small window; it does not add another taskbar button.

### Optional auto-paste

Off by default. If you set `auto_paste` to `true` and restart the daemon, choosing an entry also tries to refocus the window that was active before the palette opened and sends `Ctrl + V`. Compatibility varies with terminals, input methods and remote desktop; if it misbehaves, keep `auto_paste` set to `false`.

## Command line

```
pastequill [--version] <command> [options]
```

| Command | Purpose |
| --- | --- |
| `run` | Start clipboard watching (Windows daemon; refuses to start if one is already running for this data directory) |
| `palette` | Open the search palette once without starting the daemon |
| `list [-n N] [--offset N] [--pinned] [--json]` | List history (default 20, newest first) |
| `search QUERY... [-n N] [--json]` | Keyword search; all terms must appear |
| `get ID [--json]` | Print the full text of one clip |
| `copy ID` | Put one clip back on the clipboard (Windows) |
| `add TEXT...` / `add --stdin` | Add a text clip manually |
| `pin ID [--off]` | Pin or unpin |
| `rm ID` | Delete one clip |
| `clear [--all] [--yes]` | Clear history; keeps pinned clips unless `--all`; non-interactive use needs `--yes` |
| `stats [--json]` | Totals, pinned count, characters, time span and database size |
| `config` | Print effective configuration and paths as JSON |
| `mcp` | Run the MCP server on stdio |
| `status` | Exit 0 if the daemon is running, 1 otherwise |
| `stop` | Ask the daemon to stop gracefully (waits up to 3 s) |
| `autostart [status\|enable\|disable]` | Inspect or change log-in autostart |
| `doctor [--json]` | Environment and health checks |

Exit codes: `0` success; `1` ordinary failure (e.g. `status` not running, `doctor` unhealthy); `2` configuration error (with the reason printed); `130` interrupted.

Examples:

```powershell
pastequill list -n 10
pastequill search docker deploy
pastequill get 42
pastequill copy 42
pastequill pin 42
pastequill pin 42 --off
pastequill add "text to keep for later"
Get-Content .\notes.txt -Raw | pastequill add --stdin
pastequill clear --yes          # unpinned clips only
pastequill clear --all --yes    # everything, including pinned clips
```

> The CLI uses the real clipboard by default, replacing what you copied. For experiments use `PASTEQUILL_HOME` pointing at a temporary directory and `add` / `list`.

## Configuration

The config file lives at `%LOCALAPPDATA%\PasteQuill\config.json`. Create it by hand if needed; every field is optional and defaults apply when omitted. **Unknown keys are rejected** so a typo cannot silently disable a setting. `pastequill config` prints the paths and effective settings.

```json
{
  "max_items": 2000,
  "retention_days": 90,
  "max_chars": 200000,
  "poll_interval_ms": 250,
  "hotkey": "win+alt+v",
  "ignore_patterns": [],
  "auto_paste": false,
  "palette_limit": 50
}
```

| Key | Default | Meaning |
| --- | --- | --- |
| `max_items` | `2000` | Maximum history size (`0`–`10000000`). `0` disables pruning by count. Pinned clips count toward the budget but are never pruned; the newest unpinned clip is always kept. |
| `retention_days` | `90` | Days to keep unpinned clips (`0`–`36500`). `0` disables pruning by age. |
| `max_chars` | `200000` | Longer single clips are skipped (`1`–`100000000`). |
| `poll_interval_ms` | `250` | Clipboard sequence-number polling interval in ms (`50`–`60000`). |
| `hotkey` | `"win+alt+v"` | Global palette hotkey: at least one modifier (`ctrl`, `alt`, `shift`, `win`) plus a key, e.g. `"win+alt+v"` or `"ctrl+shift+v"` (case-insensitive). Set to `""` to disable the palette; capture continues. |
| `ignore_patterns` | `[]` | Python regular expressions. A clip matching any of them anywhere is skipped. |
| `auto_paste` | `false` | Enable auto-paste as described above. |
| `palette_limit` | `50` | Maximum search results shown in the palette (`1`–`200`). |

Restart the daemon after editing the file (`pastequill stop`, then `pastequill run`). `pastequill doctor` verifies that the configuration is valid.

A sensitive-text example:

```json
{
  "ignore_patterns": [
    "(?i)password",
    "(?i)passwd",
    "BEGIN (RSA|OPENSSH|EC) PRIVATE KEY",
    "(?i)\\b(api[_-]?key|secret|token)\\s*[:=]"
  ]
}
```

Patterns are a safety net, not a guarantee. The reliable signal is the exclusion flag set by the clipboard writer (which PasteQuill honours), plus not copying secrets you do not want kept.

### Where data lives

Default data directory: `%LOCALAPPDATA%\PasteQuill`.

| File | Content |
| --- | --- |
| `config.json` | Optional user configuration |
| `clips.db` | History, an unencrypted SQLite database protected by your Windows account |
| `daemon.pid` | PID of the running daemon (removed on clean exit) |

Set `PASTEQUILL_HOME` to relocate the whole directory (portable setups, tests, separate histories). On non-Windows systems the default is `$XDG_DATA_HOME/pastequill` or `~/.local/share/pastequill`.

## MCP server for AI assistants

`pastequill mcp` is a stdio-only MCP server (JSON-RPC 2.0, one message per line). It does not need the daemon; it reads and writes the same SQLite database, so an assistant can search history even when `run` is not active.

Add it to your MCP client (generic `mcpServers` form; exact location depends on the client):

```json
{
  "mcpServers": {
    "pastequill": {
      "command": "pastequill",
      "args": ["mcp"]
    }
  }
}
```

If the client cannot find `pastequill`, use the absolute path to `pastequill.exe`, or the absolute path of the Python interpreter where PasteQuill is installed with `"args": ["-m", "pastequill", "mcp"]`. If the daemon uses a custom `PASTEQUILL_HOME`, set the same variable in the server's environment.

Tools (payloads are returned as text in `content[0].text`):

| Tool | Arguments | Result / behaviour |
| --- | --- | --- |
| `search_clips` | `query` (optional; empty means recent), `limit` (1–50, default 10), `pinned_only` (default `false`) | `{count, clips: [...]}`; each clip has `id`, `preview` (up to 200 chars), `chars`, `pinned`, `copies`, `created_at` |
| `list_recent` | `limit`, `pinned_only` | Same shape, pinned first, then newest |
| `get_clip` | `id` (positive integer) | Full `content` and metadata |
| `copy_clip` | `id` | Writes the clip to the Windows clipboard; returns `{copied: true, id, chars}` |

The initialize instructions tell the assistant to call `copy_clip` only when the user explicitly asks to put a clip back on the clipboard; the other tools are read-only. `copy_clip` returns `isError: true` on non-Windows. Treat this server as a local tool with potentially sensitive data and require user consent before write actions in custom clients.

The MCP server itself makes no network calls; it communicates only over the stdio pipe with your client.

## Privacy and security

- **Local only.** No telemetry, auto-update, crash reporting or network code.
- **Exclusion flags are honoured.** Content marked by its writer as excluded from clipboard history/monitoring (for example by password managers) is not stored.
- **Text only.** Images, files, HTML and other formats are not captured. Text is stored verbatim in SQLite.
- **History is not encrypted.** It is protected by your Windows account and disk permissions. On shared machines, shorten `retention_days`, add `ignore_patterns`, or run `clear`. Never commit `clips.db` or `config.json`.
- **MCP can read full history.** Connected clients and AI assistants see tool results; only connect clients you trust and remember they may send results to their own model service.
- **Retention runs when new clips are written.** If you copy nothing for a while, old rows stay until the next `add`.

Report security issues privately as described in [SECURITY.md](SECURITY.md); please do not open a public issue with exploit details.

## Platform and limitations (v0.2.0)

- **Windows 10/11 is the primary platform.** Clipboard monitoring/writing, the global hotkey, palette, `copy` and `autostart` use Windows APIs.
- On Linux/macOS without a desktop, storage, search, CLI history and MCP logic run and are tested on CI; clipboard tests are skipped. Platform bug reports are welcome.
- **Text clipboard only** (`CF_UNICODETEXT`); no images, files or rich text.
- **Literal substring search**, AND across whitespace-separated terms; no fuzzy matching, regex or pinyin. It is quick enough for thousands of clips.
- **One instance per data directory.** A stale PID file is reported by `doctor` and taken over by the next `run`.
- **No tray icon yet.** The daemon runs without a window; stop it with `pastequill stop` or keep `run` in a terminal.
- The default hotkey `Win + Alt + V` may be taken by another app. If `run` warns that the hotkey is unavailable, change `hotkey`; run `pastequill doctor` when the palette does not open.
- No auto-update or installer yet; install from source. The version is `0.2.0` (Alpha). Before `1.0`, interfaces and configuration may change incompatibly, always noted in [CHANGELOG](CHANGELOG.md).

## Built to be maintained

- **Tiny dependency and attack surface:** zero third-party runtime dependencies; Python standard library and SQLite only.
- **One data file plus explicit CLI:** `list`, `get`, `config` and `doctor` let you inspect and recover data without the GUI.
- **Simple schema, isolated tests:** every test runs in a temporary directory via `PASTEQUILL_HOME`.
- **CI:** GitHub Actions runs tests on Windows and Linux, Python 3.10–3.13, and verifies sdist/wheel builds.
- **Changelog and versioning:** [Keep a Changelog](https://keepachangelog.com/); security fixes are recorded.
- **Honest scope:** a small, focused tool, not a platform. Planned work is listed below instead of being promised vaguely.

## Roadmap and contributions

Roughly in priority order; discuss or claim an item in an Issue:

- Better real-device coverage (Windows versions, input methods, multiple monitors).
- Optional database encryption via Windows DPAPI or SQLCipher (currently plain SQLite).
- Search improvements: optional case-sensitive/regex search, pinyin initials, predictable defaults.
- Import/export and clearing by date range.
- UI localization (the palette is Simplified Chinese right now) and fuller English docs.
- Tray icon and a quick "pause recording" toggle.
- Non-text clipboard formats are out of scope for the core: they significantly complicate storage and privacy.

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting. A small, clear PR, a good reproduction, or an accurate Issue are equally valuable for long-term maintenance.

## Development and tests

```powershell
git clone https://github.com/sierhaha/pastequill.git
cd pastequill
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
```

Unit tests need no Windows desktop and never touch your clipboard or real data directory; they use a temporary `PASTEQUILL_HOME`. Tests marked `live` **do read/write the real clipboard, create windows and register a hotkey**, so they are skipped by default. Enable them explicitly:

```powershell
$env:PASTEQUILL_LIVE = "1"
.\.venv\Scripts\python.exe -m pytest -m live
Remove-Item Env:\PASTEQUILL_LIVE
```

Stop any running PasteQuill daemon and save your clipboard before running live tests. CI runs offline tests only.

Module map:

| Module | Responsibility |
| --- | --- |
| `config.py` | Data directory, defaults, loading and validation |
| `store.py` | SQLite storage, search, pinning, pruning, statistics |
| `winclip.py` | `ctypes` wrappers for Windows clipboard APIs (DPI awareness, monitor work area) |
| `hotkey.py` | Global hotkey parsing and registration |
| `watcher.py` | Poll loop, `WatcherCore`, daemon lifecycle and stop requests |
| `palette.py` | Tk search palette |
| `mcp_server.py` | MCP protocol and the four tools, standard library only |
| `autostart.py` | Per-user log-in autostart (registry `Run` key) |
| `cli.py` | Command-line entry point |
| `tests/` | Unit and `live` tests |

## License

[MIT](LICENSE) © 2026 sierhaha

---

<p align="center">
  <sub>Built for people who copy and paste every day — and for their AI.<br>
  <a href="https://sierhaha.github.io/pastequill/">Website</a> ·
  <a href="https://github.com/sierhaha/pastequill/issues">Issues</a> ·
  <a href="https://github.com/sierhaha/pastequill/pulls">Pull requests</a> ·
  <a href="CHANGELOG.md">Changelog</a><br>
  Issues and PRs are welcome in Chinese or English.
  </sub>
</p>
