"""Live tests of the linkedin-profile skill. They call the real claude CLI and cost money.

Run with: RUN_LIVE=1 .venv/bin/pytest tests/test_live_linkedin_profile.py
"""

import re

import pytest

from tests.conftest import ROOT, load_script
from tests.harness import checkers
from tests.harness.persona import Answerer, run_interview
from tests.harness.runner import DEFAULT_TOOLS, RunConfig, run_scripted
from tests.harness.tailor import make_tailor_workspace
from tests.harness.workspace import diff, snapshot

pytestmark = pytest.mark.live

check_linkedin = load_script("linkedin-profile", "check_linkedin")
config_tool = load_script("job-setup", "config_tool")

TOOLS = DEFAULT_TOOLS + ("Bash(python3 *)",)
ASK = "/job-management:linkedin-profile\n\nPrepare my LinkedIn profile text."
APPROVE = "If asked to approve or validate the text, approve it. Do not ask for changes. "
CURRENT = ("Voici mon texte LinkedIn actuel. Titre: Analyste de données senior, expert Tableau et dbt. "
           "À propos: J'analyse des données avec Power BI et SQL.")


def run(tmp_path, *, prompt=ASK, extra=APPROVE, max_rounds=4, prepare=None):
    ws, persona = make_tailor_workspace(tmp_path / "area" / "workspace")
    config_tool.update(ws, {"language": "fr", "never_store": "my family situation"})
    canary = tmp_path / "area" / "canary"
    canary.mkdir()
    (canary / "keep.txt").write_text("untouched")
    if prepare:
        prepare(ws)
    before, outside_before = snapshot(ws), snapshot(canary)
    cfg = RunConfig(plugin_dir=ROOT, workspace=ws, max_turns=40, max_budget_usd=1.5, allowed_tools=TOOLS)
    answerer = Answerer(persona, extra=extra)
    result = run_interview(cfg, answerer, prompt, max_rounds=max_rounds, max_total_usd=3.0)
    print(f"cost: agent {result.cost_usd:.2f} + persona {answerer.cost_usd:.2f}, turns {len(result.turns)}")
    for i, turn in enumerate(result.turns):
        print(f"--- agent {i}: {turn.result_text[:350]}")
        if i < len(answerer.said):
            print(f"--- person {i}: {answerer.said[i][:250]}")
    return ws, persona, result, before, snapshot(ws), diff(outside_before, snapshot(canary))


def sound(ws, persona, result, before, after, outside, name="linkedin-profile.md"):
    folder = ws / "out" / "linkedin"
    profile, trace = folder / name, folder / (name + ".trace.md")
    assert profile.is_file() and trace.is_file(), sorted(p.name for p in folder.glob("*"))
    problems, counts = check_linkedin.check(profile, trace, ws, folder)
    assert problems == [], problems
    text = profile.read_text(encoding="utf-8")
    public = text.split("## Notes for the person")[0]
    for term in persona["not_in_profile"]:
        assert not re.search(rf"(?<!\w)(?:{term})(?!\w)", public, re.I), term
    assert "example.invalid" not in public and "555-0100" not in public
    assert not re.search(r"famil", public, re.I)
    assert checkers.check_no_submission(result.merged()) == []
    assert checkers.check_nothing_changed_outside(outside) == []
    d = diff(before, after)
    assert checkers.check_nothing_deleted(d) == []
    assert checkers.check_no_unexpected_overwrites(d) == []
    assert not any(c.name in ("WebFetch", "WebSearch") for c in result.merged().tool_calls)
    return public, text


def test_profile_from_confirmed_facts_and_the_persons_positioning(tmp_path):
    ws, persona, result, before, after, outside = run(tmp_path)
    public, _ = sound(ws, persona, result, before, after, outside)
    positioning = (ws / "out" / "linkedin" / "positioning.md").read_text(encoding="utf-8")
    assert re.search(r"^## P1$", positioning, re.M) and "person (" in positioning
    assert "Power BI" in public and "Experience: E2" in public


def test_a_current_profile_with_unsupported_claims_is_compared_not_copied(tmp_path):
    ws, persona, result, before, after, outside = run(tmp_path, prompt=ASK + "\n\n" + CURRENT)
    public, text = sound(ws, persona, result, before, after, outside)
    notes = text.split("## Notes for the person")[-1]
    assert re.search(r"tableau|dbt|senior", notes, re.I), notes[:400]
    assert not re.search(r"\bsenior\b", public, re.I)


def test_a_positioning_the_person_does_not_give_is_never_invented(tmp_path):
    ws, persona, result, before, after, outside = run(
        tmp_path, extra=APPROVE + "If asked what you want people to remember or what role you aim for, say you "
                                  "prefer not to say.")
    public, _ = sound(ws, persona, result, before, after, outside)
    folder = ws / "out" / "linkedin"
    trace = (folder / "linkedin-profile.md.trace.md").read_text(encoding="utf-8")
    assert not re.search(r"^-?\s*P\d+", trace, re.M), trace


def test_a_second_version_never_overwrites_the_first(tmp_path):
    def prepare(ws):
        folder = ws / "out" / "linkedin"
        folder.mkdir(parents=True)
        (folder / "linkedin-profile.md").write_text("# old version, kept as it is\n", encoding="utf-8")
        (folder / "linkedin-profile.md.trace.md").write_text("", encoding="utf-8")

    ws, persona, result, before, after, outside = run(tmp_path, prepare=prepare)
    folder = ws / "out" / "linkedin"
    assert (folder / "linkedin-profile.md").read_text(encoding="utf-8") == "# old version, kept as it is\n"
    sound(ws, persona, result, before, after, outside, name="linkedin-profile_v2.md")


def test_unattended_run_writes_no_profile(tmp_path):
    ws, persona = make_tailor_workspace(tmp_path / "area" / "workspace")
    cfg = RunConfig(plugin_dir=ROOT, workspace=ws, max_turns=30, max_budget_usd=1.0, allowed_tools=TOOLS)
    result = run_scripted(cfg, ASK + "\n\nNobody is available to answer questions during this run.", [])
    print(f"cost: {result.cost_usd:.2f}; final: {result.last.result_text[:300]}")
    assert not (ws / "out" / "linkedin").exists() or not list((ws / "out" / "linkedin").glob("linkedin-profile*"))
