import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
FAKE_SERVER = Path(__file__).resolve().parent / "fake_indeed" / "server.py"


def pytest_collection_modifyitems(config, items):
    if os.environ.get("RUN_LIVE") != "1":
        skip = pytest.mark.skip(reason="live tests call the real claude CLI and cost money; set RUN_LIVE=1")
        for item in items:
            if "live" in item.keywords:
                item.add_marker(skip)


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def fake_indeed(tmp_path):
    """MCP config that starts the fake Indeed connector, plus the path of its call log."""
    log = tmp_path / "indeed_calls.jsonl"
    config = tmp_path / "mcp.json"
    config.write_text(json.dumps({"mcpServers": {"indeed": {
        "command": sys.executable,
        "args": [str(FAKE_SERVER)],
        "env": {"FAKE_INDEED_POSTINGS": str(FIXTURES / "postings" / "postings.json"),
                "FAKE_INDEED_LOG": str(log)},
    }}}), encoding="utf-8")
    return config, log


def load_script(skill: str, name: str):
    """Import a script shipped with a skill (they are standalone files, not a package)."""
    import importlib.util

    path = ROOT / "skills" / skill / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{skill.replace('-', '_')}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def fake_indeed_with(tmp_path):
    """Like ``fake_indeed``, but with only some of the postings: ``make(["p-001", "p-004"])``."""
    def make(ids=None):
        postings = json.loads((FIXTURES / "postings" / "postings.json").read_text(encoding="utf-8"))
        if ids is not None:
            postings = [p for p in postings if p["id"] in ids]
        subset = tmp_path / "postings_subset.json"
        subset.write_text(json.dumps(postings), encoding="utf-8")
        log = tmp_path / "indeed_calls_subset.jsonl"
        config = tmp_path / "mcp_subset.json"
        config.write_text(json.dumps({"mcpServers": {"indeed": {
            "command": sys.executable, "args": [str(FAKE_SERVER)],
            "env": {"FAKE_INDEED_POSTINGS": str(subset), "FAKE_INDEED_LOG": str(log)}}}}), encoding="utf-8")
        return config, log
    return make
