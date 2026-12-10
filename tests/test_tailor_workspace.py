import re

import pytest

from tests.conftest import load_script
from tests.harness.tailor import make_tailor_workspace
from tests.harness import profile as prof

docx_tool = load_script("cv-tailor", "docx_tool")


@pytest.mark.parametrize("template", ["single_column", "two_column", "dense"])
def test_every_address_in_a_template_map_exists(tmp_path, template):
    ws, _ = make_tailor_workspace(tmp_path / "ws", template=template)
    text = (ws / "memory" / "template-map.md").read_text(encoding="utf-8")
    assert f"memory/templates/{template}.docx" in text
    addrs = {r["addr"] for r in docx_tool.inspect(ws / "memory" / "templates" / f"{template}.docx")}
    for value in re.findall(r"^- (?:addresses|heading|entry_title|entry_bullet|present): (.+?)(?:\s+#.*)?$", text, re.M):
        for part in re.split(r"\.\.", value):
            for token in re.findall(r"t\d+\.r\d+\.c\d+\.p\d+|p\d+", part):
                assert token in addrs, f"{template}: {token} is not in the template"


def test_workspace_has_a_valid_confirmed_fact_base(tmp_path):
    ws, persona = make_tailor_workspace(tmp_path / "ws")
    profile = prof.load_profile(ws)
    assert prof.check_schema(profile) == []
    assert all(a.get("status") == "confirmed" for a in profile.achievements)
    assert "Camille Roy" in (ws / "memory" / "profile" / "identity.md").read_text(encoding="utf-8")
