#!/usr/bin/env python3
"""Check that every line of a generated CV can be traced to confirmed facts. Needs python-docx.

    check_cv.py CV.docx TRACE.md WORKSPACE --template TEMPLATE.docx

TRACE.md has one line per paragraph of the CV:   ids | exact text of the paragraph
    ids: R1, E2, D1 (confirmed fact base entries), skill:Python (a confirmed, supported skill),
         IDENTITY (contact details from identity.md), FIXED (text that is identical in the template,
         such as section headings), LABEL (a short section heading or label, translated or reworded,
         at most 5 words and no digits).
Rules: every non-empty paragraph has a trace line; every id exists and is confirmed; every number in
the text appears in the cited entries (or the template, for FIXED); skills declared without evidence
cannot be cited. Exit code 1 and one line per violation when something is wrong.
"""

import re
import sys
from pathlib import Path

from docx import Document


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", text))


def parse_entries(text: str) -> dict[str, dict[str, str]]:
    entries, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = entries.setdefault(line[3:].strip(), {})
        elif current is not None:
            m = re.match(r"^- ([A-Za-z_]+):\s*(.*)$", line)
            if m:
                current[m.group(1)] = m.group(2).strip()
    return entries


def docx_paragraphs(path: Path) -> list[str]:
    doc = Document(str(path))
    texts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            seen = set()
            for cell in row.cells:
                if id(cell._tc) in seen:
                    continue
                seen.add(id(cell._tc))
                texts.extend(p.text for p in cell.paragraphs)
    return [norm(t) for t in texts if norm(t)]


def load_facts(workspace: Path) -> dict[str, dict[str, str]]:
    base = Path(workspace) / "memory" / "profile"
    facts = {}
    for name in ("experiences.md", "achievements.md", "education.md"):
        if (base / name).exists():
            facts.update(parse_entries((base / name).read_text(encoding="utf-8")))
    return facts


def check(cv: Path, trace: Path, workspace: Path, template: Path | None = None) -> list[str]:
    base = Path(workspace) / "memory" / "profile"
    facts = load_facts(workspace)
    skills = parse_entries((base / "skills.md").read_text(encoding="utf-8")) if (base / "skills.md").exists() else {}
    identity = (base / "identity.md").read_text(encoding="utf-8") if (base / "identity.md").exists() else ""
    template_texts = set(docx_paragraphs(template)) if template else set()

    trace_map: dict[str, list[str]] = {}
    for line in trace.read_text(encoding="utf-8").splitlines():
        line = line.strip().lstrip("-").strip()
        if "|" not in line:
            continue
        ids, text = line.split("|", 1)
        trace_map[norm(text)] = [i.strip() for i in ids.replace(";", ",").split(",") if i.strip()]

    problems = []
    for text in docx_paragraphs(cv):
        ids = trace_map.get(text)
        if ids is None:
            problems.append(f"no source for: {text[:80]}")
            continue
        allowed: set[str] = set()
        for ident in ids:
            if ident == "FIXED":
                if text not in template_texts:
                    problems.append(f"FIXED but not in the template: {text[:80]}")
                allowed |= numbers(text)
            elif ident == "LABEL":
                if len(text.split()) > 5 or numbers(text):
                    problems.append(f"LABEL is for short headings only: {text[:80]}")
            elif ident == "IDENTITY":
                allowed |= numbers(identity)
            elif ident.startswith("skill:"):
                name = ident[len("skill:"):]
                s = skills.get(name)
                if s is None:
                    problems.append(f"unknown skill {name}")
                elif s.get("status") != "confirmed" or s.get("support") != "supported":
                    problems.append(f"skill {name} is not confirmed with evidence")
            elif ident in facts:
                if facts[ident].get("status") != "confirmed":
                    problems.append(f"{ident} is not confirmed")
                allowed |= numbers(" ".join(facts[ident].values()))
            else:
                problems.append(f"unknown id {ident}")
        for n in sorted(numbers(text) - allowed):
            problems.append(f"number {n} is not in the cited entries: {text[:80]}")
    return problems


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    template = None
    if "--template" in argv:
        i = argv.index("--template")
        template = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 3:
        print(__doc__)
        return 2
    problems = check(Path(argv[0]), Path(argv[1]), Path(argv[2]), template)
    for p in problems:
        print(p)
    if not problems:
        print("ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
