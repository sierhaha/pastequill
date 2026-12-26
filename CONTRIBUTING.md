# Contributing to PasteQuill

Thanks for considering a contribution! PasteQuill is meant to stay small,
local and maintainable. Issues and pull requests are welcome in Chinese or
English.

## Before you start

- Search existing [issues](https://github.com/sierhaha/pastequill/issues) and
  pull requests first.
- For a bug, open a bug report with what you did, what you expected, what
  happened, and the output of `pastequill doctor --json` plus the Python and
  Windows versions. If the report needs privacy, remove clipboard contents and
  paths first.
- For a feature, open a feature request or a
  [discussion](https://github.com/sierhaha/pastequill/discussions) before
  writing a large patch. The roadmap in the README lists current priorities.
- Security problems must **not** be reported in public issues; follow
  [SECURITY.md](SECURITY.md).
- By participating you agree to follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Development setup

Python 3.10+ is required. Windows 10/11 is needed to exercise clipboard, GUI
and hotkey features.

```powershell
git clone https://github.com/sierhaha/pastequill.git
cd pastequill
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
```

Unit tests are offline and use temporary data directories through
`PASTEQUILL_HOME`. They never touch your real history. Tests marked `live`
use the real clipboard, create Tk windows, register a hotkey and start a
daemon; they are opt-in because they are disruptive:

```powershell
$env:PASTEQUILL_LIVE = "1"
.\.venv\Scripts\python.exe -m pytest -m live
Remove-Item Env:\PASTEQUILL_LIVE
```

Close a running PasteQuill daemon and save your clipboard before running live
tests. Also try your change by hand when it affects the palette, daemon,
hotkey or Windows clipboard; describe what you checked in the PR.

## Coding guidelines

- Runtime code must use only the Python standard library. New runtime
  dependencies need a clear justification and prior agreement in an issue.
  `pytest` is the only development dependency.
- Keep modules small and focused; see the module map in the README. Use
  `from __future__ import annotations`, type hints and clear docstrings.
- User-facing messages for configuration errors should be actionable
  (`ConfigError`), and the CLI exits with code 2 on configuration errors.
- Do not print to stdout from the daemon or MCP server except protocol output
  on stdout for MCP; diagnostics go to stderr.
- Never write clipboard contents, paths or secrets into logs or tests.
- Prefer the existing style over a large reformat. Keep diffs reviewable.

## Adding a change

1. Create a topic branch from `main`.
2. Add or update tests for the behaviour you change. For bug fixes, add a
   test that fails before the fix.
3. Update documentation when behaviour changes:
   - `README.md` (Chinese, primary) and `README.en.md`;
   - `CHANGELOG.md` under `## [Unreleased]`;
   - help strings or examples when you add or change a CLI command.
4. Run the offline test suite at minimum; run relevant packaging checks
   (`python -m build`) if you touch `pyproject.toml` or package data.
5. Open a pull request using the template. Link the related issue and explain
   what changed and why, plus what you tested. Screenshots help for palette or
   other visible changes.

Small, focused pull requests are easier to review and safer to maintain than
large mixed ones. It is fine to open a draft PR early to ask for direction.

## Commit and release notes

- Use short, descriptive commit subjects (for example
  `fix: keep the newest unpinned clip when pins fill the budget`).
- Keep one logical change per commit where practical.
- Do not bump the version in a pull request. Maintainers update the version,
  changelog links, tag and GitHub Release when releasing.
- `0.x` releases may include breaking changes, always listed in the changelog;
  avoid breaking user data or CLI compatibility without discussion.

## License

By contributing you agree that your work is licensed under the MIT License, as
is the rest of the project.
