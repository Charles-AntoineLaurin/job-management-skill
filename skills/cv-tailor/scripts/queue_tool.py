#!/usr/bin/env python3
"""Keep the queue of targets, a Markdown table in out/queue.md.

    queue_tool.py upsert --workspace W --key KEY [--title T] [--employer E] [--link L] [--score S]
                    [--status ST] [--version V] [--notes N]

One row per key (the application folder name). Fields not given keep their value; a new key adds
a row. Rows are never removed.
"""

import argparse
import sys
from pathlib import Path

COLUMNS = ["key", "title", "employer", "link", "score", "status", "version", "notes"]


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or set(line) <= set("|- "):
            continue
        cells = [c.strip().replace("\\|", "|") for c in line.strip().strip("|").split(" | ")]
        if cells == COLUMNS:
            continue
        rows.append(dict(zip(COLUMNS, cells + [""] * (len(COLUMNS) - len(cells)))))
    return rows


def write(path: Path, rows: list[dict]) -> None:
    lines = ["# Queue", "", "| " + " | ".join(COLUMNS) + " |", "|" + "|".join("---" for _ in COLUMNS) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(r.get(c, "").replace("|", "\\|") for c in COLUMNS) + " |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def upsert(workspace: Path, key: str, **fields) -> dict:
    path = Path(workspace) / "out" / "queue.md"
    rows = read(path)
    row = next((r for r in rows if r["key"] == key), None)
    if row is None:
        row = {c: "" for c in COLUMNS}
        row["key"] = key
        rows.append(row)
    row.update({k: v for k, v in fields.items() if v is not None and k in COLUMNS})
    write(path, rows)
    return row


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("upsert")
    u.add_argument("--workspace", required=True)
    u.add_argument("--key", required=True)
    for c in COLUMNS[1:]:
        u.add_argument(f"--{c}")
    args = ap.parse_args(argv)
    fields = {c: getattr(args, c) for c in COLUMNS[1:]}
    print(upsert(Path(args.workspace), args.key, **fields))
    return 0


if __name__ == "__main__":
    sys.exit(main())
