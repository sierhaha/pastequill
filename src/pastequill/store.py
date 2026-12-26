"""SQLite-backed clipboard history.

Core rules
----------
* Identical content is stored once. Copying it again bumps it to the top
  (``created_at`` is updated and ``copies`` is incremented).
* Ordering is pinned first, then most recently seen.
* Pinned clips are never pruned or deleted by ``clear``.
* Search is a case-insensitive (ASCII) substring match where every
  whitespace-separated token must match. This is deliberate: SQLite's FTS5
  tokenizer does not segment Chinese, and histories are small enough that
  ``instr`` scans are effectively instant for thousands of clips.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS clips (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    content    TEXT    NOT NULL,
    sha256     TEXT    NOT NULL UNIQUE,
    created_at TEXT    NOT NULL,
    copies     INTEGER NOT NULL DEFAULT 1,
    pinned     INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_clips_created ON clips(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_clips_pinned ON clips(pinned, created_at DESC);
"""


def utc_now() -> str:
    """Current UTC time in a lexicographically sortable ISO-8601 form."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _digest(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8", "surrogatepass")).hexdigest()


@dataclass(frozen=True)
class Clip:
    id: int
    content: str
    created_at: str
    copies: int
    pinned: bool

    @property
    def chars(self) -> int:
        return len(self.content)


class ClipStore:
    """A small SQLite store; safe to share between the daemon and CLI processes."""

    def __init__(
        self,
        path: str | Path,
        *,
        max_items: int = 2000,
        retention_days: int = 90,
    ):
        self.path = Path(path)
        self.max_items = int(max_items)
        self.retention_days = int(retention_days)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path), timeout=10.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=10000")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    # -- helpers ---------------------------------------------------------
    @staticmethod
    def _row_to_clip(row: sqlite3.Row) -> Clip:
        return Clip(
            id=row["id"],
            content=row["content"],
            created_at=row["created_at"],
            copies=row["copies"],
            pinned=bool(row["pinned"]),
        )

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "ClipStore":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # -- writes ----------------------------------------------------------
    def add(self, content: str, *, now: str | None = None) -> tuple[Clip, bool]:
        """Save ``content`` and return ``(clip, created)``.

        ``created`` is True for a brand-new clip, False when existing content
        was bumped to the top. ``now`` (an ISO-8601 UTC string) is injectable
        for tests.
        """
        if not isinstance(content, str) or content == "":
            raise ValueError("content must be a non-empty string")
        ts = now or utc_now()
        digest = _digest(content)
        with self._conn:
            row = self._conn.execute("SELECT id FROM clips WHERE sha256 = ?", (digest,)).fetchone()
            if row is not None:
                self._conn.execute(
                    "UPDATE clips SET created_at = ?, copies = copies + 1 WHERE id = ?",
                    (ts, row["id"]),
                )
                clip_id = int(row["id"])
                created = False
            else:
                cur = self._conn.execute(
                    "INSERT INTO clips (content, sha256, created_at) VALUES (?, ?, ?)",
                    (content, digest, ts),
                )
                clip_id = int(cur.lastrowid)
                created = True
        self._prune(reference=parse_ts(ts))
        clip = self.get(clip_id)
        assert clip is not None
        return clip, created

    def _prune(self, reference: datetime) -> list[int]:
        """Apply max_items / retention_days to unpinned clips only."""
        removed: list[int] = []
        with self._conn:
            if self.max_items > 0:
                pinned = self._conn.execute("SELECT COUNT(*) FROM clips WHERE pinned = 1").fetchone()[0]
                # Always keep at least the newest unpinned clip: the clip that was
                # just added or bumped must never be deleted by its own add() call,
                # even when pinned clips already fill the budget.
                keep_unpinned = max(1, self.max_items - int(pinned))
                rows = self._conn.execute(
                    "SELECT id FROM clips WHERE pinned = 0 ORDER BY created_at DESC, id DESC LIMIT -1 OFFSET ?",
                    (keep_unpinned,),
                ).fetchall()
                for row in rows:
                    removed.append(int(row["id"]))
            if self.retention_days > 0:
                cutoff = (reference - timedelta(days=self.retention_days)).strftime(
                    "%Y-%m-%dT%H:%M:%S.%f"
                )[:-3] + "Z"
                rows = self._conn.execute(
                    "SELECT id FROM clips WHERE pinned = 0 AND created_at < ?", (cutoff,)
                ).fetchall()
                for row in rows:
                    if int(row["id"]) not in removed:
                        removed.append(int(row["id"]))
            if removed:
                marks = ",".join("?" for _ in removed)
                self._conn.execute(f"DELETE FROM clips WHERE id IN ({marks})", removed)
        return removed

    def prune(self, now: str | None = None) -> list[int]:
        """Public pruning hook; returns ids removed."""
        return self._prune(reference=parse_ts(now) if now else datetime.now(timezone.utc))

    def pin(self, clip_id: int, pinned: bool = True) -> bool:
        with self._conn:
            cur = self._conn.execute("UPDATE clips SET pinned = ? WHERE id = ?", (1 if pinned else 0, clip_id))
        return cur.rowcount > 0

    def delete(self, clip_id: int) -> bool:
        with self._conn:
            cur = self._conn.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
        return cur.rowcount > 0

    def clear(self, keep_pinned: bool = True) -> int:
        with self._conn:
            if keep_pinned:
                cur = self._conn.execute("DELETE FROM clips WHERE pinned = 0")
            else:
                cur = self._conn.execute("DELETE FROM clips")
        return int(cur.rowcount)

    # -- reads -----------------------------------------------------------
    def get(self, clip_id: int) -> Clip | None:
        row = self._conn.execute(
            "SELECT id, content, created_at, copies, pinned FROM clips WHERE id = ?", (clip_id,)
        ).fetchone()
        return self._row_to_clip(row) if row is not None else None

    def list(self, limit: int = 20, offset: int = 0, *, pinned_only: bool = False) -> list[Clip]:
        return self.search("", limit=limit, offset=offset, pinned_only=pinned_only)

    def search(
        self,
        query: str = "",
        limit: int = 20,
        offset: int = 0,
        *,
        pinned_only: bool = False,
    ) -> list[Clip]:
        if limit <= 0:
            return []
        limit = min(int(limit), 1000)
        offset = max(0, int(offset))
        clauses: list[str] = []
        params: list[object] = []
        if pinned_only:
            clauses.append("pinned = 1")
        for token in (query or "").split():
            clauses.append("instr(lower(content), lower(?)) > 0")
            params.append(token)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        sql = (
            "SELECT id, content, created_at, copies, pinned FROM clips"
            + where
            + " ORDER BY pinned DESC, created_at DESC, id DESC LIMIT ? OFFSET ?"
        )
        params.extend([limit, offset])
        rows = self._conn.execute(sql, params).fetchall()
        return [self._row_to_clip(row) for row in rows]

    def count(self, query: str = "", *, pinned_only: bool = False) -> int:
        clauses: list[str] = []
        params: list[object] = []
        if pinned_only:
            clauses.append("pinned = 1")
        for token in (query or "").split():
            clauses.append("instr(lower(content), lower(?)) > 0")
            params.append(token)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return int(self._conn.execute("SELECT COUNT(*) FROM clips" + where, params).fetchone()[0])

    def stats(self) -> dict[str, object]:
        row = self._conn.execute(
            "SELECT COUNT(*) AS total,"
            " COALESCE(SUM(pinned), 0) AS pinned,"
            " COALESCE(SUM(LENGTH(content)), 0) AS chars,"
            " MIN(created_at) AS oldest,"
            " MAX(created_at) AS newest"
            " FROM clips"
        ).fetchone()
        return {
            "total": int(row["total"]),
            "pinned": int(row["pinned"]),
            "chars": int(row["chars"]),
            "oldest": row["oldest"],
            "newest": row["newest"],
            "db_bytes": self.path.stat().st_size if self.path.exists() else 0,
        }
