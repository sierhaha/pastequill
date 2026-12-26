# Changelog

All notable changes to PasteQuill are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).
While the project is in `0.x`, minor releases may contain breaking changes;
they will always be described below.

## [Unreleased]

### Planned

- See the roadmap in [README.md](README.md#路线图与欢迎的贡献).

## [0.1.0] - 2026-12-27

First public release.

### Added

- **Clipboard history**: a background daemon stores copied text in a local
  SQLite database, deduplicated by SHA-256 with a copy counter.
- **Search palette**: a Tkinter panel summoned with a global hotkey (default
  `Win + Alt + V`), with instant keyword filtering, keyboard navigation,
  pinning markers and a dark theme. The palette is DPI-aware and opens on the
  display containing the mouse pointer.
- **Privacy defaults**: clipboard exclusion flags (for example from password
  managers) are honoured; only text is captured; `ignore_patterns` regexes can
  reject sensitive text; nothing leaves the machine.
- **Retention**: configurable limits by item count and age. Pinned clips are
  never pruned; count and age are enforced when a new clip is written.
- **CLI**: `run`, `palette`, `list`, `search`, `get`, `copy`, `add`, `pin`,
  `rm`, `clear`, `stats`, `config`, `mcp`, `status`, `stop`, `autostart` and
  `doctor`, with JSON output where useful.
- **MCP server**: `pastequill mcp`, a stdlib-only stdio server exposing
  `search_clips`, `list_recent`, `get_clip` and `copy_clip` to AI assistants.
- **Daemon lifecycle**: single instance per data directory, graceful stop by
  request file (not hard termination), and per-user log-in autostart via the
  registry `Run` key.
- **Tests and CI**: offline unit tests plus opt-in `live` tests that exercise
  the real clipboard, Tk palette, global hotkey and daemon; GitHub Actions runs
  offline tests on Windows and Linux for Python 3.10–3.13 and verifies builds.

### Known limitations

- Text clipboard only; no images or files.
- Windows is the only platform where capture, palette, hotkeys and clipboard
  write-back work.
- History is stored unencrypted in SQLite.
- No tray icon, installer or auto-update.
- The palette UI is in Simplified Chinese.

[Unreleased]: https://github.com/sierhaha/pastequill/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/sierhaha/pastequill/releases/tag/v0.1.0
