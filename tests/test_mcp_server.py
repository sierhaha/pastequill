from __future__ import annotations

import io
import json
from datetime import datetime, timedelta, timezone

import pytest

from pastequill.mcp_server import (
    DEFAULT_PROTOCOL_VERSION,
    SERVER_NAME,
    SUPPORTED_PROTOCOL_VERSIONS,
    TOOLS,
    PasteQuillMCPServer,
)


@pytest.fixture
def server(store):
    return PasteQuillMCPServer(store, version="9.9.9")


def request(method, params=None, msg_id=1):
    msg = {"jsonrpc": "2.0", "id": msg_id, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def call(server, name, arguments=None):
    return server.handle(request("tools/call", {"name": name, "arguments": arguments or {}}, msg_id=7))


def payload(response):
    result = response["result"]
    assert result["isError"] is False, result
    assert len(result["content"]) == 1 and result["content"][0]["type"] == "text"
    return json.loads(result["content"][0]["text"])


def tool_error(response):
    result = response["result"]
    assert result["isError"] is True, result
    return result["content"][0]["text"]


def seed(store, content, *, second, pinned=False):
    moment = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=second)
    now = moment.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    clip, _ = store.add(content, now=now)
    if pinned:
        store.pin(clip.id)
    return clip


def test_initialize_negotiates_supported_protocol(server):
    for version in SUPPORTED_PROTOCOL_VERSIONS:
        result = server.handle(request("initialize", {"protocolVersion": version}))["result"]
        assert result["protocolVersion"] == version
    result = server.handle(request("initialize", {"protocolVersion": "2020-01-01"}))["result"]
    assert result["protocolVersion"] == DEFAULT_PROTOCOL_VERSION
    result = server.handle(request("initialize", {}))["result"]
    assert result["capabilities"] == {"tools": {}}
    assert result["serverInfo"] == {"name": SERVER_NAME, "title": "PasteQuill", "version": "9.9.9"}
    assert "search_clips" in result["instructions"]


def test_ping_and_notifications(server):
    assert server.handle(request("ping", msg_id="abc")) == {"jsonrpc": "2.0", "id": "abc", "result": {}}
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/whatever", "params": {}}) is None
    assert server.handle({"jsonrpc": "2.0", "method": "no/such/method"}) is None


def test_tools_list_contract(server):
    response = server.handle(request("tools/list"))
    tools = response["result"]["tools"]
    assert tools == TOOLS
    assert [t["name"] for t in tools] == ["search_clips", "list_recent", "get_clip", "copy_clip"]
    by_name = {t["name"]: t for t in tools}
    for tool in tools:
        assert tool["inputSchema"]["type"] == "object"
        assert tool["inputSchema"]["additionalProperties"] is False
        assert tool["annotations"]["openWorldHint"] is False
    assert by_name["search_clips"]["annotations"]["readOnlyHint"] is True
    assert by_name["list_recent"]["annotations"]["readOnlyHint"] is True
    assert by_name["get_clip"]["annotations"]["readOnlyHint"] is True
    assert by_name["copy_clip"]["annotations"]["readOnlyHint"] is False
    assert by_name["get_clip"]["inputSchema"]["required"] == ["id"]
    assert by_name["copy_clip"]["inputSchema"]["required"] == ["id"]
    assert by_name["search_clips"]["inputSchema"]["properties"]["limit"]["maximum"] == 50


def test_search_clips_and_previews(server, store):
    seed(store, "Docker Compose 部署 指南", second=1)
    seed(store, "docker run alpine", second=2)
    seed(store, "x" * 300, second=3)
    result = payload(call(server, "search_clips", {"query": "docker"}))
    assert result["count"] == 2
    assert [c["preview"] for c in result["clips"]] == ["docker run alpine", "Docker Compose 部署 指南"]
    assert all("content" not in c for c in result["clips"])
    assert set(result["clips"][0]) == {"id", "preview", "chars", "pinned", "copies", "created_at"}
    result = payload(call(server, "search_clips", {"query": "docker compose"}))
    assert result["count"] == 1 and "Compose" in result["clips"][0]["preview"]
    result = payload(call(server, "search_clips", {"query": "x" * 10}))
    preview = result["clips"][0]["preview"]
    assert len(preview) == 200 and preview.endswith("\u2026")


def test_search_clips_defaults_limit_and_pinned_filter(server, store):
    clips = [seed(store, f"item-{i:02d}", second=i) for i in range(1, 61)]
    store.pin(clips[0].id)
    result = payload(call(server, "search_clips", {}))
    assert result["count"] == 10
    assert result["clips"][0]["id"] == clips[0].id and result["clips"][0]["pinned"] is True
    result = payload(call(server, "search_clips", {"limit": 50}))
    assert result["count"] == 50
    result = payload(call(server, "search_clips", {"query": "item", "limit": 5, "pinned_only": True}))
    assert [c["id"] for c in result["clips"]] == [clips[0].id]
    result = payload(call(server, "search_clips", {"limit": 1}))
    assert len(result["clips"]) == 1


def test_list_recent_order_and_filter(server, store):
    a = seed(store, "a", second=1)
    b = seed(store, "b", second=2, pinned=True)
    c = seed(store, "c", second=3)
    result = payload(call(server, "list_recent", {}))
    assert [x["id"] for x in result["clips"]] == [b.id, c.id, a.id]
    result = payload(call(server, "list_recent", {"pinned_only": True, "limit": 5}))
    assert [x["id"] for x in result["clips"]] == [b.id]
    result = payload(call(server, "list_recent", {"limit": 1}))
    assert result["count"] == 1


def test_get_clip_returns_full_text(server, store):
    long_text = "完整内容\n第二行 " + "z" * 5000
    clip = seed(store, long_text, second=1, pinned=True)
    result = payload(call(server, "get_clip", {"id": clip.id}))
    assert result == {
        "id": clip.id,
        "content": long_text,
        "chars": len(long_text),
        "pinned": True,
        "copies": 1,
        "created_at": clip.created_at,
    }


@pytest.mark.parametrize("bad_id", [0, -1, "1", 1.5, True, None, [], {}])
def test_get_clip_rejects_bad_ids(server, store, bad_id):
    seed(store, "exists", second=1)
    message = tool_error(call(server, "get_clip", {"id": bad_id}))
    assert "must be" in message


def test_missing_required_id_is_tool_error(server):
    assert tool_error(call(server, "get_clip", {})) == "'id' must be an integer"
    assert tool_error(call(server, "copy_clip", {})) == "'id' must be an integer"


def test_get_clip_missing_clip(server):
    assert tool_error(call(server, "get_clip", {"id": 404})) == "Clip 404 not found"


@pytest.mark.parametrize("bad_limit", [0, -3, 51, 999, "10", 1.0, True, None])
def test_search_and_list_reject_bad_limits(server, bad_limit):
    for name in ("search_clips", "list_recent"):
        message = tool_error(call(server, name, {"limit": bad_limit}))
        assert "must be" in message


@pytest.mark.parametrize("value", ["yes", 1, [], {}])
def test_bad_pinned_only_values(server, value):
    for name in ("search_clips", "list_recent"):
        assert "'pinned_only' must be a boolean" in tool_error(call(server, name, {"pinned_only": value}))


@pytest.mark.parametrize("query", [5, [], {}, True])
def test_search_rejects_non_string_query(server, query):
    assert tool_error(call(server, "search_clips", {"query": query})) == "'query' must be a string"


def test_copy_clip_uses_writer_and_returns_metadata(store):
    clip = seed(store, "复制我", second=1)
    written = []
    server = PasteQuillMCPServer(store, clipboard_writer=written.append)
    result = payload(call(server, "copy_clip", {"id": clip.id}))
    assert result == {"copied": True, "id": clip.id, "chars": 3}
    assert written == ["复制我"]
    assert tool_error(call(server, "copy_clip", {"id": 404})) == "Clip 404 not found"
    assert written == ["复制我"]


def test_copy_clip_reports_writer_failure_and_server_survives(store):
    clip = seed(store, "cannot write", second=1)

    def boom(_text):
        raise OSError("clipboard busy")

    server = PasteQuillMCPServer(store, clipboard_writer=boom)
    assert "Could not write to the clipboard: clipboard busy" in tool_error(call(server, "copy_clip", {"id": clip.id}))
    assert server.handle(request("ping", msg_id=2))["result"] == {}


def test_protocol_errors(server):
    unknown_tool = server.handle(request("tools/call", {"name": "nope", "arguments": {}}))
    assert unknown_tool["error"]["code"] == -32602 and "Unknown tool: nope" in unknown_tool["error"]["message"]
    unknown_method = server.handle(request("resources/list", msg_id=3))
    assert unknown_method["id"] == 3 and unknown_method["error"]["code"] == -32601
    assert "Method not found: resources/list" in unknown_method["error"]["message"]
    for params in ({"name": "get_clip", "arguments": []}, {"name": 5, "arguments": {}}, {"arguments": {}}, []):
        response = server.handle(request("tools/call", params))
        assert response["error"] == {"code": -32602, "message": "Invalid params"}


def test_notification_tools_call_never_replies(server):
    msg = {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "nope", "arguments": {}}}
    assert server.handle(msg) is None
    msg = {"jsonrpc": "2.0", "method": "tools/call", "params": "bad"}
    assert server.handle(msg) is None


def test_invalid_messages(server):
    assert server.handle("hello")["error"]["code"] == -32600
    assert server.handle(5)["error"]["code"] == -32600
    assert server.handle([])["error"]["code"] == -32600
    response = server.handle({"jsonrpc": "2.0", "id": 11})
    assert response["id"] == 11 and response["error"]["code"] == -32600
    assert server.handle({"jsonrpc": "2.0", "id": 12, "method": 5})["error"]["code"] == -32600
    assert server.handle({"jsonrpc": "2.0", "method": 5}) is None


def test_batch_and_mixed_notifications(server):
    batch = [
        request("ping", msg_id=1),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        request("tools/list", msg_id=2),
    ]
    response = server.handle(batch)
    assert [r["id"] for r in response] == [1, 2]
    assert server.handle([{"jsonrpc": "2.0", "method": "notifications/initialized"}]) is None
    assert server.handle(["bad"])[0]["error"]["code"] == -32600


def test_internal_errors_become_rpc_errors(server, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("database exploded")

    monkeypatch.setattr(server.store, "search", boom)
    response = server.handle(request("tools/call", {"name": "search_clips", "arguments": {}}, msg_id=8))
    assert response["id"] == 8
    assert response["error"]["code"] == -32603 and "database exploded" in response["error"]["message"]
    assert server.handle(request("ping", msg_id=9))["result"] == {}


def test_initialize_tolerates_odd_params(server):
    for params in (None, [], "x", {"protocolVersion": 5}):
        msg = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
        if params is not None:
            msg["params"] = params
        assert server.handle(msg)["result"]["protocolVersion"] == DEFAULT_PROTOCOL_VERSION


def test_serve_line_protocol(server, store):
    seed(store, "你好 clipboard", second=1)
    lines = [
        "",
        "{broken json",
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        json.dumps(request("ping", msg_id="p1")),
        json.dumps([request("ping", msg_id=2), {"jsonrpc": "2.0", "method": "notifications/x"}]),
        json.dumps(request("tools/call", {"name": "get_clip", "arguments": {"id": 1}}, msg_id=3), ensure_ascii=False),
    ]
    out = io.StringIO()
    server.serve(io.StringIO("\n".join(lines) + "\n"), out)
    output_lines = out.getvalue().splitlines()
    replies = [json.loads(line) for line in output_lines]
    assert len(replies) == 4
    assert replies[0]["id"] is None and replies[0]["error"]["code"] == -32700
    assert replies[1] == {"jsonrpc": "2.0", "id": "p1", "result": {}}
    assert isinstance(replies[2], list) and replies[2][0]["id"] == 2
    assert replies[3]["id"] == 3 and replies[3]["result"]["isError"] is False
    assert "你好 clipboard" in out.getvalue()
    assert "\\u4f60" not in out.getvalue()
    assert out.getvalue().endswith("\n")


def test_serve_without_trailing_newline(server):
    out = io.StringIO()
    server.serve(io.StringIO(json.dumps(request("ping", msg_id=1))), out)
    assert json.loads(out.getvalue())["id"] == 1


def test_server_does_not_mutate_tool_schemas(server):
    before = json.dumps(TOOLS, sort_keys=True)
    call(server, "search_clips", {"limit": 1})
    server.handle(request("tools/list"))
    assert json.dumps(TOOLS, sort_keys=True) == before
