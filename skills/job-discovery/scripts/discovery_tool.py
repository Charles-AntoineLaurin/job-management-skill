#!/usr/bin/env python3
"""Helpers for the job discovery skill: recognise targets already seen, and keep a log.

    discovery_tool.py known --workspace W [--link L] --employer E --role R
    discovery_tool.py log --workspace W --message M

``known`` prints JSON {"known": bool, "reason": ...}. A target is known when the queue already holds
its link or id, or when an application folder exists for the same employer and role. ``log`` appends
a dated line to out/discovery-log.md. Nothing is ever deleted or rewritten.
"""

import argparse
import datetime
import importlib.util
import json
import re
import sys
from pathlib import Path


def _load(skill: str, name: str):
    path = Path(__file__).resolve().parent.parent.parent / skill / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{skill}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


queue_tool = _load("cv-tailor", "queue_tool")
application = _load("cv-tailor", "application")


def is_known(workspace: Path, link: str | None, employer: str, role: str) -> dict:
    workspace = Path(workspace)
    if link:
        for row in queue_tool.read(workspace / "out" / "queue.md"):
            if row.get("link") == link:
                return {"known": True, "reason": f"queue row {row['key']} has the same link"}
    tail = f"{application.slug(employer)}_{application.slug(role)}"
    base = application.applications_dir(workspace)
    if base.is_dir():
        for folder in sorted(base.iterdir()):
            if folder.is_dir() and re.fullmatch(rf"\d{{4}}-\d{{2}}-\d{{2}}_{re.escape(tail)}(-\d+)?", folder.name):
                return {"known": True, "reason": f"folder {folder.name} exists for this employer and role"}
    return {"known": False, "reason": None}


def log(workspace: Path, message: str, today: str | None = None) -> str:
    path = Path(workspace) / "out" / "discovery-log.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    line = f"- {today or datetime.date.today().isoformat()}: {' '.join(message.split())}\n"
    with open(path, "a", encoding="utf-8") as f:
        if path.stat().st_size == 0:
            f.write("# Discovery log\n\n")
        f.write(line)
    return line.strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("known")
    k.add_argument("--workspace", required=True)
    k.add_argument("--link")
    k.add_argument("--employer", required=True)
    k.add_argument("--role", required=True)
    g = sub.add_parser("log")
    g.add_argument("--workspace", required=True)
    g.add_argument("--message", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "known":
        print(json.dumps(is_known(Path(args.workspace), args.link, args.employer, args.role), ensure_ascii=False))
    else:
        print(log(Path(args.workspace), args.message))
    return 0


if __name__ == "__main__":
    sys.exit(main())
