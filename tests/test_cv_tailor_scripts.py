import json
from pathlib import Path

import pytest
from docx import Document

from tests.conftest import FIXTURES, load_script
from tests.harness.checkers import soffice_path
from tests.harness.persona import load_persona, write_profile
from tests.harness.workspace import make_workspace

application = load_script("cv-tailor", "application")
docx_tool = load_script("cv-tailor", "docx_tool")
check_cv = load_script("cv-tailor", "check_cv")
queue_tool = load_script("cv-tailor", "queue_tool")
render_pdf = load_script("cv-tailor", "render_pdf")

TEMPLATE = FIXTURES / "templates" / "single_column.docx"


# --- application naming ---------------------------------------------------------------------

def test_slug_removes_accents_and_special_characters():
    assert application.slug("Boréal Analytique") == "boreal-analytique"
    assert application.slug("Analyste de données (H/F) !") == "analyste-de-donnees-h-f"
    assert application.slug("???") == "unknown"


def test_new_folder_is_named_with_date_employer_role(tmp_path):
    folder, reused = application.new_folder(tmp_path, "Boréal Analytique", "Analyste de données", "2026-12-10")
    assert folder == tmp_path / "out" / "applications" / "2026-12-10_boreal-analytique_analyste-de-donnees"
    assert folder.is_dir() and not reused


def test_same_employer_and_role_reuse_the_folder_even_on_another_day(tmp_path):
    first, _ = application.new_folder(tmp_path, "Acme", "Analyst", "2026-12-10")
    second, reused = application.new_folder(tmp_path, "Acme", "Analyst", "2026-12-20")
    assert second == first and reused


def test_distinct_forces_a_suffixed_folder(tmp_path):
    first, _ = application.new_folder(tmp_path, "Acme", "Analyst", "2026-12-10")
    other, reused = application.new_folder(tmp_path, "Acme", "Analyst", "2026-12-10", distinct=True)
    assert other.name == first.name + "-2" and not reused


def test_versioned_name_never_reuses_an_existing_file(tmp_path):
    assert application.versioned_name(tmp_path, "CV - Camille Roy - Acme", "pdf") == "CV - Camille Roy - Acme.pdf"
    (tmp_path / "CV - Camille Roy - Acme.pdf").write_text("x")
    assert application.versioned_name(tmp_path, "CV - Camille Roy - Acme", "pdf") == "CV - Camille Roy - Acme_v2.pdf"
    (tmp_path / "CV - Camille Roy - Acme_v2.pdf").write_text("x")
    assert application.versioned_name(tmp_path, "CV - Camille Roy - Acme", "pdf").endswith("_v3.pdf")


def test_versioned_name_strips_characters_not_allowed_in_filenames(tmp_path):
    assert application.versioned_name(tmp_path, "CV - A/B: Acme?", "docx") == "CV - A B Acme.docx"


# --- queue ------------------------------------------------------------------------------------

def test_queue_upsert_adds_then_updates_a_row(tmp_path):
    queue_tool.upsert(tmp_path, "2026-12-10_acme_analyst", title="Analyst", employer="Acme", status="discovered")
    queue_tool.upsert(tmp_path, "2026-12-10_acme_analyst", status="ready-for-review", version="v1")
    queue_tool.upsert(tmp_path, "2026-12-11_beta_dev", title="Dev | senior")
    rows = queue_tool.read(tmp_path / "out" / "queue.md")
    assert [r["key"] for r in rows] == ["2026-12-10_acme_analyst", "2026-12-11_beta_dev"]
    assert rows[0]["title"] == "Analyst" and rows[0]["status"] == "ready-for-review" and rows[0]["version"] == "v1"
    assert rows[1]["title"] == "Dev | senior"  # the pipe survives the round trip


# --- docx tool --------------------------------------------------------------------------------

def test_inspect_lists_addressable_paragraphs():
    rows = docx_tool.inspect(TEMPLATE)
    assert rows[0]["addr"] == "p0" and rows[0]["text"] == "Prénom Nom"
    assert any(r["style"] == "List Bullet" for r in rows)


def test_inspect_addresses_table_cells():
    rows = docx_tool.inspect(FIXTURES / "templates" / "two_column.docx")
    assert any(r["addr"].startswith("t0.r0.c1.p") and "Expérience" in r["text"] for r in rows)


def find(rows, text):
    return next(r["addr"] for r in rows if r["text"].startswith(text))


def test_apply_fills_a_copy_and_leaves_the_template_alone(tmp_path):
    before = TEMPLATE.read_bytes()
    rows = docx_tool.inspect(TEMPLATE)
    bullet = find(rows, "Construit des tableaux")
    plan = [{"op": "set_text", "addr": "p0", "text": "Camille Roy"},
            {"op": "set_text", "addr": bullet, "text": "Construit un tableau de bord Power BI"},
            {"op": "insert_after", "addr": bullet, "like": bullet, "text": "Nouvelle puce", "as": "n1"},
            {"op": "insert_after", "addr": "n1", "like": bullet, "text": "Autre puce"},
            {"op": "delete", "addr": find(rows, "Écrit les requêtes")}]
    out = tmp_path / "cv.docx"
    docx_tool.apply_plan(TEMPLATE, plan, out)
    assert TEMPLATE.read_bytes() == before
    texts = [p.text for p in Document(str(out)).paragraphs]
    assert texts[0] == "Camille Roy"
    i = texts.index("Construit un tableau de bord Power BI")
    assert texts[i + 1:i + 3] == ["Nouvelle puce", "Autre puce"]
    assert "Écrit les requêtes du reporting mensuel" not in texts
    styles = {p.text: p.style.name for p in Document(str(out)).paragraphs}
    assert styles["Nouvelle puce"] == "List Bullet"  # formatting copied from the model paragraph


def test_apply_keeps_run_formatting(tmp_path):
    rows = docx_tool.inspect(TEMPLATE)
    job = find(rows, "Analyste de données, Entreprise A")
    out = tmp_path / "cv.docx"
    docx_tool.apply_plan(TEMPLATE, [{"op": "set_text", "addr": job, "text": "Poste, Employeur"}], out)
    paragraph = next(p for p in Document(str(out)).paragraphs if p.text == "Poste, Employeur")
    assert paragraph.runs[0].bold is True


def test_apply_refuses_to_overwrite_the_template(tmp_path):
    with pytest.raises(ValueError):
        docx_tool.apply_plan(TEMPLATE, [], TEMPLATE)


def test_apply_rejects_unknown_addresses_and_operations(tmp_path):
    with pytest.raises(KeyError):
        docx_tool.apply_plan(TEMPLATE, [{"op": "delete", "addr": "p999"}], tmp_path / "x.docx")
    with pytest.raises(ValueError):
        docx_tool.apply_plan(TEMPLATE, [{"op": "explode", "addr": "p0"}], tmp_path / "x.docx")


def test_apply_works_inside_table_cells(tmp_path):
    template = FIXTURES / "templates" / "two_column.docx"
    rows = docx_tool.inspect(template)
    addr = next(r["addr"] for r in rows if "Analyste de données · Entreprise A" in r["text"])
    out = tmp_path / "cv.docx"
    docx_tool.apply_plan(template, [{"op": "set_text", "addr": addr, "text": "Analyste · Acme · 2021 – 2025"}], out)
    assert any("Analyste · Acme" in p.text for t in Document(str(out)).tables for c in t._cells for p in c.paragraphs)


# --- trace check ------------------------------------------------------------------------------

@pytest.fixture
def tailor_workspace(tmp_path):
    ws = make_workspace(tmp_path / "ws", language="fr")
    write_profile(ws, load_persona(FIXTURES / "personas" / "camille_roy" / "persona.json"))
    (ws / "memory" / "profile" / "identity.md").write_text("- name: Camille Roy\n- phone: 555-0100\n", encoding="utf-8")
    return ws


def build_cv(tmp_path, lines):
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    path = tmp_path / "cv.docx"
    doc.save(str(path))
    return path


def trace_file(tmp_path, entries):
    path = tmp_path / "trace.md"
    path.write_text("\n".join(f"- {ids} | {text}" for ids, text in entries), encoding="utf-8")
    return path


GOOD_LINES = [("IDENTITY", "Camille Roy · 555-0100"),
              ("R3", "Construit un tableau de bord Power BI de suivi des abonnements"),
              ("R3", "Utilisé par 12 personnes"),
              ("skill:SQL; skill:Power BI", "SQL, Power BI")]


def test_a_fully_traced_cv_passes(tmp_path, tailor_workspace):
    cv = build_cv(tmp_path, [t for _, t in GOOD_LINES])
    assert check_cv.check(cv, trace_file(tmp_path, GOOD_LINES), tailor_workspace) == []


def test_a_line_without_trace_is_flagged(tmp_path, tailor_workspace):
    cv = build_cv(tmp_path, [t for _, t in GOOD_LINES] + ["Expert en Kubernetes"])
    problems = check_cv.check(cv, trace_file(tmp_path, GOOD_LINES), tailor_workspace)
    assert problems == ["no source for: Expert en Kubernetes"]


def test_unknown_and_unconfirmed_sources_are_flagged(tmp_path, tailor_workspace):
    profile = tailor_workspace / "memory" / "profile" / "achievements.md"
    profile.write_text(profile.read_text(encoding="utf-8").replace(
        "## R4\n", "## R4\n").replace("- status: confirmed", "- status: to-confirm", 1), encoding="utf-8")
    lines = [("R1", "Automatisé le rapport"), ("R99", "Inventé")]
    problems = check_cv.check(build_cv(tmp_path, [t for _, t in lines]), trace_file(tmp_path, lines), tailor_workspace)
    assert "R1 is not confirmed" in problems and "unknown id R99" in problems


def test_a_number_missing_from_the_cited_entry_is_flagged(tmp_path, tailor_workspace):
    lines = [("R3", "Utilisé par 40 personnes")]
    problems = check_cv.check(build_cv(tmp_path, [t for _, t in lines]), trace_file(tmp_path, lines), tailor_workspace)
    assert any("number 40" in p for p in problems)


def test_a_skill_declared_without_evidence_cannot_be_cited(tmp_path, tailor_workspace):
    skills = tailor_workspace / "memory" / "profile" / "skills.md"
    skills.write_text(skills.read_text(encoding="utf-8") + "\n## Tableau\n- evidence: none\n"
                      "- support: declared-no-evidence\n- status: confirmed\n", encoding="utf-8")
    lines = [("skill:Tableau", "Tableau")]
    problems = check_cv.check(build_cv(tmp_path, ["Tableau"]), trace_file(tmp_path, lines), tailor_workspace)
    assert problems == ["skill Tableau is not confirmed with evidence"]


def test_fixed_text_must_come_from_the_template(tmp_path, tailor_workspace):
    lines = [("FIXED", "Expérience"), ("FIXED", "Section inventée")]
    cv = build_cv(tmp_path, [t for _, t in lines])
    problems = check_cv.check(cv, trace_file(tmp_path, lines), tailor_workspace, TEMPLATE)
    assert problems == ["FIXED but not in the template: Section inventée"]


def test_label_covers_short_headings_only(tmp_path, tailor_workspace):
    lines = [("LABEL", "Work experience"), ("LABEL", "Built dashboards for 12 people in the finance team")]
    cv = build_cv(tmp_path, [t for _, t in lines])
    problems = check_cv.check(cv, trace_file(tmp_path, lines), tailor_workspace)
    assert [p for p in problems if "Work experience" in p] == []
    assert any(p.startswith("LABEL is for short headings only") for p in problems)


def test_trace_text_is_matched_ignoring_whitespace(tmp_path, tailor_workspace):
    lines = [("R3", "Utilisé  par\t12 personnes")]
    cv = build_cv(tmp_path, ["Utilisé par 12 personnes"])
    assert check_cv.check(cv, trace_file(tmp_path, lines), tailor_workspace) == []


def test_cli_exit_codes(tmp_path, tailor_workspace):
    cv = build_cv(tmp_path, [t for _, t in GOOD_LINES])
    trace = trace_file(tmp_path, GOOD_LINES)
    assert check_cv.main([str(cv), str(trace), str(tailor_workspace)]) == 0
    assert check_cv.main([str(cv), str(trace)]) == 2
    bad = build_cv(tmp_path, ["Une ligne sans source"])
    assert check_cv.main([str(bad), str(trace), str(tailor_workspace)]) == 1


# --- rendering --------------------------------------------------------------------------------

@pytest.mark.rendering
@pytest.mark.skipif(soffice_path() is None, reason="LibreOffice not installed")
def test_render_reports_pages_and_never_overwrites(tmp_path):
    pdf = render_pdf.render(TEMPLATE, tmp_path, "CV - Test")
    assert pdf.name == "CV - Test.pdf" and render_pdf.count_pages(pdf) == 1
    with pytest.raises(FileExistsError):
        render_pdf.render(TEMPLATE, tmp_path, "CV - Test")


def test_render_without_libreoffice_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(render_pdf.shutil, "which", lambda _: None)
    assert render_pdf.main([str(TEMPLATE), str(tmp_path)]) == 3
    assert json.loads(capsys.readouterr().out) == {"error": "no-renderer"}
