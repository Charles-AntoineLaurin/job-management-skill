#!/usr/bin/env python3
"""Read and update memory/config.md without losing anything.

    config_tool.py show WORKSPACE
    config_tool.py set WORKSPACE '{"language": "fr", "level": "mid"}'

``set`` merges: keys that are not mentioned keep their value. It validates the keys and the values that
have a fixed list, prints what changed as JSON, and writes nothing when something is invalid.
"""

import json
import re
import sys
from pathlib import Path

ENUMS = {
    "goals": {"apply-to-postings", "reach-out", "unsolicited"},  # several, separated by ;
    "level": {"student", "entry", "mid", "senior", "other"},
    "remote": {"yes", "no", "either"},
    "tracker": {"local", "google-sheets"},
    "job_source": {"indeed-connector", "pasted-links"},
    "schedule": {"none", "daily", "weekly"},
}
FREE = {"language", "field", "location", "exclusions", "never_store", "template", "drive_folder"}
KEYS = FREE | set(ENUMS)


def path_of(workspace: Path) -> Path:
    return Path(workspace) / "memory" / "config.md"


def read(workspace: Path) -> dict[str, str]:
    p = path_of(workspace)
    if not p.exists():
        return {}
    return {m.group(1): m.group(2).strip()
            for line in p.read_text(encoding="utf-8").splitlines()
            if (m := re.match(r"^- ([a-z_]+):\s*(.*)$", line))}


def validate(updates: dict) -> list[str]:
    problems = []
    for key, value in updates.items():
        if key not in KEYS:
            problems.append(f"unknown key '{key}'")
            continue
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{key}: value must be a non-empty string")
            continue
        if key in ENUMS:
            for part in (v.strip() for v in value.split(";")):
                if part not in ENUMS[key]:
                    problems.append(f"{key}: '{part}' is not one of {sorted(ENUMS[key])}")
            if key != "goals" and ";" in value:
                problems.append(f"{key}: only one value allowed")
    return problems


def write(workspace: Path, config: dict[str, str]) -> None:
    p = path_of(workspace)
    p.parent.mkdir(parents=True, exist_ok=True)
    ordered = [k for k in ("language", "goals", "field", "level", "location", "remote", "exclusions",
                           "never_store", "template", "tracker", "drive_folder", "job_source", "schedule")
               if k in config]
    p.write_text("# Configuration\n\n" + "\n".join(f"- {k}: {config[k]}" for k in ordered) + "\n", encoding="utf-8")


def update(workspace: Path, updates: dict) -> dict:
    problems = validate(updates)
    if problems:
        return {"ok": False, "problems": problems}
    current = read(workspace)
    changed = {k: [current.get(k), v] for k, v in updates.items() if current.get(k) != v}
    if changed:
        write(workspace, {**current, **updates})
    return {"ok": True, "changed": changed, "unchanged": sorted(set(updates) - set(changed))}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "show":
        print(json.dumps(read(Path(argv[1])), ensure_ascii=False, indent=1))
        return 0
    if len(argv) == 3 and argv[0] == "set":
        result = update(Path(argv[1]), json.loads(argv[2]))
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0 if result["ok"] else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
