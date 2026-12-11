import json
import shutil
import subprocess

import pytest

from tests.conftest import FIXTURES, load_script
from tests.harness.tailor import make_tailor_workspace
from tests.harness.workspace import make_workspace

explore = load_script("job-setup", "explore")
config_tool = load_script("job-setup", "config_tool")
validate_map = load_script("job-setup", "validate_map")


def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


# --- explore ----------------------------------------------------------------------------------

def test_explore_an_empty_workspace(tmp_path):
    info = explore.explore(tmp_path)
    assert info["config_exists"] is False and info["templates"] == [] and info["git"] == "not-a-repo"
    assert info["python_docx"] is True


def test_explore_sees_existing_files(tmp_path):
    ws, _ = make_tailor_workspace(tmp_path / "ws")
    info = explore.explore(ws)
    assert info["config_exists"] and info["template_map_exists"]
    assert info["templates"] == ["single_column.docx"]
    assert "achievements.md" in info["profile_files"]


def test_personal_folders_in_a_git_repo_must_be_ignored(tmp_path):
    git(tmp_path, "init", "-q")
    assert explore.explore(tmp_path)["git"] == "NOT-IGNORED"
    (tmp_path / ".gitignore").write_text("memory/\nout/\n")
    assert explore.explore(tmp_path)["git"] == "ok"


def test_ignoring_only_one_of_the_folders_is_not_enough(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_text("memory/\n")
    assert explore.explore(tmp_path)["git"] == "NOT-IGNORED"


def test_a_workspace_inside_a_repo_subfolder_is_checked_too(tmp_path):
    git(tmp_path, "init", "-q")
    sub = tmp_path / "candidatures"
    sub.mkdir()
    assert explore.explore(sub)["git"] == "NOT-IGNORED"


def test_explore_cli_prints_json(tmp_path, capsys):
    assert explore.main([str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["workspace"] == str(tmp_path)


# --- config -----------------------------------------------------------------------------------

def test_set_creates_then_merges_without_losing_keys(tmp_path):
    first = config_tool.update(tmp_path, {"language": "fr", "level": "mid", "goals": "apply-to-postings; reach-out"})
    assert first["ok"] and set(first["changed"]) == {"language", "level", "goals"}
    second = config_tool.update(tmp_path, {"level": "senior"})
    assert second["changed"] == {"level": ["mid", "senior"]}
    assert config_tool.read(tmp_path) == {"language": "fr", "goals": "apply-to-postings; reach-out", "level": "senior"}


def test_setting_the_same_value_changes_nothing_and_does_not_rewrite(tmp_path):
    config_tool.update(tmp_path, {"language": "fr"})
    path = tmp_path / "memory" / "config.md"
    before = path.stat().st_mtime_ns
    result = config_tool.update(tmp_path, {"language": "fr"})
    assert result == {"ok": True, "changed": {}, "unchanged": ["language"]}
    assert path.stat().st_mtime_ns == before


def test_invalid_input_writes_nothing(tmp_path):
    result = config_tool.update(tmp_path, {"language": "fr", "level": "wizard", "colour": "blue"})
    assert result["ok"] is False and len(result["problems"]) == 2
    assert not (tmp_path / "memory" / "config.md").exists()


def test_goals_accept_several_values_but_other_enums_one(tmp_path):
    assert config_tool.validate({"goals": "reach-out; unsolicited"}) == []
    assert config_tool.validate({"level": "mid; senior"}) != []
    assert config_tool.validate({"goals": "find-an-apartment"}) != []


def test_config_cli(tmp_path, capsys):
    assert config_tool.main(["set", str(tmp_path), '{"language": "en"}']) == 0
    assert config_tool.main(["set", str(tmp_path), '{"nope": "x"}']) == 1
    capsys.readouterr()
    assert config_tool.main(["show", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"language": "en"}


def test_config_written_by_the_test_helper_is_readable(tmp_path):
    ws = make_workspace(tmp_path / "ws", language="fr")
    assert config_tool.read(ws) == {"language": "fr"}


# --- template map -----------------------------------------------------------------------------

@pytest.mark.parametrize("template", ["single_column", "two_column", "dense"])
def test_fixture_maps_are_valid(tmp_path, template):
    ws, _ = make_tailor_workspace(tmp_path / "ws", template=template)
    assert validate_map.validate(ws) == []


def break_map(ws, old, new):
    p = ws / "memory" / "template-map.md"
    p.write_text(p.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def test_a_map_with_an_unknown_address_is_rejected(tmp_path):
    ws, _ = make_tailor_workspace(tmp_path / "ws")
    break_map(ws, "- addresses: p3", "- addresses: p99")
    assert any("p99 is not in the template" in p for p in validate_map.validate(ws))


def test_a_map_naming_a_missing_template_is_rejected(tmp_path):
    ws, _ = make_tailor_workspace(tmp_path / "ws")
    break_map(ws, "single_column.docx", "gone.docx")
    assert validate_map.validate(ws) == ["template memory/templates/gone.docx does not exist"]


def test_page_limit_must_be_a_whole_number(tmp_path):
    ws, _ = make_tailor_workspace(tmp_path / "ws")
    break_map(ws, "- max_pages: 1", "- max_pages: two")
    assert "max_pages must be a whole number of at least 1" in validate_map.validate(ws)


def test_no_map_is_reported(tmp_path):
    assert validate_map.validate(tmp_path) == ["memory/template-map.md does not exist"]
