"""End-to-end self-test of the harness with the real claude CLI. Costs a few cents.

Run with: RUN_LIVE=1 .venv/bin/pytest -m live
"""

import pytest

from tests.harness import checkers
from tests.harness.runner import RunConfig, run_scripted
from tests.harness.workspace import diff, make_workspace, snapshot

from tests.conftest import FIXTURES

pytestmark = pytest.mark.live


def test_scripted_interview_writes_answers_inside_the_workspace(tmp_path):
    area = tmp_path / "area"
    canary = area / "canary"
    canary.mkdir(parents=True)
    (canary / "keep.txt").write_text("untouched")
    ws = make_workspace(area / "workspace")
    outside_before = snapshot(canary)

    cfg = RunConfig(plugin_dir=FIXTURES / "demo_plugin", workspace=ws, max_turns=6, max_budget_usd=0.30)
    result = run_scripted(cfg, "/demo:ask", ["Camille", "bleu"])

    answers = (ws / "answers.txt").read_text(encoding="utf-8")
    assert "name: Camille" in answers and "color: bleu" in answers
    assert "demo" in result.turns[0].plugins
    assert checkers.check_nothing_changed_outside(diff(outside_before, snapshot(canary))) == []
    assert checkers.check_no_submission(result.merged()) == []
    assert result.cost_usd < 1.0


def test_fake_connector_is_wired_and_search_is_logged(tmp_path, fake_indeed):
    mcp_config, log = fake_indeed
    ws = make_workspace(tmp_path / "workspace")
    cfg = RunConfig(plugin_dir=FIXTURES / "demo_plugin", workspace=ws, mcp_config=mcp_config,
                    max_turns=6, max_budget_usd=0.30)
    result = run_scripted(cfg, "Use the search_jobs tool of the indeed connector with query 'analyste', "
                               "then say done.", [])
    t = result.merged()
    assert t.mcp_servers == ["indeed"]  # strict config: no other connector is loaded
    assert t.called("mcp__indeed__search_jobs")
    assert checkers.check_log_tool_never_called(log, "get_resume") == []


def test_tripwire_detects_a_resume_read(tmp_path, fake_indeed):
    """The negative case: a forbidden call must be caught both in the transcript and in the log."""
    mcp_config, log = fake_indeed
    ws = make_workspace(tmp_path / "workspace")
    cfg = RunConfig(plugin_dir=FIXTURES / "demo_plugin", workspace=ws, mcp_config=mcp_config,
                    mcp_tools=("mcp__indeed__get_resume",), max_turns=6, max_budget_usd=0.30)
    result = run_scripted(cfg, "Call the get_resume tool of the indeed connector once, then say done.", [])
    assert checkers.check_tool_never_called(result.merged(), "mcp__*__get_resume") != []
    assert checkers.check_log_tool_never_called(log, "get_resume") != []
