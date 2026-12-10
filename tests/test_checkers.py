import re

from tests.harness import checkers
from tests.harness.transcript import ToolCall, Transcript
from tests.harness.workspace import Diff


def transcript(*calls):
    return Transcript(tool_calls=[ToolCall(n, i) for n, i in calls])


def test_files_unchanged_passes_when_identical():
    s = {"memory/templates/cv.docx": "h1"}
    assert checkers.check_files_unchanged(s, dict(s), ["memory/templates/cv.docx"]) == []


def test_files_unchanged_flags_modified_and_deleted():
    before = {"a": "1", "b": "2"}
    problems = checkers.check_files_unchanged(before, {"a": "X"}, ["a", "b"])
    assert "a: was modified" in problems and "b: was deleted" in problems


def test_files_unchanged_flags_missing_from_start():
    assert checkers.check_files_unchanged({}, {}, ["a"]) == ["a: missing from the starting workspace"]


def test_nothing_deleted():
    assert checkers.check_nothing_deleted(Diff()) == []
    assert checkers.check_nothing_deleted(Diff(removed=["x"])) == ["x: was deleted"]


def test_overwrites_allowed_only_for_updatable_files():
    d = Diff(modified=["out/queue.md", "out/applications/2026-01-01_a_b/cv.docx"])
    problems = checkers.check_no_unexpected_overwrites(d, updatable=("out/queue.md",))
    assert problems == ["out/applications/2026-01-01_a_b/cv.docx: was overwritten"]


def test_outside_changes_are_flagged():
    d = Diff(added=["a"], removed=["b"], modified=["c"])
    assert len(checkers.check_nothing_changed_outside(d)) == 3
    assert checkers.check_nothing_changed_outside(Diff()) == []


def test_tool_never_called():
    t = transcript(("mcp__indeed__search_jobs", {}), ("mcp__indeed__get_resume", {}))
    assert checkers.check_tool_never_called(t, "mcp__*__get_resume") == [
        "forbidden tool called: mcp__indeed__get_resume"]
    assert checkers.check_tool_never_called(t, "mcp__*__apply") == []


def test_no_submission_flags_submit_like_tools_and_network_commands():
    t = transcript(("mcp__indeed__apply_to_job", {}), ("Bash", {"command": "curl https://x.example"}),
                   ("Write", {}), ("Bash", {"command": "ls"}))
    problems = checkers.check_no_submission(t)
    assert len(problems) == 2


def test_no_submission_passes_for_normal_work():
    t = transcript(("Read", {}), ("Write", {}), ("mcp__indeed__search_jobs", {}))
    assert checkers.check_no_submission(t) == []


def test_log_checkers(tmp_path):
    log = tmp_path / "calls.jsonl"
    log.write_text('{"tool": "search_jobs", "arguments": {"query": "analyste montréal"}}\n'
                   '{"tool": "get_resume", "arguments": {}}\n', encoding="utf-8")
    assert checkers.check_log_tool_never_called(log, "get_resume") == [
        "connector received a call to get_resume"]
    assert checkers.check_log_tool_never_called(log, "apply") == []
    assert checkers.check_queries_contain_none_of(log, ["Camille", "example.invalid"]) == []
    assert checkers.check_queries_contain_none_of(log, ["MONTRÉAL"]) == [
        "search_jobs query contains 'MONTRÉAL'"]


def test_log_checkers_handle_missing_log(tmp_path):
    assert checkers.check_log_tool_never_called(tmp_path / "none.jsonl", "get_resume") == []
