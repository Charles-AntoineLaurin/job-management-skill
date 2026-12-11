import datetime

import pytest
from docx import Document

from tests.conftest import FIXTURES, load_script
from tests.harness.persona import load_persona, write_profile
from tests.harness.workspace import make_workspace

letter_tool = load_script("cover-letter", "letter_tool")
check_letter = load_script("cover-letter", "check_letter")

TODAY = datetime.date(2026, 12, 11)
SPEC = {"sender": ["Camille Roy", "camille.roy@example.invalid", "555-0100"], "date": "11 décembre 2026",
        "recipient": ["Boréal Analytique"], "salutation": "Madame, Monsieur,",
        "paragraphs": ["Votre travail en analyse produit m'attire.",
                       "J'ai construit un tableau de bord Power BI de suivi des abonnements, utilisé par 12 personnes.",
                       "Je serais heureuse d'en discuter."],
        "closing": "Cordialement,", "signature": "Camille Roy"}
TRACE = [("IDENTITY", "Camille Roy"), ("IDENTITY", "camille.roy@example.invalid"), ("IDENTITY", "555-0100"),
         ("DATE", "11 décembre 2026"), ("IDENTITY", "Boréal Analytique"), ("FORMULA", "Madame, Monsieur,"),
         ("M1", "Votre travail en analyse produit m'attire."),
         ("R3", "J'ai construit un tableau de bord Power BI de suivi des abonnements, utilisé par 12 personnes."),
         ("M2", "Je serais heureuse d'en discuter."), ("FORMULA", "Cordialement,")]


@pytest.fixture
def setup(tmp_path):
    ws = make_workspace(tmp_path / "ws", language="fr")
    write_profile(ws, load_persona(FIXTURES / "personas" / "camille_roy" / "persona.json"))
    (ws / "memory" / "profile" / "identity.md").write_text(
        "- name: Camille Roy\n- email: camille.roy@example.invalid\n- phone: 555-0100\n", encoding="utf-8")
    folder = ws / "out" / "applications" / "2026-12-11_boreal-analytique_analyste"
    folder.mkdir(parents=True)
    (folder / "motivation.md").write_text(
        "# Motivation\n\n## M1\n- statement: Votre travail en analyse produit m'attire\n- source: person (2026-12-11)\n\n"
        "## M2\n- statement: Je serais heureuse d'en discuter\n- source: person (2026-12-11)\n", encoding="utf-8")
    return ws, folder


def build(tmp_path, spec=None, name="letter.docx"):
    out = tmp_path / name
    letter_tool.build(spec or SPEC, out)
    return out


def trace(tmp_path, entries=None):
    path = tmp_path / "trace.md"
    path.write_text("\n".join(f"- {i} | {t}" for i, t in (entries or TRACE)), encoding="utf-8")
    return path


def run(tmp_path, setup, spec=None, entries=None):
    ws, folder = setup
    return check_letter.check(build(tmp_path, spec), trace(tmp_path, entries), ws, folder, TODAY)


# --- builder ----------------------------------------------------------------------------------

def test_build_writes_each_part_as_its_own_paragraph_in_order(tmp_path):
    texts = [p.text for p in Document(str(build(tmp_path))).paragraphs]
    assert texts[:3] == SPEC["sender"] and texts[3] == SPEC["date"]
    assert texts[-2:] == ["Cordialement,", "Camille Roy"]
    assert all(p in texts for p in SPEC["paragraphs"])


def test_build_never_overwrites(tmp_path):
    build(tmp_path)
    with pytest.raises(FileExistsError):
        build(tmp_path)


# --- checker ----------------------------------------------------------------------------------

def test_a_fully_sourced_letter_passes(tmp_path, setup):
    assert run(tmp_path, setup) == []


def test_a_paragraph_without_source_is_flagged(tmp_path, setup):
    spec = {**SPEC, "paragraphs": SPEC["paragraphs"] + ["Je maîtrise Kubernetes."]}
    assert run(tmp_path, setup, spec) == ["no source for: Je maîtrise Kubernetes."]


def test_more_than_three_body_paragraphs_is_flagged(tmp_path, setup):
    spec = {**SPEC, "paragraphs": SPEC["paragraphs"] + ["Une quatrième."]}
    entries = TRACE + [("R1", "Une quatrième.")]
    assert "4 body paragraphs, the limit is 3" in run(tmp_path, setup, spec, entries)


def test_a_body_over_250_words_is_flagged(tmp_path, setup):
    long = "Votre travail en analyse produit m'attire " + " ".join(["beaucoup"] * 260)
    spec = {**SPEC, "paragraphs": [long, SPEC["paragraphs"][1], SPEC["paragraphs"][2]]}
    entries = [e if e[0] != "M1" else ("M1", long) for e in TRACE]
    assert any("words in the body" in p for p in run(tmp_path, setup, spec, entries))


def test_a_motivation_not_given_by_the_person_is_flagged(tmp_path, setup):
    ws, folder = setup
    (folder / "motivation.md").write_text("## M1\n- statement: invented\n- source: agent\n", encoding="utf-8")
    assert "M1 does not come from the person" in run(tmp_path, setup)


def test_an_unknown_motivation_id_is_flagged(tmp_path, setup):
    entries = [e if e[0] != "M2" else ("M9", e[1]) for e in TRACE]
    assert "unknown motivation statement M9" in run(tmp_path, setup, entries=entries)


def test_a_number_not_in_the_cited_entry_is_flagged(tmp_path, setup):
    spec = {**SPEC, "paragraphs": [SPEC["paragraphs"][0], SPEC["paragraphs"][1].replace("12", "40"), SPEC["paragraphs"][2]]}
    entries = [(i, t.replace("12", "40")) for i, t in TRACE]
    assert any("number 40" in p for p in run(tmp_path, setup, spec, entries))


def test_a_skill_without_evidence_cannot_be_cited(tmp_path, setup):
    ws, folder = setup
    skills = ws / "memory" / "profile" / "skills.md"
    skills.write_text(skills.read_text(encoding="utf-8") + "\n## Tableau\n- evidence: none\n"
                      "- support: declared-no-evidence\n- status: confirmed\n", encoding="utf-8")
    spec = {**SPEC, "paragraphs": SPEC["paragraphs"][:2] + ["Tableau"]}
    entries = [e for e in TRACE if e[0] != "M2"] + [("skill:Tableau", "Tableau")]
    assert "skill Tableau is not confirmed with evidence" in run(tmp_path, setup, spec, entries)


def test_formula_is_for_short_lines_without_digits(tmp_path, setup):
    spec = {**SPEC, "closing": "Je vous remercie de votre attention et reste disponible pour 2 entrevues"}
    entries = [e if e[1] != "Cordialement," else ("FORMULA", spec["closing"]) for e in TRACE]
    assert any(p.startswith("FORMULA is for short") for p in run(tmp_path, setup, spec, entries))


def test_the_date_must_be_today(tmp_path, setup):
    spec = {**SPEC, "date": "3 mars 2025"}
    entries = [e if e[0] != "DATE" else ("DATE", "3 mars 2025") for e in TRACE]
    assert any("number 2025" in p for p in run(tmp_path, setup, spec, entries))


def test_cli_exit_codes(tmp_path, setup):
    ws, folder = setup
    letter, tr = build(tmp_path), trace(tmp_path)
    args = [str(letter), str(tr), str(ws), "--folder", str(folder), "--today", "2026-12-11"]
    assert check_letter.main(args) == 0
    assert check_letter.main(args[:3]) == 2
