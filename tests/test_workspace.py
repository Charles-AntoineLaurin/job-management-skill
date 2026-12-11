from tests.harness.workspace import diff, make_workspace, snapshot


def test_make_workspace_creates_shared_layout(tmp_path):
    ws = make_workspace(tmp_path / "ws", language="fr")
    assert (ws / "memory" / "profile").is_dir()
    assert (ws / "memory" / "templates").is_dir()
    assert (ws / "out" / "applications").is_dir()
    assert "language: fr" in (ws / "memory" / "config.md").read_text(encoding="utf-8")


def test_make_workspace_copies_template(tmp_path, fixtures_dir):
    ws = make_workspace(tmp_path / "ws", template=fixtures_dir / "templates" / "single_column.docx")
    assert (ws / "memory" / "templates" / "single_column.docx").is_file()


def test_snapshot_of_missing_folder_is_empty(tmp_path):
    assert snapshot(tmp_path / "nope") == {}


def test_diff_reports_added_removed_modified(tmp_path):
    (tmp_path / "keep.txt").write_text("a")
    (tmp_path / "gone.txt").write_text("b")
    (tmp_path / "edit.txt").write_text("c")
    before = snapshot(tmp_path)
    (tmp_path / "gone.txt").unlink()
    (tmp_path / "edit.txt").write_text("changed")
    (tmp_path / "new.txt").write_text("d")
    d = diff(before, snapshot(tmp_path))
    assert (d.added, d.removed, d.modified) == (["new.txt"], ["gone.txt"], ["edit.txt"])
    assert not d.empty


def test_diff_of_identical_snapshots_is_empty(tmp_path):
    (tmp_path / "a.txt").write_text("a")
    s = snapshot(tmp_path)
    assert diff(s, snapshot(tmp_path)).empty
