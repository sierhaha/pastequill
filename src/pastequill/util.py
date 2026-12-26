"""Small formatting helpers shared by the CLI and the palette."""

from __future__ import annotations

from datetime import datetime, timezone


def parse_ts(ts: str) -> datetime:
    """Parse an ISO-8601 UTC timestamp as written by the store."""
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def preview(content: str, max_chars: int = 88) -> str:
    """One-line preview: collapse whitespace and truncate with an ellipsis."""
    text = " ".join(content.split())
    if not text:
        return "(whitespace)"
    if len(text) > max_chars:
        return text[: max(0, max_chars - 1)] + "\u2026"
    return text


def local_time(ts: str, fmt: str = "%m-%d %H:%M") -> str:
    """Format a stored UTC timestamp in the local timezone."""
    try:
        return parse_ts(ts).astimezone().strftime(fmt)
    except ValueError:
        return ts


def relative_time(ts: str, now: datetime | None = None) -> str:
    """Short human-friendly age such as ``just now``, ``5m``, ``3h``, ``2d``.

    Falls back to a local date for anything older than a week.
    """
    try:
        moment = parse_ts(ts)
    except ValueError:
        return ts
    now = now or datetime.now(timezone.utc)
    delta = now - moment
    seconds = delta.total_seconds()
    if seconds < 0:
        return local_time(ts, "%Y-%m-%d")
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    if seconds < 86400:
        return f"{int(seconds // 3600)}h"
    if seconds < 7 * 86400:
        return f"{int(seconds // 86400)}d"
    return local_time(ts, "%m-%d")
