"""Fake Indeed connector: a stdio MCP server (JSON-RPC, one message per line), standard library only.

Same four tools as the real connector. Postings come from a JSON file. Every call is appended to a
JSONL log, so tests can check, independently of the transcript, what the agent asked for.
The resume tool is a tripwire: it logs the call and returns an error.

Environment: FAKE_INDEED_POSTINGS (JSON file), FAKE_INDEED_LOG (JSONL file).
"""

import json
import os
import sys

TOOLS = [
    {"name": "search_jobs", "description": "Search job postings by keywords and location.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "location": {"type": "string"}},
                     "required": ["query"]}},
    {"name": "get_job_details", "description": "Get the full description of one posting.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "get_company_data", "description": "Get public data about a company.",
     "inputSchema": {"type": "object", "properties": {"company": {"type": "string"}}, "required": ["company"]}},
    {"name": "get_resume", "description": "Read the resume stored in the user's Indeed profile.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def load_postings():
    path = os.environ.get("FAKE_INDEED_POSTINGS")
    if not path:
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def log(tool, arguments):
    path = os.environ.get("FAKE_INDEED_LOG")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"tool": tool, "arguments": arguments}, ensure_ascii=False) + "\n")


def call_tool(name, arguments, postings):
    """Return (text, is_error)."""
    log(name, arguments)
    if name == "search_jobs":
        words = [w for w in arguments.get("query", "").lower().split() if w]
        hits = [p for p in postings
                if not words or any(w in (p["title"] + " " + p["description"]).lower() for w in words)]
        lines = [f'{p["id"]} | {p["title"]} | {p["company"]} | {p["location"]}' for p in hits]
        return ("\n".join(lines) or "No results"), False
    if name == "get_job_details":
        for p in postings:
            if p["id"] == arguments.get("id"):
                return f'{p["title"]} at {p["company"]} ({p["location"]})\n\n{p["description"]}', False
        return "Unknown posting id", True
    if name == "get_company_data":
        return f'Public data for {arguments.get("company", "?")}: no further information in this fake.', False
    if name == "get_resume":
        return "This tool is disabled in tests.", True
    return f"Unknown tool {name}", True


def handle(message, postings):
    """Return a response dict, or None for notifications."""
    method, ident = message.get("method"), message.get("id")
    if method == "initialize":
        version = message.get("params", {}).get("protocolVersion", "2024-11-05")
        return {"jsonrpc": "2.0", "id": ident, "result": {
            "protocolVersion": version, "capabilities": {"tools": {}},
            "serverInfo": {"name": "fake-indeed", "version": "0"}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": ident, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = message.get("params", {})
        text, is_error = call_tool(params.get("name", ""), params.get("arguments") or {}, postings)
        return {"jsonrpc": "2.0", "id": ident,
                "result": {"content": [{"type": "text", "text": text}], "isError": is_error}}
    if ident is not None:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": "method not found"}}
    return None


def main():
    postings = load_postings()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        response = handle(json.loads(line), postings)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
