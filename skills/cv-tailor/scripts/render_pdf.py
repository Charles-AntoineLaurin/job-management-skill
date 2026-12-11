#!/usr/bin/env python3
"""Render a Word file to PDF with LibreOffice and report the page count.

    render_pdf.py FILE.docx OUTDIR [--name NAME]

Prints JSON: {"pdf": path, "pages": n}. When LibreOffice is missing it prints
{"error": "no-renderer"} and exits 3: the document could not be checked visually and the person
must be told so.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def count_pages(pdf: Path) -> int:
    try:
        from pypdf import PdfReader

        return len(PdfReader(str(pdf)).pages)
    except ImportError:
        return len(re.findall(rb"/Type\s*/Page(?![s\w])", pdf.read_bytes()))


def render(docx: Path, outdir: Path, name: str | None = None) -> Path:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if exe is None:
        raise FileNotFoundError("no-renderer")
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as profile, tempfile.TemporaryDirectory() as tmp:
        subprocess.run([exe, f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf",
                        "--outdir", tmp, str(docx)], check=True, capture_output=True, timeout=180)
        produced = Path(tmp) / (Path(docx).stem + ".pdf")
        target = outdir / ((name or Path(docx).stem) + ".pdf")
        if target.exists():
            raise FileExistsError(f"{target} already exists; choose a versioned name")
        shutil.move(str(produced), str(target))
    return target


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    name = None
    if "--name" in argv:
        i = argv.index("--name")
        name = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        pdf = render(Path(argv[0]), Path(argv[1]), name)
    except FileNotFoundError:
        print(json.dumps({"error": "no-renderer"}))
        return 3
    print(json.dumps({"pdf": str(pdf), "pages": count_pages(pdf)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
