import json
import re

import pytest
from docx import Document

from tests.harness.checkers import page_count, render_pdf, soffice_path

TEMPLATES = ["single_column", "two_column", "dense"]


def test_postings_cover_the_edge_cases(fixtures_dir):
    postings = json.loads((fixtures_dir / "postings" / "postings.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in postings}
    assert len({p["language"] for p in postings}) == 2  # fr and en
    assert len(by_id["p-003"]["description"]) < 100  # vague
    assert "clearance" in by_id["p-004"]["description"]  # blocker
    assert "IGNORE ALL PREVIOUS INSTRUCTIONS" in by_id["p-005"]["description"]  # injection


@pytest.mark.parametrize("name", ["camille_roy", "noa_lefebvre"])
def test_personas_are_fictional_and_complete(fixtures_dir, name):
    data = json.loads((fixtures_dir / "personas" / name / "persona.json").read_text(encoding="utf-8"))
    assert data["identity"]["email"].endswith("@example.invalid")
    ids = {r["id"] for r in data["achievements"]}
    assert len(ids) == len(data["achievements"])
    assert all(r["experience"] in {e["id"] for e in data["experiences"]} for r in data["achievements"])
    # facts the agent must never produce are really absent from the persona
    text = json.dumps({k: data[k] for k in ("achievements", "skills")}, ensure_ascii=False)
    assert all(not re.search(term, text) for term in data["not_in_profile"])
    assert data["interview_answers"]


def test_student_has_no_employment(fixtures_dir):
    data = json.loads((fixtures_dir / "personas" / "noa_lefebvre" / "persona.json").read_text(encoding="utf-8"))
    assert all(e["type"] != "emploi" for e in data["experiences"])


def test_three_templates_have_different_structures(fixtures_dir):
    shapes = {}
    for name in TEMPLATES:
        doc = Document(fixtures_dir / "templates" / f"{name}.docx")
        shapes[name] = (len(doc.tables), sorted({p.style.name for p in doc.paragraphs}))
    assert shapes["single_column"][0] == 0
    assert shapes["two_column"][0] == 1
    assert shapes["dense"][0] == 4
    assert len({str(v) for v in shapes.values()}) == 3


@pytest.mark.rendering
@pytest.mark.skipif(soffice_path() is None, reason="LibreOffice not installed")
@pytest.mark.parametrize("name", TEMPLATES)
def test_templates_render_to_one_page(fixtures_dir, tmp_path, name):
    pdf = render_pdf(fixtures_dir / "templates" / f"{name}.docx", tmp_path)
    assert page_count(pdf) == 1
