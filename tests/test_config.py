from __future__ import annotations

import json
import sys

import pytest

from pastequill import config as config_mod
from pastequill.config import (
    Config,
    ConfigError,
    config_path,
    data_home,
    db_path,
    ensure_home,
    load_config,
    pid_path,
    validate_config,
)


def test_defaults_when_config_file_missing(tmp_path):
    cfg = load_config(tmp_path)
    assert cfg == Config()
    assert cfg.max_items == 2000
    assert cfg.retention_days == 90
    assert cfg.max_chars == 200_000
    assert cfg.poll_interval_ms == 250
    assert cfg.hotkey == "win+alt+v"
    assert cfg.ignore_patterns == []
    assert cfg.auto_paste is False
    assert cfg.palette_limit == 50


def test_load_overrides_and_bom(tmp_path):
    config_path(tmp_path).write_text(
        json.dumps({"max_items": 10, "hotkey": "ctrl+shift+space", "ignore_patterns": ["^secret"]}),
        encoding="utf-8-sig",
    )
    cfg = load_config(tmp_path)
    assert cfg.max_items == 10
    assert cfg.hotkey == "ctrl+shift+space"
    assert cfg.ignore_patterns == ["^secret"]
    assert cfg.retention_days == 90  # untouched default


def test_unknown_key_is_rejected(tmp_path):
    config_path(tmp_path).write_text(json.dumps({"max_item": 5}), encoding="utf-8")
    with pytest.raises(ConfigError, match="Unknown setting"):
        load_config(tmp_path)


@pytest.mark.parametrize(
    "payload, message",
    [
        ({"max_items": -1}, "max_items"),
        ({"max_items": True}, "max_items"),
        ({"retention_days": "90"}, "retention_days"),
        ({"max_chars": 0}, "max_chars"),
        ({"poll_interval_ms": 10}, "poll_interval_ms"),
        ({"palette_limit": 9999}, "palette_limit"),
        ({"auto_paste": "yes"}, "auto_paste"),
        ({"hotkey": 5}, "hotkey"),
        ({"ignore_patterns": "secret"}, "ignore_patterns"),
        ({"ignore_patterns": ["[unclosed"]}, "Invalid regular expression"),
    ],
)
def test_invalid_values_are_rejected(tmp_path, payload, message):
    config_path(tmp_path).write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load_config(tmp_path)


@pytest.mark.parametrize("hotkey", ["v", "hyper+v", "ctrl+notakey", "win+alt+"])
def test_invalid_hotkey_syntax_is_rejected_by_config(hotkey):
    with pytest.raises(ConfigError, match="hotkey"):
        validate_config(Config(hotkey=hotkey))


def test_empty_hotkey_disables_it():
    assert validate_config(Config(hotkey="")).hotkey == ""
    assert validate_config(Config(hotkey="  ")).hotkey == "  "


def test_bad_json_and_non_object_are_rejected(tmp_path):
    config_path(tmp_path).write_text("{not json", encoding="utf-8")
    with pytest.raises(ConfigError, match="Cannot read"):
        load_config(tmp_path)
    config_path(tmp_path).write_text('["a"]', encoding="utf-8")
    with pytest.raises(ConfigError, match="JSON object"):
        load_config(tmp_path)


def test_env_home_overrides_everything(monkeypatch, tmp_path):
    custom = tmp_path / "custom-home"
    monkeypatch.setenv("PASTEQUILL_HOME", str(custom))
    assert data_home() == custom
    assert config_path() == custom / "config.json"
    assert db_path() == custom / "clips.db"
    assert pid_path() == custom / "daemon.pid"


def test_default_home_per_platform(monkeypatch, tmp_path):
    monkeypatch.delenv("PASTEQUILL_HOME", raising=False)
    if sys.platform == "win32":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        assert data_home() == tmp_path / "PasteQuill"
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
        assert data_home() == tmp_path / "pastequill"


def test_explicit_home_argument_wins(tmp_path):
    home = tmp_path / "explicit"
    assert db_path(home) == home / "clips.db"
    assert config_path(home) == home / "config.json"
    assert pid_path(home) == home / "daemon.pid"
    assert ensure_home(home) == home
    assert home.is_dir()


def test_to_dict_roundtrip():
    cfg = Config(ignore_patterns=["x"], auto_paste=True)
    data = cfg.to_dict()
    assert data["ignore_patterns"] == ["x"]
    assert data["auto_paste"] is True
    assert Config(**data) == cfg


def test_module_exposes_env_name():
    assert config_mod.ENV_HOME == "PASTEQUILL_HOME"
    assert config_mod.APP_NAME == "PasteQuill"
