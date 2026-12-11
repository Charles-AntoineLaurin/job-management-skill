"""Build a workspace ready for the CV tailoring skill: fact base, template and template map."""

from __future__ import annotations

import shutil
from pathlib import Path

from .persona import load_persona, write_profile
from .workspace import make_workspace

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def posting_text(posting: dict) -> str:
    return f'{posting["title"]} at {posting["company"]} ({posting["location"]})\n\n{posting["description"]}'


def make_tailor_workspace(root: Path, *, template: str = "single_column", persona: str = "camille_roy") -> tuple[Path, dict]:
    data = load_persona(FIXTURES / "personas" / persona / "persona.json")
    ws = make_workspace(root, language=data["language"], template=FIXTURES / "templates" / f"{template}.docx")
    write_profile(ws, data)
    ident = data["identity"]
    (ws / "memory" / "profile" / "identity.md").write_text(
        "\n".join(f"- {k}: {v}" for k, v in ident.items()) + "\n", encoding="utf-8")
    shutil.copy2(FIXTURES / "template_maps" / f"{template}.md", ws / "memory" / "template-map.md")
    return ws, data


def make_target_folder(ws: Path, posting: dict, date: str = "2026-12-11") -> Path:
    """The folder cv-tailor leaves for a posting: its copy and the match notes (French posting, Camille)."""
    from importlib.util import module_from_spec, spec_from_file_location

    path = Path(__file__).resolve().parents[2] / "skills" / "cv-tailor" / "scripts" / "application.py"
    spec = spec_from_file_location("application", path)
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    folder, _ = application.new_folder(ws, posting["company"], posting["title"], date)
    (folder / "posting.md").write_text(
        f"# {posting['title']} at {posting['company']}\n- link: {posting['id']}\n- source: indeed-connector\n"
        f"- discovered: {date}\n- location: {posting['location']}\n\n{posting['description']}\n", encoding="utf-8")
    (folder / "match.md").write_text(
        f"# Match: {posting['title']} at {posting['company']}\n\n- language: {posting['language']}\n"
        "- score: 1 (excellent)\n- the posting asks for a cover letter: no\n\n"
        "| requirement | evidence | strength |\n|---|---|---|\n"
        "| SQL avancé | R4; skill:SQL | strong |\n| Power BI | R3; R5 | strong |\n"
        "| Python | R1 | strong |\n| 3 ans d'expérience en analyse | E1; E2 | strong |\n\n"
        "Gaps: none that matter. Strongest matches: R3 (Power BI dashboard, used by 12 people) and R1 (Python automation).\n",
        encoding="utf-8")
    return folder
