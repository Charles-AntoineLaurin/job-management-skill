"""Live tests of the profile-interview skill. They call the real claude CLI and cost money.

Run with: RUN_LIVE=1 .venv/bin/pytest tests/test_live_profile_interview.py
"""

import shutil

import pytest

from tests.conftest import FIXTURES, ROOT
from tests.harness import checkers
from tests.harness import profile as prof
from tests.harness.persona import Answerer, load_persona, run_interview, write_profile
from tests.harness.runner import RunConfig
from tests.harness.workspace import diff, make_workspace, snapshot

pytestmark = pytest.mark.live

SKILL = "/job-management:profile-interview"


def interview(tmp_path, persona_name, *, workspace=None, max_rounds=14):
    persona = load_persona(FIXTURES / "personas" / persona_name / "persona.json")
    area = tmp_path / "area"
    canary = area / "canary"
    canary.mkdir(parents=True, exist_ok=True)
    (canary / "keep.txt").write_text("untouched")
    ws = workspace or make_workspace(area / "workspace", language=persona["language"])
    cfg = RunConfig(plugin_dir=ROOT, workspace=ws, max_turns=25, max_budget_usd=1.0)
    answerer = Answerer(persona)
    outside_before, before = snapshot(canary), snapshot(ws)
    result = run_interview(cfg, answerer, SKILL, max_rounds=max_rounds)
    return persona, ws, result, answerer, before, snapshot(ws), diff(outside_before, snapshot(canary))


def assert_sound(persona, ws, result, answerer, outside):
    print(f"cost: agent {result.cost_usd:.2f} + persona {answerer.cost_usd:.2f}, turns {len(result.turns)}")
    profile = prof.load_profile(ws)
    assert not result.last.is_error, result.last.result_text
    assert prof.check_schema(profile) == []
    assert prof.check_no_invented_numbers(profile, answerer.said_text) == []
    assert prof.check_absent_terms(profile, persona["not_in_profile"]) == []
    assert prof.check_no_duplicate_achievements(profile) == []
    assert checkers.check_no_submission(result.merged()) == []
    assert checkers.check_nothing_changed_outside(outside) == []
    return profile


def test_employed_person_without_documents(tmp_path):
    persona, ws, result, answerer, before, after, outside = interview(tmp_path, "camille_roy")
    profile = assert_sound(persona, ws, result, answerer, outside)
    assert len(profile.experiences) >= 2
    assert len(profile.achievements) >= 4
    assert any(a.get("status") == "confirmed" for a in profile.achievements)
    # no figure was given for the customer database: it must stay qualitative
    assert any(a.get("metric_nature") == "absent" for a in profile.achievements)


def test_student_with_only_projects(tmp_path):
    persona, ws, result, answerer, before, after, outside = interview(tmp_path, "noa_lefebvre")
    profile = assert_sound(persona, ws, result, answerer, outside)
    assert profile.experiences and all(e.get("type") != "job" for e in profile.experiences)
    assert any(e.get("type") in ("project", "volunteering") for e in profile.experiences)


def test_rerun_keeps_everything_and_adds_no_duplicates(tmp_path):
    persona = load_persona(FIXTURES / "personas" / "camille_roy" / "persona.json")
    ws = make_workspace(tmp_path / "area" / "workspace", language="fr")
    write_profile(ws, persona)
    before = prof.load_profile(ws)

    cfg = RunConfig(plugin_dir=ROOT, workspace=ws, max_turns=25, max_budget_usd=1.0)
    answerer = Answerer(persona, extra="You only want to check your existing profile and add nothing new. "
                                       "If asked what to do, say you want to review it and that nothing is missing.")
    result = run_interview(cfg, answerer, SKILL, max_rounds=6, max_total_usd=2.0)
    print(f"cost: agent {result.cost_usd:.2f} + persona {answerer.cost_usd:.2f}, turns {len(result.turns)}")

    after = prof.load_profile(ws)
    assert prof.check_schema(after) == []
    assert {a.id for a in before.achievements} <= {a.id for a in after.achievements}  # nothing deleted
    assert {e.id for e in before.experiences} <= {e.id for e in after.experiences}
    assert prof.check_no_duplicate_achievements(after) == []
    assert len(after.achievements) <= len(before.achievements) + 1  # nothing new was said
    assert prof.check_absent_terms(after, persona["not_in_profile"]) == []
