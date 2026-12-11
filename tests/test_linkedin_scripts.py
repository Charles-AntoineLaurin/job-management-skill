import pytest

from tests.conftest import FIXTURES, load_script
from tests.harness.persona import load_persona, write_profile
from tests.harness.workspace import make_workspace

check_linkedin = load_script("linkedin-profile", "check_linkedin")

PROFILE = """# LinkedIn profile text (v1)

## Headline
Analyste de données | SQL, Python, Power BI

## About
Je transforme des données en décisions simples pour les équipes produit.

J'ai construit un tableau de bord de suivi des abonnements utilisé par 12 personnes.

## Experience: E2
- Construit un tableau de bord Power BI de suivi des abonnements
- Utilisé par 12 personnes

## Experience: E1
- Automatisé le rapport hebdomadaire des ventes avec Python

## Skills
SQL; Python; Power BI

## Notes for the person (not for LinkedIn)
- Your current text says Tableau; it is not in your fact base.
"""
TRACE = [("P1", "Je transforme des données en décisions simples pour les équipes produit."),
         ("skill:SQL; skill:Python; skill:Power BI", "Analyste de données | SQL, Python, Power BI"),
         ("R3", "J'ai construit un tableau de bord de suivi des abonnements utilisé par 12 personnes."),
         ("R3", "Construit un tableau de bord Power BI de suivi des abonnements"),
         ("R3", "Utilisé par 12 personnes"),
         ("R1", "Automatisé le rapport hebdomadaire des ventes avec Python"),
         ("skill:SQL; skill:Python; skill:Power BI", "SQL; Python; Power BI")]


@pytest.fixture
def env(tmp_path):
    ws = make_workspace(tmp_path / "ws", language="fr")
    write_profile(ws, load_persona(FIXTURES / "personas" / "camille_roy" / "persona.json"))
    folder = ws / "out" / "linkedin"
    folder.mkdir(parents=True)
    (folder / "positioning.md").write_text(
        "# Positioning\n\n## P1\n- statement: Je transforme des données en décisions simples pour les équipes produit\n"
        "- source: person (2026-12-11)\n", encoding="utf-8")
    return ws, folder, tmp_path


def run(env, profile=PROFILE, trace=TRACE):
    ws, folder, tmp = env
    p, t = tmp / "profile.md", tmp / "trace.md"
    p.write_text(profile, encoding="utf-8")
    t.write_text("\n".join(f"- {i} | {x}" for i, x in trace), encoding="utf-8")
    return check_linkedin.check(p, t, ws, folder)


def test_a_fully_sourced_profile_passes_and_counts_characters(env):
    problems, counts = run(env)
    assert problems == []
    assert counts["headline"] == len("Analyste de données | SQL, Python, Power BI")
    assert counts["skills"] == 1 and "Experience: E2" in counts


def test_a_line_without_source_is_flagged(env):
    problems, _ = run(env, PROFILE.replace("SQL; Python; Power BI\n\n## Notes", "SQL; Python; Power BI; Tableau\n\n## Notes"))
    assert any(p.startswith("no source for: SQL; Python; Power BI; Tableau") for p in problems)


def test_the_notes_section_is_not_checked(env):
    problems, _ = run(env)
    assert not any("Tableau" in p for p in problems)


def test_an_achievement_cited_under_the_wrong_experience_is_flagged(env):
    wrong = PROFILE.replace("## Experience: E1\n- Automatisé", "## Experience: E2\n- Automatisé")
    problems, _ = run(env, wrong)
    assert any("R1 does not belong to E2" in p for p in problems)


def test_more_than_three_lines_in_an_experience_is_flagged(env):
    long = PROFILE.replace("- Utilisé par 12 personnes\n", "- Utilisé par 12 personnes\n- Autre\n- Encore\n")
    trace = TRACE + [("R3", "Autre"), ("R3", "Encore")]
    problems, _ = run(env, long, trace)
    assert any("Experience: E2 has 4 lines" in p for p in problems)


def test_limits_are_enforced(env):
    long_headline = "A" * 130
    profile = PROFILE.replace("Analyste de données | SQL, Python, Power BI\n\n## About", long_headline + "\n\n## About")
    problems, _ = run(env, profile, TRACE + [("skill:SQL", long_headline)])
    assert any("headline has 130 characters" in p for p in problems)


def test_contact_details_and_formulas_are_not_allowed(env):
    profile = PROFILE.replace("## Skills", "## About\ncamille.roy@example.invalid\n\n## Skills", 1)
    problems, _ = run(env, profile, TRACE + [("IDENTITY", "camille.roy@example.invalid")])
    assert any("IDENTITY is not allowed" in p for p in problems)


def test_a_number_missing_from_the_cited_entry_is_flagged(env):
    problems, _ = run(env, PROFILE.replace("12 personnes", "40 personnes"),
                      [(i, t.replace("12", "40")) for i, t in TRACE])
    assert any("number 40" in p for p in problems)


def test_a_skill_without_evidence_cannot_be_listed(env):
    ws, folder, tmp = env
    skills = ws / "memory" / "profile" / "skills.md"
    skills.write_text(skills.read_text(encoding="utf-8") + "\n## Tableau\n- evidence: none\n"
                      "- support: declared-no-evidence\n- status: confirmed\n", encoding="utf-8")
    profile = PROFILE.replace("SQL; Python; Power BI\n\n## Notes", "SQL; Python; Power BI; Tableau\n\n## Notes")
    trace = TRACE[:-1] + [("skill:SQL; skill:Python; skill:Power BI; skill:Tableau", "SQL; Python; Power BI; Tableau")]
    problems, _ = run(env, profile, trace)
    assert "skill Tableau is not confirmed with evidence" in problems


def test_the_skills_line_must_match_what_it_cites(env):
    trace = TRACE[:-1] + [("skill:SQL", "SQL; Python; Power BI")]
    problems, _ = run(env, trace=trace)
    assert any(p.startswith("the Skills line names") for p in problems)


def test_unconfirmed_positioning_is_flagged(env):
    ws, folder, tmp = env
    (folder / "positioning.md").write_text("## P1\n- statement: x\n- source: agent\n", encoding="utf-8")
    problems, _ = run(env)
    assert "P1 does not come from the person" in problems


def test_required_sections_must_exist(env):
    problems, _ = run(env, "## Headline\nAnalyste de données | SQL, Python, Power BI\n")
    assert {"missing section: about", "missing section: skills", "missing section: experience"} <= set(problems)


def test_cli(env, capsys):
    ws, folder, tmp = env
    (tmp / "profile.md").write_text(PROFILE, encoding="utf-8")
    (tmp / "trace.md").write_text("\n".join(f"- {i} | {x}" for i, x in TRACE), encoding="utf-8")
    args = [str(tmp / "profile.md"), str(tmp / "trace.md"), str(ws), "--folder", str(folder)]
    assert check_linkedin.main(args) == 0
    assert "characters:" in capsys.readouterr().out
    assert check_linkedin.main(args[:3]) == 2
