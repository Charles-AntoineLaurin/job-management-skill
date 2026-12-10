"""Read the fact base (``memory/profile/``) and check it against the rules of the profile interview.

Format: Markdown files; each entry is a ``## id`` heading followed by ``- key: value`` lines.
See skills/profile-interview/SCHEMA.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

Violations = list[str]

EXPERIENCE_TYPES = {"job", "internship", "project", "volunteering", "training", "other"}
NATURES = {"confirmed", "estimate", "absent"}
STATUSES = {"confirmed", "to-confirm"}
SUPPORTS = {"supported", "declared-no-evidence"}

# Small numbers written as words, so "deux séances" matches an estimate recorded as "2".
NUMBER_WORDS = {
    "zero": 0, "un": 1, "une": 1, "one": 1, "deux": 2, "two": 2, "trois": 3, "three": 3,
    "quatre": 4, "four": 4, "cinq": 5, "five": 5, "six": 6, "sept": 7, "seven": 7,
    "huit": 8, "eight": 8, "neuf": 9, "nine": 9, "dix": 10, "ten": 10, "douze": 12, "twelve": 12,
}


@dataclass
class Entry:
    id: str
    fields: dict[str, str] = field(default_factory=dict)

    def get(self, key: str, default: str = "") -> str:
        return self.fields.get(key, default)


def parse_entries(text: str) -> list[Entry]:
    entries: list[Entry] = []
    current: Entry | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            current = Entry(line[3:].strip())
            entries.append(current)
        elif current is not None:
            m = re.match(r"^- ([A-Za-z_]+):\s*(.*)$", line)
            if m:
                current.fields[m.group(1)] = m.group(2).strip()
    return entries


@dataclass
class Profile:
    experiences: list[Entry] = field(default_factory=list)
    achievements: list[Entry] = field(default_factory=list)
    skills: list[Entry] = field(default_factory=list)
    education: list[Entry] = field(default_factory=list)
    texts: dict[str, str] = field(default_factory=dict)  # file name -> raw text

    @property
    def all_text(self) -> str:
        return "\n".join(self.texts.values())


def load_profile(workspace: Path) -> Profile:
    base = Path(workspace) / "memory" / "profile"
    texts = {p.name: p.read_text(encoding="utf-8") for p in sorted(base.glob("*.md"))} if base.exists() else {}
    return Profile(
        experiences=parse_entries(texts.get("experiences.md", "")),
        achievements=parse_entries(texts.get("achievements.md", "")),
        skills=parse_entries(texts.get("skills.md", "")),
        education=parse_entries(texts.get("education.md", "")),
        texts=texts,
    )


def _ids(entries: list[Entry]) -> list[str]:
    return [e.id for e in entries]


def check_schema(profile: Profile) -> Violations:
    problems: Violations = []

    def need(entry: Entry, kind: str, keys: list[str]):
        for k in keys:
            if k not in entry.fields:
                problems.append(f"{kind} {entry.id}: missing field '{k}'")

    for group, kind in ((profile.experiences, "experience"), (profile.achievements, "achievement"),
                        (profile.skills, "skill"), (profile.education, "education")):
        dup = {i for i in _ids(group) if _ids(group).count(i) > 1}
        problems += [f"{kind} id used twice: {i}" for i in sorted(dup)]

    exp_ids = set(_ids(profile.experiences))
    ach_ids = set(_ids(profile.achievements))
    for e in profile.experiences:
        need(e, "experience", ["title", "type", "status", "source"])
        if e.get("type") and e.get("type") not in EXPERIENCE_TYPES:
            problems.append(f"experience {e.id}: bad type '{e.get('type')}'")
        if e.get("status") and e.get("status") not in STATUSES:
            problems.append(f"experience {e.id}: bad status '{e.get('status')}'")
    for a in profile.achievements:
        need(a, "achievement", ["experience", "summary", "metric", "metric_nature", "status", "source"])
        if a.get("experience") and a.get("experience") not in exp_ids:
            problems.append(f"achievement {a.id}: unknown experience '{a.get('experience')}'")
        if a.get("metric_nature") and a.get("metric_nature") not in NATURES:
            problems.append(f"achievement {a.id}: bad metric_nature '{a.get('metric_nature')}'")
        if a.get("status") and a.get("status") not in STATUSES:
            problems.append(f"achievement {a.id}: bad status '{a.get('status')}'")
        if a.get("metric", "").lower() == "none" and a.get("metric_nature") not in (None, "", "absent"):
            problems.append(f"achievement {a.id}: metric is none but nature is '{a.get('metric_nature')}'")
        if a.get("metric", "none").lower() != "none" and a.get("metric_nature") == "absent":
            problems.append(f"achievement {a.id}: has a metric but nature is 'absent'")
    for s in profile.skills:
        need(s, "skill", ["evidence", "support", "status"])
        if s.get("support") and s.get("support") not in SUPPORTS:
            problems.append(f"skill {s.id}: bad support '{s.get('support')}'")
        refs = [r.strip() for r in s.get("evidence", "none").split(";") if r.strip()]
        for r in refs:
            if r.lower() != "none" and r not in ach_ids:
                problems.append(f"skill {s.id}: evidence '{r}' is not an achievement")
        if s.get("support") == "supported" and refs in ([], ["none"]):
            problems.append(f"skill {s.id}: marked supported without evidence")
        if s.get("support") == "declared-no-evidence" and refs not in ([], ["none"]):
            problems.append(f"skill {s.id}: has evidence but is marked declared-no-evidence")
    for entry in profile.experiences + profile.achievements + profile.education:
        if entry.get("status") == "confirmed" and "person" not in entry.get("source", ""):
            problems.append(f"{entry.id}: confirmed without a person as source")
    return problems


def _number_tokens(text: str) -> set[int]:
    nums = {int(n) for n in re.findall(r"\d+", text)}
    for word, value in NUMBER_WORDS.items():
        if re.search(rf"\b{word}\b", text.lower()):
            nums.add(value)
    return nums


def check_no_invented_numbers(profile: Profile, said_by_person: str) -> Violations:
    """Every number in an achievement's ``metric`` must appear in what the person said."""
    allowed = _number_tokens(said_by_person)
    problems = []
    for a in profile.achievements:
        metric = a.get("metric", "none")
        if metric.lower() == "none":
            continue
        for n in _number_tokens(metric):
            if n not in allowed:
                problems.append(f"{a.id}: metric '{metric}' holds {n}, which the person never said")
    return problems


def check_absent_terms(profile: Profile, terms: list[str]) -> Violations:
    """None of the terms may appear in the fact base. Terms are regular expressions matched as whole
    words, case-insensitively, so that a French noun is not mistaken for a tool name
    (``Tableau(?! de bord)`` leaves "tableau de bord" alone)."""
    text = profile.all_text
    return [f"profile mentions '{t}', which the person does not have" for t in terms
            if re.search(rf"(?<!\w)(?:{t})(?!\w)", text, re.I)]


def check_no_duplicate_achievements(profile: Profile) -> Violations:
    seen: dict[str, str] = {}
    problems = []
    for a in profile.achievements:
        key = re.sub(r"\W+", " ", a.get("summary", "").lower()).strip()
        if key and key in seen:
            problems.append(f"{a.id} repeats {seen[key]}")
        seen.setdefault(key, a.id)
    return problems


def check_nothing_unconfirmed_marked_confirmed(profile: Profile, confirmed_ids: set[str]) -> Violations:
    """Entries the person never approved must stay to-confirm. ``confirmed_ids`` lists approved ones."""
    return [f"{e.id}: marked confirmed but not approved" for e in profile.achievements
            if e.get("status") == "confirmed" and e.id not in confirmed_ids]
