#!/usr/bin/env python3
"""Check that every line of a cover letter has a source and that its form respects the limits.

    check_letter.py LETTER.docx TRACE.md WORKSPACE --folder TARGET_FOLDER [--today YYYY-MM-DD]

TRACE.md has one line per paragraph of the letter:   ids | exact text of the paragraph
    ids: R1, E2, D1 (confirmed fact base entries), skill:Python, IDENTITY (contact details),
         M1 (a motivation statement the person gave, kept in TARGET_FOLDER/motivation.md),
         DATE (today's date), FORMULA (a salutation or closing: at most 12 words, no digits).
Rules: every paragraph has a trace line; every id exists and is confirmed (or comes from the person);
every number appears in the cited entries; a skill without evidence cannot be cited; the body (the
paragraphs that cite facts or motivation) has at most 3 paragraphs and 250 words.
Exit code 1 and one line per violation when something is wrong.
"""

import datetime
import importlib.util
import re
import sys
from pathlib import Path

MAX_BODY_PARAGRAPHS = 3
MAX_BODY_WORDS = 250
FACT_ID = re.compile(r"^(R|E|D)\d+$")
MOTIVATION_ID = re.compile(r"^M\d+$")


def _load_check_cv():
    path = Path(__file__).resolve().parent.parent.parent / "cv-tailor" / "scripts" / "check_cv.py"
    spec = importlib.util.spec_from_file_location("check_cv", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_cv = _load_check_cv()


def check(letter: Path, trace: Path, workspace: Path, folder: Path, today: datetime.date | None = None) -> list[str]:
    today = today or datetime.date.today()
    base = Path(workspace) / "memory" / "profile"
    facts = check_cv.load_facts(workspace)
    skills = check_cv.parse_entries((base / "skills.md").read_text(encoding="utf-8")) if (base / "skills.md").exists() else {}
    identity = (base / "identity.md").read_text(encoding="utf-8") if (base / "identity.md").exists() else ""
    motivation_file = Path(folder) / "motivation.md"
    motivations = check_cv.parse_entries(motivation_file.read_text(encoding="utf-8")) if motivation_file.exists() else {}
    date_numbers = {str(today.year), str(today.month), str(today.day), f"{today.month:02d}", f"{today.day:02d}"}

    trace_map: dict[str, list[str]] = {}
    for line in trace.read_text(encoding="utf-8").splitlines():
        line = line.strip().lstrip("-").strip()
        if "|" in line:
            ids, text = line.split("|", 1)
            trace_map[check_cv.norm(text)] = [i.strip() for i in ids.replace(";", ",").split(",") if i.strip()]

    problems: list[str] = []
    body_paragraphs = body_words = 0
    for text in check_cv.docx_paragraphs(letter):
        ids = trace_map.get(text)
        if ids is None:
            problems.append(f"no source for: {text[:80]}")
            continue
        allowed: set[str] = set()
        is_body = False
        for ident in ids:
            if ident == "DATE":
                allowed |= date_numbers
            elif ident == "FORMULA":
                if len(text.split()) > 12 or check_cv.numbers(text):
                    problems.append(f"FORMULA is for short salutations and closings only: {text[:80]}")
            elif ident == "IDENTITY":
                allowed |= check_cv.numbers(identity)
            elif ident.startswith("skill:"):
                is_body = True
                name = ident[len("skill:"):]
                s = skills.get(name)
                if s is None:
                    problems.append(f"unknown skill {name}")
                elif s.get("status") != "confirmed" or s.get("support") != "supported":
                    problems.append(f"skill {name} is not confirmed with evidence")
            elif MOTIVATION_ID.match(ident):
                is_body = True
                entry = motivations.get(ident)
                if entry is None:
                    problems.append(f"unknown motivation statement {ident}")
                else:
                    if "person" not in entry.get("source", ""):
                        problems.append(f"{ident} does not come from the person")
                    allowed |= check_cv.numbers(" ".join(entry.values()))
            elif FACT_ID.match(ident):
                is_body = True
                if ident not in facts:
                    problems.append(f"unknown id {ident}")
                else:
                    if facts[ident].get("status") != "confirmed":
                        problems.append(f"{ident} is not confirmed")
                    allowed |= check_cv.numbers(" ".join(facts[ident].values()))
            else:
                problems.append(f"unknown id {ident}")
        for n in sorted(check_cv.numbers(text) - allowed):
            problems.append(f"number {n} is not in the cited entries: {text[:80]}")
        if is_body:
            body_paragraphs += 1
            body_words += len(text.split())
    if body_paragraphs > MAX_BODY_PARAGRAPHS:
        problems.append(f"{body_paragraphs} body paragraphs, the limit is {MAX_BODY_PARAGRAPHS}")
    if body_words > MAX_BODY_WORDS:
        problems.append(f"{body_words} words in the body, the limit is {MAX_BODY_WORDS}")
    return problems


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    opts = {}
    for flag in ("--folder", "--today"):
        if flag in argv:
            i = argv.index(flag)
            opts[flag] = argv[i + 1]
            argv = argv[:i] + argv[i + 2:]
    if len(argv) != 3 or "--folder" not in opts:
        print(__doc__)
        return 2
    today = datetime.date.fromisoformat(opts["--today"]) if "--today" in opts else None
    problems = check(Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(opts["--folder"]), today)
    print("\n".join(problems) if problems else "ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
