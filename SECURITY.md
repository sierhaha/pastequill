# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |
| < 0.1 | Not applicable |

PasteQuill is maintained by a small team on a best-effort basis. There is no
bug bounty and no guaranteed response time, but security reports are taken
seriously.

## Reporting a vulnerability

**Please do not open a public issue for a vulnerability.**

Use GitHub's private vulnerability reporting:

1. Go to the [Security tab](https://github.com/sierhaha/pastequill/security).
2. Click **Report a vulnerability** and fill in the advisory form.

This creates a private thread visible only to you and the maintainers. If the
private form is unavailable for any reason, open a minimal issue that asks for
a private channel without including any vulnerability details, exploit code or
affected user data.

Helpful reports include:

- affected version (`pastequill --version`) and Windows version;
- configuration relevant to the issue (with secrets removed);
- a concise description of impact and a minimal reproduction;
- whether the issue is in the CLI, watcher daemon, Tk palette, MCP server or
  Windows clipboard/registry integration;
- any suggested fix.

Never include real secrets or clipboard contents of other people.

## What to expect

- We aim to acknowledge a report within 7 days.
- We will work with you to understand and reproduce the issue, then agree on a
  fix and disclosure timeline. Please allow at least 90 days or until a fixed
  release is published, whichever comes first, unless a different timeline is
  agreed in the advisory.
- With your permission we credit you in the release notes and advisory. Let us
  know if you prefer to stay anonymous.
- Please keep the details confidential until users have had a reasonable
  opportunity to update.

## Scope and threat model

PasteQuill runs with your user privileges and reads your clipboard. Its
intended privacy properties are described in the README: text-only capture,
honouring clipboard exclusion flags, no network access and local storage.
Historically interesting issue classes include:

- capturing text that a writer marked as excluded;
- writing clipboard contents, paths or secrets to logs or unintended outputs;
- local file handling problems in the SQLite store, build scripts or config;
- MCP server behaviour that reads or writes beyond the documented tools, or
  output that could be mistaken for protocol messages;
- privilege or persistence issues in the autostart registry value.

Known design limitations are **not** vulnerabilities by themselves:

- `clips.db` is unencrypted and readable by anyone who can access your Windows
  account or disk;
- any local process running as you can generally read or modify the database;
- MCP clients and the AI services behind them can see tool results they
  request; connect only clients you trust;
- `copy_clip` can overwrite the clipboard when an MCP client calls it. The
  server instructs assistants to do so only on explicit user request; a
  malicious local client already has the same clipboard access as the user.

If you are unsure whether something is in scope, report it privately anyway.

## Hardening advice for users

- Keep Windows and Python updated.
- Protect your account with a strong password and device encryption.
- Reduce `retention_days`, add `ignore_patterns` for secret formats you handle,
  or run `pastequill clear --all --yes` on shared machines.
- Only connect MCP clients you trust.
