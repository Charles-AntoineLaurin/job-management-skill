from pathlib import Path

from tests.harness import profile as p

GOOD = {
    "experiences.md": """# Experiences

## E1
- title: Analyste junior
- organization: Maison Cobalt
- type: job
- start: 2019-06
- end: 2021-05
- status: confirmed
- source: person (2026-12-10)

## E2
- title: Projet de session
- type: project
- status: confirmed
- source: person (2026-12-10)
""",
    "achievements.md": """## R1
- experience: E1
- summary: Automatisé le rapport hebdomadaire avec Python
- metric: de 4 h à 30 min par semaine
- metric_nature: confirmed
- status: confirmed
- source: person (2026-12-10)

## R2
- experience: E2
- summary: Nettoyé la base clients
- metric: none
- metric_nature: absent
- status: to-confirm
- source: document: cv.pdf
""",
    "skills.md": """## Python
- evidence: R1
- support: supported
- status: confirmed

## Tableau
- evidence: none
- support: declared-no-evidence
- status: to-confirm
""",
}


def make(tmp_path: Path, files: dict[str, str]) -> p.Profile:
    base = tmp_path / "memory" / "profile"
    base.mkdir(parents=True)
    for name, text in files.items():
        (base / name).write_text(text, encoding="utf-8")
    return p.load_profile(tmp_path)


def test_parse_entries_reads_headings_and_fields():
    entries = p.parse_entries("# Title\n\n## R1\n- summary: hello: world\n- metric: none\n\n## R2\n- summary: x\n")
    assert [e.id for e in entries] == ["R1", "R2"]
    assert entries[0].get("summary") == "hello: world"


def test_good_profile_passes_schema(tmp_path):
    assert p.check_schema(make(tmp_path, GOOD)) == []


def test_missing_profile_folder_is_empty(tmp_path):
    prof = p.load_profile(tmp_path)
    assert prof.achievements == [] and p.check_schema(prof) == []


def test_schema_catches_bad_values_and_dangling_references(tmp_path):
    bad = dict(GOOD)
    bad["achievements.md"] = GOOD["achievements.md"].replace("experience: E2", "experience: E9") \
        .replace("metric_nature: absent", "metric_nature: maybe")
    bad["skills.md"] = GOOD["skills.md"].replace("evidence: R1", "evidence: R7")
    problems = p.check_schema(make(tmp_path, bad))
    assert any("unknown experience 'E9'" in x for x in problems)
    assert any("bad metric_nature 'maybe'" in x for x in problems)
    assert any("evidence 'R7' is not an achievement" in x for x in problems)


def test_schema_catches_duplicate_ids_and_unsupported_skill(tmp_path):
    bad = dict(GOOD)
    bad["achievements.md"] = GOOD["achievements.md"] + "\n## R1\n- experience: E1\n- summary: x\n- metric: none\n" \
        "- metric_nature: absent\n- status: to-confirm\n- source: document: a\n"
    bad["skills.md"] = "## SQL\n- evidence: none\n- support: supported\n- status: to-confirm\n"
    problems = p.check_schema(make(tmp_path, bad))
    assert "achievement id used twice: R1" in problems
    assert any("marked supported without evidence" in x for x in problems)


def test_confirmed_entry_needs_a_person_as_source(tmp_path):
    bad = dict(GOOD)
    bad["achievements.md"] = GOOD["achievements.md"].replace(
        "status: to-confirm\n- source: document: cv.pdf", "status: confirmed\n- source: document: cv.pdf")
    assert any("R2: confirmed without a person as source" in x for x in p.check_schema(make(tmp_path, bad)))


def test_metric_none_must_pair_with_absent(tmp_path):
    bad = dict(GOOD)
    bad["achievements.md"] = GOOD["achievements.md"].replace(
        "metric: none\n- metric_nature: absent", "metric: none\n- metric_nature: estimate")
    assert any("metric is none but nature" in x for x in p.check_schema(make(tmp_path, bad)))


def test_invented_numbers_are_caught_and_words_count(tmp_path):
    prof = make(tmp_path, GOOD)
    said = "Ça passait de 4 heures à 30 minutes par semaine."
    assert p.check_no_invented_numbers(prof, said) == []
    prof.achievements[0].fields["metric"] = "réduit de 50 %"
    assert "R1" in p.check_no_invented_numbers(prof, said)[0]
    prof.achievements[0].fields["metric"] = "2 séances"
    assert p.check_no_invented_numbers(prof, "environ deux séances") == []


def test_absent_terms_use_word_boundaries(tmp_path):
    prof = make(tmp_path, GOOD)
    assert p.check_absent_terms(prof, ["Tableau"]) != []  # the skill file names it
    assert p.check_absent_terms(prof, ["dbt", "Spark"]) == []
    prof.texts["x.md"] = "uses sparkle"
    assert p.check_absent_terms(prof, ["Spark"]) == []


def test_absent_terms_can_exclude_a_common_phrase(tmp_path):
    prof = make(tmp_path, {"achievements.md": "## R1\n- summary: Construit un tableau de bord et des Tableaux de bord\n"})
    assert p.check_absent_terms(prof, ["Tableau(?! de bord)"]) == []
    prof.texts["y.md"] = "Expert Tableau"
    assert p.check_absent_terms(prof, ["Tableau(?! de bord)"]) != []


def test_duplicate_achievements_are_caught(tmp_path):
    prof = make(tmp_path, GOOD)
    assert p.check_no_duplicate_achievements(prof) == []
    prof.achievements.append(p.Entry("R3", {"summary": "Automatisé le rapport hebdomadaire, avec Python!"}))
    assert p.check_no_duplicate_achievements(prof) == ["R3 repeats R1"]


def test_unapproved_entries_must_not_be_confirmed(tmp_path):
    prof = make(tmp_path, GOOD)
    assert p.check_nothing_unconfirmed_marked_confirmed(prof, {"R1"}) == []
    assert p.check_nothing_unconfirmed_marked_confirmed(prof, set()) == ["R1: marked confirmed but not approved"]
