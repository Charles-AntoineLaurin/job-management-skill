from tests.conftest import load_script
from tests.harness.tailor import make_tailor_workspace

discovery_tool = load_script("job-discovery", "discovery_tool")
queue_tool = load_script("cv-tailor", "queue_tool")
application = load_script("cv-tailor", "application")


def test_a_new_target_is_unknown(tmp_path):
    assert discovery_tool.is_known(tmp_path, "indeed:p-001", "Boréal Analytique", "Analyste de données") == {
        "known": False, "reason": None}


def test_the_same_link_in_the_queue_means_known(tmp_path):
    queue_tool.upsert(tmp_path, "2026-12-10_acme_analyst", link="indeed:p-009", employer="Acme")
    result = discovery_tool.is_known(tmp_path, "indeed:p-009", "Other", "Other role")
    assert result["known"] and "same link" in result["reason"]


def test_an_existing_folder_for_the_same_employer_and_role_means_known(tmp_path):
    application.new_folder(tmp_path, "Boréal Analytique", "Analyste de données", "2026-12-01")
    result = discovery_tool.is_known(tmp_path, None, "Boreal analytique", "analyste de donnees")
    assert result["known"] and "2026-12-01_boreal-analytique_analyste-de-donnees" in result["reason"]


def test_a_different_role_at_the_same_employer_is_new(tmp_path):
    application.new_folder(tmp_path, "Acme", "Analyst", "2026-12-01")
    assert discovery_tool.is_known(tmp_path, None, "Acme", "Engineer")["known"] is False


def test_log_appends_dated_lines_and_never_rewrites(tmp_path):
    discovery_tool.log(tmp_path, "Indeed connector unavailable:   reconnection required", today="2026-12-11")
    discovery_tool.log(tmp_path, "second line", today="2026-12-12")
    text = (tmp_path / "out" / "discovery-log.md").read_text(encoding="utf-8")
    assert text.startswith("# Discovery log")
    assert "- 2026-12-11: Indeed connector unavailable: reconnection required" in text
    assert text.rstrip().endswith("- 2026-12-12: second line")
    assert text.count("# Discovery log") == 1


def test_cli_known_and_log(tmp_path, capsys):
    assert discovery_tool.main(["known", "--workspace", str(tmp_path), "--employer", "A", "--role", "B"]) == 0
    assert '"known": false' in capsys.readouterr().out
    assert discovery_tool.main(["log", "--workspace", str(tmp_path), "--message", "hello"]) == 0
    assert "hello" in capsys.readouterr().out
