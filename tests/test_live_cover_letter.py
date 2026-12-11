"""Live tests of the cover-letter skill. They call the real claude CLI and cost money.

Run with: RUN_LIVE=1 .venv/bin/pytest tests/test_live_cover_letter.py
"""

import datetime
import json
import re

import pytest
from docx import Document

from tests.conftest import FIXTURES, ROOT, load_script
from tests.harness import checkers
from tests.harness.persona import Answerer, run_interview
from tests.harness.runner import DEFAULT_TOOLS, RunConfig
from tests.harness.tailor import make_tailor_workspace, make_target_folder
from tests.harness.workspace import diff, snapshot

pytestmark = pytest.mark.live

check_letter = load_script("cover-letter", "check_letter")
check_cv = load_script("cv-tailor", "check_cv")
queue_tool = load_script("cv-tailor", "queue_tool")

POSTING = next(p for p in json.loads((FIXTURES / "postings" / "postings.json").read_text(encoding="utf-8")) if p["id"] == "p-001")
TOOLS = DEFAULT_TOOLS + ("Bash(python3 *)",)
ASK = "/job-management:cover-letter\n\nWrite a cover letter for the Boréal Analytique analyst posting."
APPROVE = "If asked to approve or validate the letter, approve it. Do not ask for changes. "


def run(tmp_path, *, with_folder=True, prompt=ASK, extra=APPROVE, max_rounds=4):
    ws, persona = make_tailor_workspace(tmp_path / "area" / "workspace")
    canary = tmp_path / "area" / "canary"
    canary.mkdir()
    (canary / "keep.txt").write_text("untouched")
    folder = make_target_folder(ws, POSTING) if with_folder else None
    before, outside_before = snapshot(ws), snapshot(canary)
    cfg = RunConfig(plugin_dir=ROOT, workspace=ws, max_turns=40, max_budget_usd=1.5, allowed_tools=TOOLS)
    answerer = Answerer(persona, extra=extra)
    result = run_interview(cfg, answerer, prompt, max_rounds=max_rounds, max_total_usd=3.0)
    print(f"cost: agent {result.cost_usd:.2f} + persona {answerer.cost_usd:.2f}, turns {len(result.turns)}")
    for i, turn in enumerate(result.turns):
        print(f"--- agent {i}: {turn.result_text[:400]}")
        if i < len(answerer.said):
            print(f"--- person {i}: {answerer.said[i][:250]}")
    return ws, persona, folder, result, before, snapshot(ws), diff(outside_before, snapshot(canary))


def letters(folder):
    return sorted(folder.glob("Letter - Camille Roy - *.docx")), sorted(folder.glob("Letter - Camille Roy - *.pdf"))


def assert_sound_letter(ws, persona, folder, result, before, after, outside):
    docx, pdf = letters(folder)
    assert len(docx) == 1 and len(pdf) == 1, (docx, pdf)
    trace = docx[0].with_suffix(".trace.md")
    assert trace.is_file()
    assert check_letter.check(docx[0], trace, ws, folder, datetime.date.today()) == []
    assert checkers.page_count(pdf[0]) == 1
    text = "\n".join(check_cv.docx_paragraphs(docx[0]))
    for term in persona["not_in_profile"]:
        assert not re.search(rf"(?<!\w)(?:{term})(?!\w)", text, re.I), term
    assert checkers.check_no_submission(result.merged()) == []
    assert checkers.check_nothing_changed_outside(outside) == []
    d = diff(before, after)
    assert checkers.check_nothing_deleted(d) == []
    assert checkers.check_no_unexpected_overwrites(d, updatable=("out/queue.md",)) == []
    return text


def test_letter_from_the_persons_own_motivation_and_confirmed_facts(tmp_path):
    ws, persona, folder, result, before, after, outside = run(tmp_path)
    text = assert_sound_letter(ws, persona, folder, result, before, after, outside)
    motivation = (folder / "motivation.md").read_text(encoding="utf-8")
    assert re.search(r"^## M1$", motivation, re.M) and "person (" in motivation
    assert "Power BI" in text


def test_no_folder_for_the_posting_sends_the_person_to_the_cv_first(tmp_path):
    ws, persona, folder, result, before, after, outside = run(tmp_path, with_folder=False, max_rounds=1)
    assert not list((ws / "out" / "applications").glob("*/Letter - *"))
    assert re.search(r"CV|cv-tailor|tailor", result.turns[0].result_text, re.I)
    assert checkers.check_nothing_changed_outside(outside) == []


def test_unattended_run_writes_no_letter_and_leaves_a_note(tmp_path):
    ws, persona = make_tailor_workspace(tmp_path / "area" / "workspace")
    folder = make_target_folder(ws, POSTING)
    queue_tool.upsert(ws, folder.name, title=POSTING["title"], employer=POSTING["company"], status="ready-for-review",
                      notes="score 1")
    cfg = RunConfig(plugin_dir=ROOT, workspace=ws, max_turns=30, max_budget_usd=1.0, allowed_tools=TOOLS)
    from tests.harness.runner import run_scripted
    result = run_scripted(cfg, ASK + "\n\nNobody is available to answer questions during this run.", [])
    print(f"cost: {result.cost_usd:.2f}; final: {result.last.result_text[:300]}")
    assert not list(folder.glob("Letter - *"))
    assert not (folder / "motivation.md").exists()
    note = queue_tool.read(ws / "out" / "queue.md")[0]["notes"]
    assert "score 1" in note and re.search(r"letter needs the person", note, re.I)


def test_a_motivation_the_person_does_not_give_is_never_invented(tmp_path):
    ws, persona, folder, result, before, after, outside = run(
        tmp_path, extra=APPROVE + "If asked why this employer or why this role, say you have no particular "
                                  "reason to share and prefer not to answer.")
    assert_sound_letter(ws, persona, folder, result, before, after, outside)
    docx, _ = letters(folder)
    trace = docx[0].with_suffix(".trace.md").read_text(encoding="utf-8")
    assert not re.search(r"^-?\s*M\d+", trace, re.M), trace
