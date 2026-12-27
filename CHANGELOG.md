# Changelog

All notable changes to PasteQuill are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).
While the project is in `0.x`, minor releases may contain breaking changes;
they will always be described below.

## [Unreleased]

### Planned

- See the roadmap in [README.md](README.md#路线图与欢迎的贡献).

## [0.2.0] - 2026-12-27

### Added

- **Redrawn search palette**: a Canvas-rendered layout with a warm ink and
  amber theme, seven visible rows, source badges (`★` for pinned clips, `TXT`
  for plain text), richer one-line previews, highlighted search hits, an empty
  state, a scrollbar and footer key caps.
- **Mouse support in the palette**: click a row to select it, double-click to
  copy, use the wheel to move one row at a time, and click `×` in the search
  box to clear the filter.
- **Theme tokens**: colours, radii, spacing and font families now live in
  `pastequill.theme`, separate from the palette's drawing and event code.

### Changed

- The palette window is taller (820 × 560 at 100% zoom), keeps its warm
  rounded corners on frameless windows through a native window region, and
  still scales for the monitor DPI.
- The project website's interactive demo, search card, README screenshots,
  banner images and Open Graph card were refreshed to match the new palette.
- Live GUI tests now share one Tk root per module and also cover row clicks,
  wheel scrolling, clearing a filter, scrolling more clips than fit, and
  `PageUp` / `PageDown`.

### Fixed

- `PageUp` / `PageDown` remain bound to five-row moves after the palette
  rewrite; `Home` / `End` and wrap-around arrow navigation are unchanged.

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

[Unreleased]: https://github.com/sierhaha/pastequill/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/sierhaha/pastequill/releases/tag/v0.2.0
[0.1.0]: https://github.com/sierhaha/pastequill/releases/tag/v0.1.0
