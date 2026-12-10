#!/usr/bin/env python3
"""Inspect a Word template and fill a COPY of it from an edit plan. Needs python-docx.

    docx_tool.py inspect TEMPLATE.docx
    docx_tool.py apply TEMPLATE.docx PLAN.json OUTPUT.docx

Addresses: ``p3`` is the 4th body paragraph; ``t0.r1.c0.p2`` is paragraph 2 of the cell at row 1,
column 0 of the first table. Addresses always refer to the template as inspected, even after
earlier operations of the same plan.

Plan: a JSON list of operations.
    {"op": "set_text", "addr": "p5", "text": "..."}        replace the text, keep the formatting of the first run
    {"op": "delete", "addr": "p9"}                         remove a paragraph
    {"op": "insert_after", "addr": "p8", "like": "p8", "text": "...", "as": "n1"}
                                                           copy paragraph ``like`` (formatting included) after ``addr``;
                                                           ``as`` names it so later operations can use it as an address

The template file is never modified: the output must be a different path.
"""

import copy
import json
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph


def addresses(doc) -> dict[str, Paragraph]:
    found: dict[str, Paragraph] = {}
    for i, p in enumerate(doc.paragraphs):
        found[f"p{i}"] = p
    for ti, table in enumerate(doc.tables):
        for ri, row in enumerate(table.rows):
            seen = set()
            for ci, cell in enumerate(row.cells):
                if id(cell._tc) in seen:  # merged cells repeat
                    continue
                seen.add(id(cell._tc))
                for pi, p in enumerate(cell.paragraphs):
                    found[f"t{ti}.r{ri}.c{ci}.p{pi}"] = p
    return found


def inspect(path: Path) -> list[dict]:
    doc = Document(str(path))
    rows = []
    for addr, p in addresses(doc).items():
        rows.append({"addr": addr, "style": p.style.name if p.style is not None else "",
                     "text": p.text, "bold": bool(p.runs and p.runs[0].bold)})
    return rows


def set_text(paragraph: Paragraph, text: str) -> None:
    runs = paragraph.runs
    if not runs:
        paragraph.add_run(text)
        return
    runs[0].text = text
    for extra in runs[1:]:
        extra._r.getparent().remove(extra._r)


def apply_plan(template: Path, plan: list[dict], output: Path) -> None:
    template, output = Path(template).resolve(), Path(output).resolve()
    if template == output:
        raise ValueError("the output must not be the template itself")
    doc = Document(str(template))
    known = addresses(doc)

    def find(addr: str) -> Paragraph:
        if addr not in known:
            raise KeyError(f"unknown address {addr}")
        return known[addr]

    for op in plan:
        kind = op.get("op")
        if kind == "set_text":
            set_text(find(op["addr"]), op["text"])
        elif kind == "delete":
            el = find(op["addr"])._p
            el.getparent().remove(el)
        elif kind == "insert_after":
            anchor, model = find(op["addr"]), find(op.get("like", op["addr"]))
            new_el = copy.deepcopy(model._p)
            anchor._p.addnext(new_el)
            new = Paragraph(new_el, anchor._parent)
            set_text(new, op["text"])
            if op.get("as"):
                known[op["as"]] = new
        else:
            raise ValueError(f"unknown operation {kind!r}")
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "inspect":
        for row in inspect(Path(argv[1])):
            print(json.dumps(row, ensure_ascii=False))
        return 0
    if len(argv) == 4 and argv[0] == "apply":
        plan = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        apply_plan(Path(argv[1]), plan, Path(argv[3]))
        print(f"wrote {argv[3]}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
