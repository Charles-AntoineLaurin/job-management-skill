#!/usr/bin/env python3
"""Check a template map against the template it describes. Needs python-docx.

    validate_map.py WORKSPACE

Verifies that memory/template-map.md names an existing template, gives a language and a whole number
of pages, and that every address it mentions exists in the template. Prints one line per problem, or
"ok". Exit code 1 when something is wrong.
"""

import importlib.util
import re
import sys
from pathlib import Path

ADDRESS = re.compile(r"t\d+\.r\d+\.c\d+\.p\d+|p\d+")


def load_docx_tool():
    path = Path(__file__).resolve().parent.parent.parent / "cv-tailor" / "scripts" / "docx_tool.py"
    spec = importlib.util.spec_from_file_location("docx_tool", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate(workspace: Path) -> list[str]:
    workspace = Path(workspace)
    map_path = workspace / "memory" / "template-map.md"
    if not map_path.exists():
        return ["memory/template-map.md does not exist"]
    text = map_path.read_text(encoding="utf-8")
    header = {m.group(1): m.group(2).strip() for m in re.finditer(r"^- ([a-z_]+):\s*(.*?)(?:\s+#.*)?$", text.split("\n## ")[0], re.M)}
    problems = []
    template = workspace / header.get("file", "")
    if not header.get("file"):
        return ["the map has no 'file' line"]
    if not template.is_file():
        return [f"template {header['file']} does not exist"]
    if not header.get("language"):
        problems.append("the map has no 'language' line")
    if not re.fullmatch(r"[1-9]\d*", header.get("max_pages", "")):
        problems.append("max_pages must be a whole number of at least 1")
    if "min_font_pt" in header and not re.fullmatch(r"[1-9]\d*", header["min_font_pt"]):
        problems.append("min_font_pt must be a whole number")
    known = {r["addr"] for r in load_docx_tool().inspect(template)}
    sections = text.split("\n## ")[1:]
    if not sections:
        problems.append("the map has no sections")
    for section in sections:
        for line in section.splitlines()[1:]:
            m = re.match(r"^- (addresses|heading|entry_title|entry_bullet|present):\s*(.+?)(?:\s+#.*)?$", line)
            if m:
                for token in ADDRESS.findall(m.group(2)):
                    if token not in known:
                        problems.append(f"{token} is not in the template ({line.strip()})")
    return problems


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    problems = validate(Path(argv[0]))
    print("\n".join(problems) if problems else "ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
