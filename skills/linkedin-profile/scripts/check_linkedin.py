#!/usr/bin/env python3
"""Check a LinkedIn profile text file: every line has a source, and the limits are respected.

    check_linkedin.py PROFILE.md TRACE.md WORKSPACE --folder LINKEDIN_FOLDER

PROFILE.md sections (level-2 headings): Headline, About, "Experience: E2" (one per experience), Skills,
Education, and "Notes for the person" (ignored by this check). Every other non-empty line, with a
leading "- " removed, needs a line in TRACE.md:   ids | exact text
    ids: R1, E2, D1 (confirmed fact base entries), skill:Python (confirmed, supported skill),
         P1 (a positioning statement the person gave, kept in LINKEDIN_FOLDER/positioning.md).
Contact details (IDENTITY), formulas and motivation statements are not allowed here.
Rules: every id exists and is confirmed or comes from the person; every number appears in the cited
entries; a skill without evidence cannot be cited; an achievement cited under "Experience: E2" belongs
to E2; at most 3 bullets per experience; the Skills line names exactly the skills cited for it; the
character limits below are respected. Prints "ok" and the character counts, or one line per problem
(exit code 1).

The limits are deliberately prudent: apart from the number of skills, LinkedIn does not state them on
its help pages. Compare the counts with the counter of the LinkedIn editor.
"""

import importlib.util
import re
import sys
from pathlib import Path

LIMITS = {"headline": 120, "about": 2000, "experience": 1500}
MAX_BULLETS = 3
FACT_ID = re.compile(r"^(R|E|D)\d+$")
POSITIONING_ID = re.compile(r"^P\d+$")


def _load_check_cv():
    path = Path(__file__).resolve().parent.parent.parent / "cv-tailor" / "scripts" / "check_cv.py"
    spec = importlib.util.spec_from_file_location("check_cv", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_cv = _load_check_cv()


def parse_sections(text: str) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    for raw in text.splitlines():
        if raw.startswith("## "):
            sections.append((raw[3:].strip(), []))
        elif sections and raw.strip():
            sections[-1][1].append(re.sub(r"^-\s+", "", raw.strip()))
    return sections


def check(profile: Path, trace: Path, workspace: Path, folder: Path) -> tuple[list[str], dict[str, int]]:
    base = Path(workspace) / "memory" / "profile"
    facts = check_cv.load_facts(workspace)
    skills = check_cv.parse_entries((base / "skills.md").read_text(encoding="utf-8")) if (base / "skills.md").exists() else {}
    pos_file = Path(folder) / "positioning.md"
    positioning = check_cv.parse_entries(pos_file.read_text(encoding="utf-8")) if pos_file.exists() else {}

    trace_map: dict[str, list[str]] = {}
    for line in trace.read_text(encoding="utf-8").splitlines():
        line = line.strip().lstrip("-").strip()
        if "|" in line:
            ids, text = line.split("|", 1)
            trace_map[check_cv.norm(text)] = [i.strip() for i in ids.replace(";", ",").split(",") if i.strip()]

    problems: list[str] = []
    counts: dict[str, int] = {}
    sections = parse_sections(profile.read_text(encoding="utf-8"))
    names = [n.lower() for n, _ in sections]
    for required in ("headline", "about", "skills"):
        if required not in names:
            problems.append(f"missing section: {required}")
    if not any(n.startswith("experience:") for n in names):
        problems.append("missing section: experience")

    for name, lines in sections:
        key = name.lower()
        if key.startswith("notes"):
            continue
        exp_match = re.match(r"^experience:\s*(E\d+)", name, re.I)
        exp_id = exp_match.group(1) if exp_match else None
        if key.startswith("experience") and exp_id is None:
            problems.append(f"experience section without an experience id: {name}")
        if exp_id and (exp_id not in facts or facts[exp_id].get("status") != "confirmed"):
            problems.append(f"{name}: {exp_id} is not a confirmed experience")
        cited_skills: set[str] = set()
        for text in lines:
            ids = trace_map.get(check_cv.norm(text))
            if ids is None:
                problems.append(f"no source for: {text[:80]}")
                continue
            allowed: set[str] = set()
            for ident in ids:
                if ident.startswith("skill:"):
                    skill = ident[len("skill:"):]
                    cited_skills.add(skill)
                    s = skills.get(skill)
                    if s is None:
                        problems.append(f"unknown skill {skill}")
                    elif s.get("status") != "confirmed" or s.get("support") != "supported":
                        problems.append(f"skill {skill} is not confirmed with evidence")
                elif POSITIONING_ID.match(ident):
                    entry = positioning.get(ident)
                    if entry is None:
                        problems.append(f"unknown positioning statement {ident}")
                    else:
                        if "person" not in entry.get("source", ""):
                            problems.append(f"{ident} does not come from the person")
                        allowed |= check_cv.numbers(" ".join(entry.values()))
                elif FACT_ID.match(ident):
                    if ident not in facts:
                        problems.append(f"unknown id {ident}")
                        continue
                    if facts[ident].get("status") != "confirmed":
                        problems.append(f"{ident} is not confirmed")
                    if ident.startswith("R") and exp_id and facts[ident].get("experience") != exp_id:
                        problems.append(f"{ident} does not belong to {exp_id}: {text[:60]}")
                    allowed |= check_cv.numbers(" ".join(facts[ident].values()))
                elif ident in ("IDENTITY", "FORMULA") or re.match(r"^M\d+$", ident):
                    problems.append(f"{ident} is not allowed in a LinkedIn profile: {text[:60]}")
                else:
                    problems.append(f"unknown id {ident}")
            for n in sorted(check_cv.numbers(text) - allowed):
                problems.append(f"number {n} is not in the cited entries: {text[:80]}")
        if key == "headline":
            counts["headline"] = sum(len(t) for t in lines)
            if counts["headline"] > LIMITS["headline"]:
                problems.append(f"headline has {counts['headline']} characters, the limit is {LIMITS['headline']}")
            if len(lines) != 1:
                problems.append("the headline must be a single line")
        elif key == "about":
            counts["about"] = len("\n\n".join(lines))
            if counts["about"] > LIMITS["about"]:
                problems.append(f"About has {counts['about']} characters, the limit is {LIMITS['about']}")
        elif key.startswith("experience"):
            counts[name] = len("\n".join(lines))
            if counts[name] > LIMITS["experience"]:
                problems.append(f"{name} has {counts[name]} characters, the limit is {LIMITS['experience']}")
            if len(lines) > MAX_BULLETS:
                problems.append(f"{name} has {len(lines)} lines, the limit is {MAX_BULLETS}")
        elif key == "skills":
            counts["skills"] = len(lines)
            named = {s.strip() for line in lines for s in re.split(r"[;,]", line) if s.strip()}
            if named != cited_skills:
                problems.append(f"the Skills line names {sorted(named)} but cites {sorted(cited_skills)}")
    return problems, counts


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    folder = None
    if "--folder" in argv:
        i = argv.index("--folder")
        folder = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 3 or folder is None:
        print(__doc__)
        return 2
    problems, counts = check(Path(argv[0]), Path(argv[1]), Path(argv[2]), folder)
    print("\n".join(problems) if problems else "ok")
    print("characters: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
