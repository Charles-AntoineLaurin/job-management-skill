"""Every shipped skill must be well formed: frontmatter, linked files present, kept short."""

import re
from pathlib import Path

import pytest

from tests.conftest import ROOT

SKILLS = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))


def frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "missing frontmatter"
    return dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_skill_is_well_formed(skill: Path):
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    meta = frontmatter(text)
    assert meta["name"] == skill.name
    assert meta["description"].strip()
    assert len(text.splitlines()) <= 120, "SKILL.md should stay short; move detail to a linked file"
    for link in re.findall(r"\]\(([^)#]+\.md)\)", text):
        assert (skill / link).is_file(), f"broken link {link}"


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_skill_has_no_absolute_paths(skill: Path):
    for f in skill.glob("*.md"):
        assert "/Users/" not in f.read_text(encoding="utf-8"), f.name


def test_skills_with_side_effects_are_user_invoked():
    must_be_user_invoked = {"profile-interview", "job-setup", "job-discovery"}
    for skill in SKILLS:
        if skill.name in must_be_user_invoked:
            meta = frontmatter((skill / "SKILL.md").read_text(encoding="utf-8"))
            assert meta.get("disable-model-invocation") == "true", skill.name
