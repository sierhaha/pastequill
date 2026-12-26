"""PasteQuill MCP server: JSON-RPC 2.0 over stdio, standard library only.

Clients such as DeepSeek Harness, Claude Desktop, Cursor, or any other MCP
host can launch ``pastequill mcp`` and let an agent search the local clipboard
history. stdout carries protocol messages only; diagnostics go to stderr.
"""

from __future__ import annotations

import json
from typing import Any, Callable, TextIO

from . import __version__
from .store import Clip, ClipStore
from .util import preview

SERVER_NAME = "pastequill"
DEFAULT_PROTOCOL_VERSION = "2025-06-18"
SUPPORTED_PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
_MAX_LIMIT = 50

TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_clips",
        "title": "Search clipboard history",
        "description": (
            "Search the local clipboard history recorded by PasteQuill. Every whitespace-separated "
            "query token must appear in a clip (case-insensitive), so it works for English phrases "
            "and Chinese substrings alike. Omit 'query' to list the most recent clips. Returns "
            "short previews; call get_clip with an id to read the full text."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Keywords to look for; empty lists recent clips."},
                "limit": {"type": "integer", "minimum": 1, "maximum": _MAX_LIMIT, "default": 10},
                "pinned_only": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "list_recent",
        "title": "List recent clipboard clips",
        "description": (
            "List recently copied clips from the local PasteQuill clipboard history, newest first "
            "(pinned clips first). Returns short previews; call get_clip with an id for the full text."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "minimum": 1, "maximum": _MAX_LIMIT, "default": 10},
                "pinned_only": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "get_clip",
        "title": "Read one clipboard clip",
        "description": (
            "Return the full text and metadata of one clip from the local PasteQuill clipboard history."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "integer", "minimum": 1}},
            "required": ["id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "copy_clip",
        "title": "Copy a clip to the system clipboard",
        "description": (
            "Put the full text of one stored clip back onto the Windows clipboard so the user can "
            "paste it. Use this only when the user explicitly asks to copy or reuse a clip."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "integer", "minimum": 1}},
            "required": ["id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "openWorldHint": False},
    },
]


class _RpcError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class PasteQuillMCPServer:
    """Transport-agnostic JSON-RPC handler so it can be unit-tested directly."""

    def __init__(
        self,
        store: ClipStore,
        *,
        version: str = __version__,
        clipboard_writer: Callable[[str], None] | None = None,
    ):
        self.store = store
        self.version = version
        self._clipboard_writer = clipboard_writer
        self._tool_handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
            "search_clips": self._tool_search,
            "list_recent": self._tool_list_recent,
            "get_clip": self._tool_get,
            "copy_clip": self._tool_copy,
        }

    # -- JSON-RPC plumbing -------------------------------------------------

    @staticmethod
    def _error(msg_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}

    def handle(self, message: Any) -> dict[str, Any] | list[dict[str, Any]] | None:
        if isinstance(message, list):
            if not message:
                return self._error(None, -32600, "Invalid Request")
            responses = [response for item in message if (response := self.handle(item)) is not None]
            return responses or None
        if not isinstance(message, dict):
            return self._error(None, -32600, "Invalid Request")
        is_request = "id" in message
        msg_id = message.get("id")
        method = message.get("method")
        params = message.get("params")
        if not isinstance(method, str):
            return self._error(msg_id, -32600, "Invalid Request") if is_request else None
        try:
            if method == "initialize":
                result = self._initialize(params if isinstance(params, dict) else {})
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                if not isinstance(params, dict):
                    raise _RpcError(-32602, "Invalid params")
                result = self._call_tool(params)
            elif method.startswith("notifications/"):
                return None
            else:
                if not is_request:
                    return None
                raise _RpcError(-32601, f"Method not found: {method}")
        except _RpcError as exc:
            return self._error(msg_id, exc.code, exc.message) if is_request else None
        except Exception as exc:  # keep the server alive on unexpected failures
            return self._error(msg_id, -32603, f"Internal error: {exc}") if is_request else None
        if not is_request:
            return None
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    def _initialize(self, params: dict[str, Any]) -> dict[str, Any]:
        requested = params.get("protocolVersion")
        protocol = requested if requested in SUPPORTED_PROTOCOL_VERSIONS else DEFAULT_PROTOCOL_VERSION
        return {
            "protocolVersion": protocol,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "title": "PasteQuill", "version": self.version},
            "instructions": (
                "PasteQuill stores text clips the user copies on their own Windows machine. "
                "Use search_clips or list_recent to find useful earlier copies, get_clip to read "
                "one in full, and copy_clip only when the user asks to put a clip back on the "
                "clipboard. History is local to this computer."
            ),
        }

    def _call_tool(self, params: dict[str, Any]) -> dict[str, Any]:
        name = params.get("name")
        arguments = params.get("arguments")
        if arguments is None:
            arguments = {}
        if not isinstance(name, str) or not isinstance(arguments, dict):
            raise _RpcError(-32602, "Invalid params")
        handler = self._tool_handlers.get(name)
        if handler is None:
            raise _RpcError(-32602, f"Unknown tool: {name}")
        try:
            payload = handler(arguments)
        except ValueError as exc:
            return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        return {
            "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
            "isError": False,
        }

    # -- tool implementations ---------------------------------------------

    @staticmethod
    def _summary(clip: Clip) -> dict[str, Any]:
        return {
            "id": clip.id,
            "preview": preview(clip.content, 200),
            "chars": clip.chars,
            "pinned": clip.pinned,
            "copies": clip.copies,
            "created_at": clip.created_at,
        }

    def _tool_search(self, args: dict[str, Any]) -> dict[str, Any]:
        query = args.get("query", "")
        if not isinstance(query, str):
            raise ValueError("'query' must be a string")
        limit = _int_arg(args, "limit", 10, 1, _MAX_LIMIT)
        pinned_only = args.get("pinned_only", False)
        if not isinstance(pinned_only, bool):
            raise ValueError("'pinned_only' must be a boolean")
        clips = self.store.search(query, limit=limit, pinned_only=pinned_only)
        return {"count": len(clips), "clips": [self._summary(c) for c in clips]}

    def _tool_list_recent(self, args: dict[str, Any]) -> dict[str, Any]:
        limit = _int_arg(args, "limit", 10, 1, _MAX_LIMIT)
        pinned_only = args.get("pinned_only", False)
        if not isinstance(pinned_only, bool):
            raise ValueError("'pinned_only' must be a boolean")
        clips = self.store.list(limit=limit, pinned_only=pinned_only)
        return {"count": len(clips), "clips": [self._summary(c) for c in clips]}

    def _tool_get(self, args: dict[str, Any]) -> dict[str, Any]:
        clip_id = _int_arg(args, "id", None, 1, None)
        clip = self.store.get(clip_id)
        if clip is None:
            raise ValueError(f"Clip {clip_id} not found")
        return {
            "id": clip.id,
            "content": clip.content,
            "chars": clip.chars,
            "pinned": clip.pinned,
            "copies": clip.copies,
            "created_at": clip.created_at,
        }

    def _tool_copy(self, args: dict[str, Any]) -> dict[str, Any]:
        clip_id = _int_arg(args, "id", None, 1, None)
        clip = self.store.get(clip_id)
        if clip is None:
            raise ValueError(f"Clip {clip_id} not found")
        try:
            if self._clipboard_writer is not None:
                self._clipboard_writer(clip.content)
            else:
                from . import winclip

                winclip.set_text(clip.content)
        except Exception as exc:
            raise ValueError(f"Could not write to the clipboard: {exc}") from exc
        return {"copied": True, "id": clip.id, "chars": clip.chars}

    # -- stdio transport ---------------------------------------------------

    def serve(self, stdin: TextIO, stdout: TextIO) -> None:
        for raw_line in stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                response: Any = self._error(None, -32700, "Parse error")
            else:
                response = self.handle(message)
            if response is not None:
                stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
                stdout.flush()


def _int_arg(args: dict[str, Any], key: str, default: int | None, minimum: int, maximum: int | None) -> int:
    value = args.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"'{key}' must be an integer")
    if value < minimum:
        raise ValueError(f"'{key}' must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"'{key}' must be <= {maximum}")
    return value


def run_stdio(store_factory: Callable[[], ClipStore]) -> None:
    """Entry point used by ``pastequill mcp``."""
    import sys

    for stream, kwargs in (
        (sys.stdin, {"encoding": "utf-8", "errors": "replace"}),
        (sys.stdout, {"encoding": "utf-8", "newline": "\n"}),
    ):
        try:
            stream.reconfigure(**kwargs)  # type: ignore[union-attr]
        except Exception:
            pass
    store = store_factory()
    try:
        PasteQuillMCPServer(store).serve(sys.stdin, sys.stdout)
    finally:
        store.close()
