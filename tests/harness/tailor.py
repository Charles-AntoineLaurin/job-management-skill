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
