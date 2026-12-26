from __future__ import annotations

import os
import subprocess
import sys

import pytest

from pastequill.store import ClipStore


@pytest.fixture
def store(tmp_path):
    s = ClipStore(tmp_path / "clips.db")
    try:
        yield s
    finally:
        s.close()


@pytest.fixture
def make_store(tmp_path):
    created = []

    def _make(**kwargs):
        s = ClipStore(tmp_path / "clips.db", **kwargs)
        created.append(s)
        return s

    yield _make
    for s in created:
        s.close()


@pytest.fixture
def cli(tmp_path):
    """Run ``python -m pastequill`` in an isolated data home."""

    def run(args, *, input_text=None, home=None, env_extra=None, timeout=60):
        env = os.environ.copy()
        env["PASTEQUILL_HOME"] = str(home or tmp_path)
        env["PYTHONUTF8"] = "1"
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, "-m", "pastequill", *args],
            input=input_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=timeout,
        )

    return run
