from tests.conftest import FIXTURES
from tests.harness.persona import build_prompt, load_persona


def test_prompt_holds_the_facts_but_not_the_forbidden_terms():
    persona = load_persona(FIXTURES / "personas" / "camille_roy" / "persona.json")
    prompt = build_prompt(persona, "Quel est ton parcours?")
    assert "Studio Fjord" in prompt and "Quel est ton parcours?" in prompt
    assert "in fr" in prompt
    for term in persona["not_in_profile"]:
        assert term not in prompt, term


def test_written_profile_follows_the_documented_format(tmp_path):
    from tests.harness import profile as prof
    from tests.harness.persona import write_profile

    for name in ("camille_roy", "noa_lefebvre"):
        persona = load_persona(FIXTURES / "personas" / name / "persona.json")
        ws = tmp_path / name
        write_profile(ws, persona)
        profile = prof.load_profile(ws)
        assert prof.check_schema(profile) == []
        assert len(profile.achievements) == len(persona["achievements"])
        assert prof.check_no_invented_numbers(profile, " ".join(
            a["metric"] or "" for a in persona["achievements"])) == []
