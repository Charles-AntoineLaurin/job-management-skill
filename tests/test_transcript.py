import json

from tests.harness.transcript import parse_stream

STREAM = [
    json.dumps({"type": "system", "subtype": "init", "session_id": "s1",
                "mcp_servers": [{"name": "indeed", "status": "connected"}],
                "plugins": [{"name": "demo"}]}),
    json.dumps({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "hi"},
        {"type": "tool_use", "name": "mcp__indeed__search_jobs", "input": {"query": "analyste"}}]}}),
    "not json at all",
    json.dumps({"type": "result", "subtype": "success", "session_id": "s1", "result": "done",
                "is_error": False, "total_cost_usd": 0.05, "num_turns": 2, "permission_denials": []}),
]


def test_parse_stream_collects_calls_result_and_init():
    t = parse_stream(STREAM)
    assert t.session_id == "s1"
    assert [c.name for c in t.tool_calls] == ["mcp__indeed__search_jobs"]
    assert t.tool_calls[0].input == {"query": "analyste"}
    assert (t.result_text, t.cost_usd, t.num_turns, t.is_error) == ("done", 0.05, 2, False)
    assert t.mcp_servers == ["indeed"] and t.plugins == ["demo"]


def test_called_matches_glob():
    t = parse_stream(STREAM)
    assert len(t.called("mcp__*__search_jobs")) == 1
    assert t.called("Write") == []


def test_parse_stream_of_nothing_is_empty():
    t = parse_stream([])
    assert t.tool_calls == [] and t.result_text == "" and t.session_id is None
