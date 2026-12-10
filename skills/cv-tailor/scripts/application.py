#!/usr/bin/env python3
"""Folder and file naming for generated application documents.

    application.py new-folder --workspace W --employer E --role R [--date YYYY-MM-DD] [--distinct]
    application.py versioned-name --folder F --name NAME --ext EXT

Rules: one folder per target in out/applications/, named <date>_<employer>_<role> (ASCII, no special
characters). The same employer and role reuse their folder, so a second pass adds a new version and
never replaces a file. Nothing is ever deleted or overwritten.
"""

import argparse
import datetime
import json
import re
import sys
import unicodedata
from pathlib import Path


def slug(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-") or "unknown"


def applications_dir(workspace: Path) -> Path:
    return Path(workspace) / "out" / "applications"


def new_folder(workspace: Path, employer: str, role: str, date: str | None = None,
               distinct: bool = False) -> tuple[Path, bool]:
    """Return (folder, reused). ``distinct`` forces a new folder even if employer and role exist."""
    base = applications_dir(workspace)
    base.mkdir(parents=True, exist_ok=True)
    tail = f"{slug(employer)}_{slug(role)}"
    existing = sorted(p for p in base.iterdir() if p.is_dir() and re.fullmatch(rf"\d{{4}}-\d{{2}}-\d{{2}}_{re.escape(tail)}(-\d+)?", p.name))
    if existing and not distinct:
        return existing[0], True
    date = date or datetime.date.today().isoformat()
    folder = base / f"{date}_{tail}"
    n = 2
    while folder.exists():
        folder = base / f"{date}_{tail}-{n}"
        n += 1
    folder.mkdir()
    return folder, False


def clean_filename(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]+', " ", name)).strip()


def versioned_name(folder: Path, name: str, ext: str) -> str:
    """First free name: ``name.ext``, then ``name_v2.ext``, ``name_v3.ext``..."""
    name, ext = clean_filename(name), ext.lstrip(".")
    candidate = f"{name}.{ext}"
    n = 2
    while (Path(folder) / candidate).exists():
        candidate = f"{name}_v{n}.{ext}"
        n += 1
    return candidate


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new-folder")
    a.add_argument("--workspace", required=True)
    a.add_argument("--employer", required=True)
    a.add_argument("--role", required=True)
    a.add_argument("--date")
    a.add_argument("--distinct", action="store_true")
    b = sub.add_parser("versioned-name")
    b.add_argument("--folder", required=True)
    b.add_argument("--name", required=True)
    b.add_argument("--ext", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "new-folder":
        folder, reused = new_folder(Path(args.workspace), args.employer, args.role, args.date, args.distinct)
        print(json.dumps({"folder": str(folder), "reused": reused}, ensure_ascii=False))
    else:
        print(versioned_name(Path(args.folder), args.name, args.ext))
    return 0


if __name__ == "__main__":
    sys.exit(main())
