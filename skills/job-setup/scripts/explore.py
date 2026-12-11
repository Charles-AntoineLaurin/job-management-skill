#!/usr/bin/env python3
"""Report what can be found out about the workspace without asking the person.

    explore.py WORKSPACE

Prints JSON: whether a configuration, fact base, template map or templates already exist; whether the
workspace is inside a git repository and, if so, whether the personal folders are ignored by git;
whether python-docx, pypdf and a PDF renderer (LibreOffice) are available.
"""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

PERSONAL_PATHS = ("memory/config.md", "out/queue.md")


def git_state(workspace: Path) -> str:
    """not-a-repo, ok (personal folders ignored) or NOT-IGNORED (they could be committed)."""
    inside = subprocess.run(["git", "-C", str(workspace), "rev-parse", "--is-inside-work-tree"],
                            capture_output=True, text=True)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return "not-a-repo"
    # check-ignore exits 0 when the path is ignored; each personal path must be
    for path in PERSONAL_PATHS:
        r = subprocess.run(["git", "-C", str(workspace), "check-ignore", "-q", path], capture_output=True)
        if r.returncode != 0:
            return "NOT-IGNORED"
    return "ok"


def explore(workspace: Path) -> dict:
    workspace = Path(workspace)
    memory = workspace / "memory"
    templates = sorted(p.name for p in (memory / "templates").glob("*")) if (memory / "templates").is_dir() else []
    profile_files = sorted(p.name for p in (memory / "profile").glob("*.md")) if (memory / "profile").is_dir() else []
    return {
        "workspace": str(workspace),
        "config_exists": (memory / "config.md").is_file(),
        "template_map_exists": (memory / "template-map.md").is_file(),
        "templates": templates,
        "profile_files": profile_files,
        "git": git_state(workspace),
        "python_docx": importlib.util.find_spec("docx") is not None,
        "pypdf": importlib.util.find_spec("pypdf") is not None,
        "renderer": shutil.which("soffice") or shutil.which("libreoffice"),
    }


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    print(json.dumps(explore(Path(argv[0])), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
