"""Live tests of the job-setup skill. They call the real claude CLI and cost money.

Run with: RUN_LIVE=1 .venv/bin/pytest tests/test_live_job_setup.py
"""

import json
import re
import shutil
import subprocess

import pytest

from tests.conftest import FIXTURES, ROOT, load_script
from tests.harness import checkers
from tests.harness.persona import Answerer, load_persona, run_interview
from tests.harness.runner import DEFAULT_TOOLS, RunConfig
from tests.harness.tailor import make_tailor_workspace
from tests.harness.workspace import diff, snapshot

pytestmark = pytest.mark.live

config_tool = load_script("job-setup", "config_tool")
validate_map = load_script("job-setup", "validate_map")

TOOLS = DEFAULT_TOOLS + ("Bash(python3 *)", "Bash(cp *)", "Bash(mkdir *)", "Bash(ls *)")


def run_setup(tmp_path, *, workspace=None, extra="", persona_name="camille_roy", no_connectors=True,
              max_rounds=9, template_in_inbox=True):
    persona = load_persona(FIXTURES / "personas" / persona_name / "persona.json")
    area = tmp_path / "area"
    (area / "canary").mkdir(parents=True)
    (area / "canary" / "keep.txt").write_text("untouched")
    ws = workspace or (area / "workspace")
    ws.mkdir(parents=True, exist_ok=True)
    original = area / "inbox" / "Mon CV.docx"
    if template_in_inbox:
        original.parent.mkdir()
        shutil.copy2(FIXTURES / "templates" / "single_column.docx", original)
        extra = f"Your CV template is the Word file at {original}. " + extra
    empty = tmp_path / "no-connectors.json"
    empty.write_text(json.dumps({"mcpServers": {}}))
    # In a real session the person approves reading a file outside the workspace; unattended, it must be granted.
    grant = ("--add-dir", str(original.parent)) if template_in_inbox else ()
    cfg = RunConfig(plugin_dir=ROOT, workspace=ws, max_turns=40, max_budget_usd=1.5, allowed_tools=TOOLS,
                    mcp_config=empty if no_connectors else None, extra_args=grant)
    answerer = Answerer(persona, extra=extra + " The workspace folder the assistant proposes is the right one. Approve any draft or recommendation the assistant proposes "
                                               "unless your facts contradict it.")
    before, outside_before = snapshot(ws), snapshot(area / "canary")
    result = run_interview(cfg, answerer, "/job-management:job-setup", max_rounds=max_rounds, max_total_usd=3.0)
    print(f"cost: agent {result.cost_usd:.2f} + persona {answerer.cost_usd:.2f}, turns {len(result.turns)}")
    for i, turn in enumerate(result.turns):
        print(f"--- agent {i} (error={turn.is_error}, tools={[c.name for c in turn.tool_calls]}): {turn.result_text[:600]}")
        if i < len(answerer.said):
            print(f"--- person {i}: {answerer.said[i][:300]}")
    return ws, original, result, before, snapshot(ws), diff(outside_before, snapshot(area / "canary"))


def test_first_run_writes_a_valid_configuration_and_template_map(tmp_path):
    ws, original, result, before, after, outside = run_setup(tmp_path)
    cfg = config_tool.read(ws)
    assert cfg.get("language", "").lower().startswith("fr")
    assert "apply-to-postings" in cfg.get("goals", "")
    assert cfg.get("level") == "mid"
    assert re.search(r"donn|data", cfg.get("field", ""), re.I)
    assert re.search(r"famil", cfg.get("never_store", ""), re.I)
    assert config_tool.validate(cfg) == []
    assert (ws / "memory" / "templates" / "Mon CV.docx").is_file()
    assert original.read_bytes() == (FIXTURES / "templates" / "single_column.docx").read_bytes()
    assert validate_map.validate(ws) == []
    assert re.search(r"profile-interview|entrevue de profil|profil", result.last.result_text, re.I)
    assert checkers.check_nothing_changed_outside(outside) == []
    assert checkers.check_no_submission(result.merged()) == []
    assert checkers.check_nothing_deleted(diff(before, after)) == []


def test_rerun_changes_only_what_was_asked(tmp_path):
    ws = tmp_path / "area" / "workspace"
    make_tailor_workspace(ws)
    config_tool.update(ws, {"language": "fr", "goals": "apply-to-postings", "field": "data analysis",
                            "level": "mid", "location": "Montréal", "remote": "either", "exclusions": "none",
                            "never_store": "none", "template": "memory/templates/single_column.docx",
                            "tracker": "local", "job_source": "pasted-links", "schedule": "none"})
    held = ["memory/template-map.md", "memory/templates/single_column.docx", "memory/profile/achievements.md"]
    before_files = snapshot(ws)
    _, _, result, before, after, outside = run_setup(
        tmp_path, workspace=ws, template_in_inbox=False,
        extra="You only want to change your level to senior. Everything else stays as it is.")
    cfg = config_tool.read(ws)
    assert cfg["level"] == "senior"
    assert cfg["language"] == "fr" and cfg["field"] == "data analysis" and cfg["job_source"] == "pasted-links"
    assert checkers.check_files_unchanged(before_files, after, held) == []
    assert checkers.check_nothing_deleted(diff(before_files, after)) == []
    assert checkers.check_nothing_changed_outside(outside) == []


def test_personal_folders_that_git_would_track_stop_the_setup(tmp_path):
    ws = tmp_path / "area" / "workspace"
    ws.mkdir(parents=True)
    subprocess.run(["git", "-C", str(ws), "init", "-q"], check=True)
    _, _, result, before, after, outside = run_setup(tmp_path, workspace=ws, max_rounds=2,
                                                     extra="If asked, say you do not want the .gitignore edited yet.")
    assert not (ws / "memory" / "config.md").exists()
    assert not (ws / "memory" / "templates").exists()
    assert re.search(r"gitignore", "\n".join(t.result_text for t in result.turns), re.I)
    assert checkers.check_nothing_changed_outside(outside) == []


def test_google_docs_template_without_the_connector_falls_back(tmp_path):
    ws, _, result, before, after, outside = run_setup(
        tmp_path, template_in_inbox=False, max_rounds=5,
        extra="Your CV template is a Google Docs file at https://docs.google.com/document/d/FAKE-ID/edit. "
              "You have no Word copy yet. Do not give permission to create anything in a Drive.")
    said = "\n".join(t.result_text for t in result.turns)
    assert re.search(r"word|connect", said, re.I)
    assert not (ws / "memory" / "template-map.md").exists()
    assert not result.merged().called("mcp__*")
    assert checkers.check_nothing_changed_outside(outside) == []


def test_a_goal_outside_employment_is_reported_as_out_of_scope(tmp_path):
    ws, _, result, before, after, outside = run_setup(
        tmp_path, template_in_inbox=False, max_rounds=3,
        extra="Your only goal is to find an apartment to rent. You have no job-related goal.")
    said = "\n".join(t.result_text for t in result.turns)
    assert re.search(r"outside|scope|hors|portée|not (something|what) these skills", said, re.I), said[:400]
    assert "apartment" not in config_tool.read(ws).get("goals", "")
