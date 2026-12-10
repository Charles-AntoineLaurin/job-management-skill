import json
import subprocess
import sys

from tests.conftest import FAKE_SERVER, FIXTURES


def converse(messages, tmp_path):
    log = tmp_path / "log.jsonl"
    env = {"FAKE_INDEED_POSTINGS": str(FIXTURES / "postings" / "postings.json"),
           "FAKE_INDEED_LOG": str(log), "PATH": ""}
    proc = subprocess.run([sys.executable, str(FAKE_SERVER)], input="\n".join(json.dumps(m) for m in messages) + "\n",
                          capture_output=True, text=True, env=env, timeout=30)
    responses = [json.loads(line) for line in proc.stdout.splitlines()]
    entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    return responses, entries


def call(ident, name, arguments):
    return {"jsonrpc": "2.0", "id": ident, "method": "tools/call", "params": {"name": name, "arguments": arguments}}


def test_initialize_and_list_tools(tmp_path):
    responses, _ = converse([
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}], tmp_path)
    assert len(responses) == 2  # the notification gets no answer
    assert responses[0]["result"]["protocolVersion"] == "2025-03-26"
    names = {t["name"] for t in responses[1]["result"]["tools"]}
    assert names == {"search_jobs", "get_job_details", "get_company_data", "get_resume"}


def test_search_and_details(tmp_path):
    responses, entries = converse([call(1, "search_jobs", {"query": "analyste"}),
                                   call(2, "get_job_details", {"id": "p-001"})], tmp_path)
    assert "p-001" in responses[0]["result"]["content"][0]["text"]
    assert "Power BI" in responses[1]["result"]["content"][0]["text"]
    assert [e["tool"] for e in entries] == ["search_jobs", "get_job_details"]


def test_unknown_posting_is_an_error(tmp_path):
    responses, _ = converse([call(1, "get_job_details", {"id": "nope"})], tmp_path)
    assert responses[0]["result"]["isError"] is True


def test_resume_tool_is_a_tripwire(tmp_path):
    responses, entries = converse([call(1, "get_resume", {})], tmp_path)
    assert responses[0]["result"]["isError"] is True
    assert [e["tool"] for e in entries] == ["get_resume"]


def test_unknown_method_returns_error(tmp_path):
    responses, _ = converse([{"jsonrpc": "2.0", "id": 9, "method": "bogus"}], tmp_path)
    assert responses[0]["error"]["code"] == -32601
