from __future__ import annotations

import json
import sys

import pytest


def test_version(cli):
    r = cli(["--version"])
    assert r.returncode == 0
    assert r.stdout.strip() == "pastequill 0.1.0"


def test_no_command_prints_help(cli):
    r = cli([])
    assert r.returncode == 0
    assert "usage: pastequill" in r.stdout
    assert "examples:" in r.stdout


def test_add_list_and_json_shape(cli):
    r = cli(["add", "hello", "world"])
    assert r.returncode == 0 and "Saved clip 1 (11 chars)." in r.stdout
    data = json.loads(cli(["list", "--json"]).stdout)
    assert len(data) == 1
    clip = data[0]
    assert clip["id"] == 1 and clip["preview"] == "hello world"
    assert clip["chars"] == 11 and clip["pinned"] is False and clip["copies"] == 1
    assert set(clip) == {"id", "preview", "chars", "pinned", "copies", "created_at"}
    table = cli(["list"]).stdout
    assert "PREVIEW" in table and "hello world" in table and "No clips found." not in table


def test_unicode_roundtrip_through_stdin_get_and_json(cli):
    text = "第一行\n中文第二行 🌍\n"
    r = cli(["add", "--stdin"], input_text=text)
    assert r.returncode == 0, r.stderr
    assert f"Saved clip 1 ({len(text)} chars)." in r.stdout
    g = cli(["get", "1"])
    assert g.returncode == 0
    assert g.stdout == text
    payload = json.loads(cli(["get", "1", "--json"]).stdout)
    assert payload["content"] == text and payload["chars"] == len(text)
    searched = json.loads(cli(["search", "中文第二行", "--json"]).stdout)
    assert [c["id"] for c in searched] == [1]
    assert searched[0]["preview"].startswith("第一行 中文第二行")


def test_duplicate_add_bumps_copies(cli):
    cli(["add", "repeat me"])
    r = cli(["add", "repeat", "me"])
    assert r.returncode == 0
    assert "Clip 1 already existed; bumped to the top (copies: 2)." in r.stdout
    assert len(json.loads(cli(["list", "--json"]).stdout)) == 1


def test_add_rejects_empty_whitespace_and_conflicting_input(cli):
    r = cli(["add"])
    assert r.returncode == 1 and "nothing to add" in r.stderr
    r = cli(["add", "   "])
    assert r.returncode == 1 and "whitespace-only" in r.stderr
    r = cli(["add", "--stdin"], input_text="")
    assert r.returncode == 1 and "nothing to add" in r.stderr
    r = cli(["add", "--stdin"], input_text=" \n\t")
    assert r.returncode == 1 and "whitespace-only" in r.stderr
    r = cli(["add", "text", "--stdin"], input_text="other")
    assert r.returncode == 1 and "either TEXT or --stdin" in r.stderr
    assert json.loads(cli(["list", "--json"]).stdout) == []


def test_add_enforces_max_chars(cli, tmp_path):
    (tmp_path / "config.json").write_text(json.dumps({"max_chars": 10}), encoding="utf-8")
    assert cli(["add", "0123456789"]).returncode == 0
    r = cli(["add", "0123456789X"])
    assert r.returncode == 1 and "above max_chars=10" in r.stderr
    assert json.loads(cli(["stats", "--json"]).stdout)["total"] == 1


def test_search_requires_every_keyword(cli):
    cli(["add", "docker", "compose", "up"])
    cli(["add", "docker", "run", "alpine"])
    cli(["add", "纯中文", "笔记"])
    data = json.loads(cli(["search", "docker", "--json"]).stdout)
    assert [c["id"] for c in data] == [2, 1]
    data = json.loads(cli(["search", "docker", "compose", "--json"]).stdout)
    assert [c["id"] for c in data] == [1]
    data = json.loads(cli(["search", "笔记", "--json"]).stdout)
    assert [c["id"] for c in data] == [3]
    missing = cli(["search", "nothing", "matches"])
    assert missing.returncode == 0 and missing.stdout.strip() == "No clips found."
    assert json.loads(cli(["search", "nothing", "--json"]).stdout) == []
    r = cli(["search", "--limit", "1", "docker", "--json"])
    assert len(json.loads(r.stdout)) == 1


def test_get_missing_and_trailing_newline(cli):
    cli(["add", "no", "newline"])
    assert cli(["get", "1"]).stdout == "no newline\n"
    r = cli(["get", "999"])
    assert r.returncode == 1 and "Clip 999 not found." in r.stderr
    r = cli(["get", "999", "--json"])
    assert r.returncode == 1 and r.stdout == ""


def test_pin_unpin_rm_and_pinned_list(cli):
    cli(["add", "alpha"])
    cli(["add", "beta"])
    r = cli(["pin", "1"])
    assert r.returncode == 0 and "Pinned clip 1." in r.stdout
    assert [c["id"] for c in json.loads(cli(["list", "--json"]).stdout)] == [1, 2]
    assert [c["id"] for c in json.loads(cli(["list", "--pinned", "--json"]).stdout)] == [1]
    r = cli(["pin", "1", "--off"])
    assert r.returncode == 0 and "Unpinned clip 1." in r.stdout
    assert [c["id"] for c in json.loads(cli(["list", "--json"]).stdout)] == [2, 1]
    assert cli(["pin", "999"]).returncode == 1
    assert cli(["rm", "999"]).returncode == 1
    r = cli(["rm", "2"])
    assert r.returncode == 0 and "Deleted clip 2." in r.stdout
    assert [c["id"] for c in json.loads(cli(["list", "--json"]).stdout)] == [1]


def test_list_offset_and_stats(cli):
    for i in range(1, 5):
        cli(["add", f"clip-{i}"])
    assert [c["id"] for c in json.loads(cli(["list", "-n", "2", "--json"]).stdout)] == [4, 3]
    assert [c["id"] for c in json.loads(cli(["list", "-n", "2", "--offset", "2", "--json"]).stdout)] == [2, 1]
    assert json.loads(cli(["list", "-n", "0", "--json"]).stdout) == []
    stats = json.loads(cli(["stats", "--json"]).stdout)
    assert stats["total"] == 4 and stats["pinned"] == 0
    assert stats["chars"] == sum(len(f"clip-{i}") for i in range(1, 5))
    human = cli(["stats"]).stdout
    assert "Clips        : 4 (0 pinned)" in human
    assert "Characters   : 24" in human
    assert "Data dir     : " in human


def test_clear_requires_yes_when_not_interactive(cli):
    cli(["add", "one"])
    cli(["add", "two"])
    r = cli(["clear"], input_text="")
    assert r.returncode == 1
    assert "refusing to clear all unpinned clips" in r.stderr
    assert json.loads(cli(["stats", "--json"]).stdout)["total"] == 2
    r = cli(["clear", "--yes"])
    assert r.returncode == 0 and "Deleted 2 clip(s)." in r.stdout
    assert json.loads(cli(["stats", "--json"]).stdout)["total"] == 0
    r = cli(["clear", "--yes"])
    assert r.returncode == 0 and "Nothing to delete." in r.stdout


def test_clear_keeps_pinned_unless_all(cli):
    cli(["add", "a"])
    cli(["add", "b"])
    cli(["add", "c"])
    cli(["pin", "2"])
    r = cli(["clear", "--yes"])
    assert r.returncode == 0 and "Deleted 2 clip(s)." in r.stdout
    remaining = json.loads(cli(["list", "--json"]).stdout)
    assert [(c["id"], c["pinned"]) for c in remaining] == [(2, True)]
    cli(["add", "d"])
    r = cli(["clear", "--all", "--yes"])
    assert r.returncode == 0 and "Deleted 2 clip(s)." in r.stdout
    assert json.loads(cli(["stats", "--json"]).stdout)["total"] == 0


def test_config_command_reports_paths_and_defaults(cli, tmp_path):
    r = cli(["config"])
    assert r.returncode == 0
    payload = json.loads(r.stdout)
    assert payload["paths"]["home"] == str(tmp_path)
    assert payload["paths"]["config"] == str(tmp_path / "config.json")
    assert payload["paths"]["database"] == str(tmp_path / "clips.db")
    assert payload["config"]["max_items"] == 2000
    assert payload["config"]["retention_days"] == 90
    assert payload["config"]["ignore_patterns"] == []


@pytest.mark.parametrize(
    "content",
    ["{not json", json.dumps({"unknown_option": 1}), json.dumps({"hotkey": "hyper+v"}), json.dumps({"max_items": "many"})],
)
def test_invalid_config_exits_with_code_2(cli, tmp_path, content):
    (tmp_path / "config.json").write_text(content, encoding="utf-8")
    r = cli(["list"])
    assert r.returncode == 2
    assert "pastequill: configuration error:" in r.stderr


def test_status_and_stop_when_no_daemon_runs(cli):
    r = cli(["status"])
    assert r.returncode == 1 and "PasteQuill is not running." in r.stdout
    r = cli(["stop"])
    assert r.returncode == 1 and r.stdout.strip() != ""


def test_doctor_json_reports_all_checks(cli):
    r = cli(["doctor", "--json"])
    payload = json.loads(r.stdout)
    names = [c["name"] for c in payload["checks"]]
    for expected in ("python", "platform", "data directory", "config", "database", "tkinter", "clipboard", "hotkey", "daemon"):
        assert expected in names
    assert all({"name", "ok", "warning", "detail"} <= set(c) for c in payload["checks"])
    by_name = {c["name"]: c for c in payload["checks"]}
    assert by_name["python"]["ok"] is True
    assert by_name["config"]["ok"] is True
    assert by_name["database"]["ok"] is True
    if sys.platform == "win32":
        assert r.returncode == 0, payload
        assert payload["ok"] is True


def test_doctor_reports_broken_config(cli, tmp_path):
    (tmp_path / "config.json").write_text("{broken", encoding="utf-8")
    r = cli(["doctor", "--json"])
    assert r.returncode == 1
    payload = json.loads(r.stdout)
    by_name = {c["name"]: c for c in payload["checks"]}
    assert by_name["config"]["ok"] is False
    assert by_name["database"]["ok"] is False
    assert payload["ok"] is False


def test_doctor_text_mode(cli):
    r = cli(["doctor"])
    assert "PasteQuill 0.1.0 - environment check" in r.stdout
    assert "Result: " in r.stdout


def test_mcp_subcommand_speaks_json_rpc_over_stdio(cli):
    cli(["add", "docker compose notes"])
    cli(["add", "中文剪贴板"])
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "search_clips", "arguments": {"query": "中文"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_clip", "arguments": {"id": 999}}},
        {"jsonrpc": "2.0", "id": 5, "method": "ping"},
    ]
    r = cli(["mcp"], input_text="\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n")
    assert r.returncode == 0, r.stderr
    replies = [json.loads(line) for line in r.stdout.splitlines() if line.strip()]
    assert [x["id"] for x in replies] == [1, 2, 3, 4, 5]
    assert replies[0]["result"]["protocolVersion"] == "2025-06-18"
    assert replies[0]["result"]["serverInfo"]["name"] == "pastequill"
    assert [t["name"] for t in replies[1]["result"]["tools"]] == ["search_clips", "list_recent", "get_clip", "copy_clip"]
    found = json.loads(replies[2]["result"]["content"][0]["text"])
    assert found["count"] == 1 and found["clips"][0]["preview"] == "中文剪贴板"
    assert "中文剪贴板" in r.stdout  # ensure_ascii=False, utf-8 output
    assert replies[3]["result"]["isError"] is True
    assert "Clip 999 not found" in replies[3]["result"]["content"][0]["text"]
    assert replies[4]["result"] == {}


def test_mcp_bad_input_does_not_kill_server(cli):
    text = "not json\n" + json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n"
    r = cli(["mcp"], input_text=text)
    assert r.returncode == 0
    replies = [json.loads(line) for line in r.stdout.splitlines() if line.strip()]
    assert replies[0]["error"]["code"] == -32700 and replies[0]["id"] is None
    assert replies[1]["id"] == 1 and replies[1]["result"] == {}


@pytest.mark.skipif(sys.platform == "win32", reason="daemon is supported on Windows")
def test_run_on_non_windows_reports_cleanly(cli):
    r = cli(["run"])
    assert r.returncode == 1 and "Windows only" in r.stderr


def test_autostart_status_is_read_only(cli):
    r = cli(["autostart"])
    if sys.platform == "win32":
        assert r.returncode == 0 and "Autostart is" in r.stdout
    else:
        assert r.returncode == 1 and "Windows registry" in r.stderr
