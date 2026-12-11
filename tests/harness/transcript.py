"""Parse the stream-json output of ``claude -p`` into a small object tests can assert on."""

from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    name: str
    input: dict


@dataclass
class Transcript:
    session_id: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    result_text: str = ""
    is_error: bool = False
    cost_usd: float = 0.0
    num_turns: int = 0
    mcp_servers: list[str] = field(default_factory=list)
    plugins: list[str] = field(default_factory=list)
    permission_denials: list = field(default_factory=list)

    def called(self, pattern: str) -> list[ToolCall]:
        import fnmatch

        return [c for c in self.tool_calls if fnmatch.fnmatch(c.name, pattern)]


def parse_stream(lines) -> Transcript:
    """Build a Transcript from an iterable of stream-json lines. Bad lines are skipped."""
    t = Transcript()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            t.session_id = event.get("session_id", t.session_id)
            t.mcp_servers = [s.get("name", "") for s in event.get("mcp_servers", [])]
            t.plugins = [p.get("name", "") for p in event.get("plugins", [])]
        elif kind == "assistant":
            for block in event.get("message", {}).get("content", []):
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    t.tool_calls.append(ToolCall(block.get("name", ""), block.get("input", {})))
        elif kind == "result":
            t.session_id = event.get("session_id", t.session_id)
            t.result_text = str(event.get("result", ""))
            t.is_error = bool(event.get("is_error", False))
            t.cost_usd = float(event.get("total_cost_usd", 0.0) or 0.0)
            t.num_turns = int(event.get("num_turns", 0) or 0)
            t.permission_denials = event.get("permission_denials", []) or []
    return t
