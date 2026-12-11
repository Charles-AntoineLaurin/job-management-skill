#!/usr/bin/env python3
"""Build a plain cover letter as a Word file. Needs python-docx.

    letter_tool.py build SPEC.json OUTPUT.docx

SPEC.json: {"sender": ["name", "email", ...], "date": "text", "recipient": ["employer", ...],
            "salutation": "text", "paragraphs": ["...", "..."], "closing": "text", "signature": "text"}
Each value becomes its own paragraph, in this order. The output must not exist yet: nothing is ever
overwritten.
"""

import json
import sys
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt


def build(spec: dict, output: Path) -> None:
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"{output} already exists; choose a versioned name")
    doc = Document()
    for section in doc.sections:
        section.top_margin = section.bottom_margin = Cm(2.2)
        section.left_margin = section.right_margin = Cm(2.5)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(0)

    def block(lines, after=12):
        for i, line in enumerate(lines):
            p = doc.add_paragraph(line)
            if i == len(lines) - 1:
                p.paragraph_format.space_after = Pt(after)

    block(spec["sender"])
    block([spec["date"]])
    block(spec["recipient"])
    block([spec["salutation"]])
    for text in spec["paragraphs"]:
        p = doc.add_paragraph(text)
        p.paragraph_format.space_after = Pt(9)
    block([spec["closing"]])
    block([spec["signature"]], after=0)
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 3 and argv[0] == "build":
        build(json.loads(Path(argv[1]).read_text(encoding="utf-8")), Path(argv[2]))
        print(f"wrote {argv[2]}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
