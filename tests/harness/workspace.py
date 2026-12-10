"""Workspace helpers: build a fixture workspace, snapshot it, compare snapshots.

A workspace is the folder of one person: ``memory/`` and ``out/``.
Tests only look at the files in it before and after a run.
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass, field
from pathlib import Path

Snapshot = dict[str, str]  # relative posix path -> sha256


def snapshot(root: Path) -> Snapshot:
    """Hash every file under ``root``. Missing root gives an empty snapshot."""
    root = Path(root)
    if not root.exists():
        return {}
    result: Snapshot = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


@dataclass
class Diff:
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    modified: list[str] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not (self.added or self.removed or self.modified)


def diff(before: Snapshot, after: Snapshot) -> Diff:
    return Diff(
        added=sorted(set(after) - set(before)),
        removed=sorted(set(before) - set(after)),
        modified=sorted(p for p in before.keys() & after.keys() if before[p] != after[p]),
    )


def make_workspace(root: Path, *, language: str = "en", template: Path | None = None) -> Path:
    """Create an empty workspace with the shared layout; optionally copy a template in.

    The layout is the contract every skill relies on:
    ``memory/`` (config, template map, templates, profile) and ``out/`` (queue, applications).
    """
    root = Path(root)
    (root / "memory" / "profile").mkdir(parents=True, exist_ok=True)
    (root / "memory" / "templates").mkdir(parents=True, exist_ok=True)
    (root / "out" / "applications").mkdir(parents=True, exist_ok=True)
    (root / "memory" / "config.md").write_text(
        f"# Configuration\n\n- language: {language}\n", encoding="utf-8"
    )
    if template is not None:
        shutil.copy2(template, root / "memory" / "templates" / Path(template).name)
    return root
