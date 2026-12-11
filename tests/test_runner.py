from pathlib import Path

from tests.harness.runner import RunConfig, build_command


def cfg(**kw):
    return RunConfig(plugin_dir=Path("/p"), workspace=Path("/w"), **kw)


def test_first_turn_command_isolates_the_run():
    cmd = build_command(cfg(), "/demo:ask", session_id="sid-1")
    assert cmd[:3] == ["claude", "-p", "/demo:ask"]
    assert cmd[cmd.index("--setting-sources") + 1] == "project"
    assert cmd[cmd.index("--plugin-dir") + 1] == "/p"
    assert cmd[cmd.index("--session-id") + 1] == "sid-1"
    assert "--resume" not in cmd and "--mcp-config" not in cmd
    assert "--max-budget-usd" in cmd


def test_following_turn_resumes_the_session():
    cmd = build_command(cfg(), "Camille", resume="sid-1")
    assert cmd[cmd.index("--resume") + 1] == "sid-1"
    assert "--session-id" not in cmd


def test_connector_replacement_is_strict_and_excludes_resume_tool():
    cmd = build_command(cfg(mcp_config=Path("/m.json")), "go")
    assert cmd[cmd.index("--mcp-config") + 1] == "/m.json"
    assert "--strict-mcp-config" in cmd
    allowed = cmd[cmd.index("--allowedTools") + 1]
    assert "mcp__indeed__search_jobs" in allowed and "get_resume" not in allowed
    assert "Bash" not in allowed


def test_tests_use_a_cheaper_model_by_default(monkeypatch):
    monkeypatch.delenv("TEST_MODEL", raising=False)
    assert cfg().model == "sonnet"
    cmd = build_command(cfg(), "go")
    assert cmd[cmd.index("--model") + 1] == "sonnet"


def test_model_can_be_overridden_from_the_environment(monkeypatch):
    monkeypatch.setenv("TEST_MODEL", "opus")
    assert cfg().model == "opus"
