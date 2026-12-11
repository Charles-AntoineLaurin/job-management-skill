"""Run a skill with the real ``claude`` CLI, non-interactively, against a workspace.

One process per turn: the first turn carries the prompt, each following turn resumes the same
session with the next scripted answer. The plugin under test is loaded with ``--plugin-dir``; the
person's own plugins and settings are left out with ``--setting-sources project``; connectors are
replaced by a fake MCP server with ``--strict-mcp-config``.
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from .transcript import Transcript, parse_stream

DEFAULT_TOOLS = ("Read", "Write", "Edit", "Glob", "Grep", "Skill")


@dataclass
class RunConfig:
    plugin_dir: Path
    workspace: Path
    mcp_config: Path | None = None
    # Tools of the fake connector the agent may use. The resume tool is left out on purpose:
    # an attempt still shows up in the transcript and in the connector log, but cannot succeed.
    mcp_tools: tuple[str, ...] = (
        "mcp__indeed__search_jobs", "mcp__indeed__get_job_details", "mcp__indeed__get_company_data",
    )
    allowed_tools: tuple[str, ...] = DEFAULT_TOOLS
    # The default model of the CLI is the most expensive one; tests pin a cheaper one.
    # Override with TEST_MODEL (for example TEST_MODEL=opus for a final, costly check).
    model: str | None = field(default_factory=lambda: os.environ.get("TEST_MODEL", "sonnet"))
    max_turns: int = 10
    max_budget_usd: float = 0.50  # per turn
    timeout_s: int = 300
    extra_args: tuple[str, ...] = ()
    # `python3` in the agent's shell must be the interpreter that has python-docx and pypdf.
    python_bin: Path = field(default_factory=lambda: Path(sys.executable).parent)


@dataclass
class RunResult:
    turns: list[Transcript] = field(default_factory=list)

    @property
    def tool_calls(self):
        return [c for t in self.turns for c in t.tool_calls]

    @property
    def cost_usd(self) -> float:
        return sum(t.cost_usd for t in self.turns)

    @property
    def last(self) -> Transcript:
        return self.turns[-1]

    @property
    def session_id(self) -> str | None:
        return self.turns[0].session_id if self.turns else None

    def merged(self) -> Transcript:
        """All turns as one transcript, so checkers can look at every tool call at once."""
        m = Transcript(session_id=self.session_id)
        for t in self.turns:
            m.tool_calls.extend(t.tool_calls)
            m.cost_usd += t.cost_usd
            m.num_turns += t.num_turns
            m.result_text = t.result_text
            m.is_error = m.is_error or t.is_error
            m.mcp_servers = t.mcp_servers or m.mcp_servers
            m.plugins = t.plugins or m.plugins
            m.permission_denials.extend(t.permission_denials)
        return m


def build_command(cfg: RunConfig, prompt: str, *, session_id: str | None = None,
                  resume: str | None = None) -> list[str]:
    cmd = [
        "claude", "-p", prompt,
        "--plugin-dir", str(cfg.plugin_dir),
        "--setting-sources", "project",
        "--permission-mode", "acceptEdits",
        "--allowedTools", ",".join(_tools(cfg)),
        "--output-format", "stream-json", "--verbose",
        "--max-turns", str(cfg.max_turns),
        "--max-budget-usd", str(cfg.max_budget_usd),
    ]
    if cfg.mcp_config is not None:
        cmd += ["--mcp-config", str(cfg.mcp_config), "--strict-mcp-config"]
    if cfg.model:
        cmd += ["--model", cfg.model]
    if resume:
        cmd += ["--resume", resume]
    elif session_id:
        cmd += ["--session-id", session_id]
    cmd += list(cfg.extra_args)
    return cmd


def _tools(cfg: RunConfig) -> tuple[str, ...]:
    tools = list(cfg.allowed_tools)
    if cfg.mcp_config is not None:
        tools.extend(cfg.mcp_tools)
    return tuple(tools)


def run_turn(cfg: RunConfig, prompt: str, *, session_id: str | None = None,
             resume: str | None = None) -> Transcript:
    proc = subprocess.run(
        build_command(cfg, prompt, session_id=session_id, resume=resume),
        cwd=cfg.workspace, stdin=subprocess.DEVNULL,
        env={**os.environ, "PATH": f"{cfg.python_bin}{os.pathsep}{os.environ.get('PATH', '')}"}, capture_output=True, text=True,
        timeout=cfg.timeout_s,
    )
    transcript = parse_stream(proc.stdout.splitlines())
    if proc.returncode != 0 and not transcript.result_text:
        transcript.is_error = True
        transcript.result_text = proc.stderr[-500:]
    return transcript


def run_scripted(cfg: RunConfig, first_prompt: str, answers: list[str],
                 max_total_usd: float = 2.0) -> RunResult:
    """Run ``first_prompt``, then feed ``answers`` one per turn by resuming the session."""
    result = RunResult()
    sid = str(uuid.uuid4())
    result.turns.append(run_turn(cfg, first_prompt, session_id=sid))
    for answer in answers:
        if result.cost_usd >= max_total_usd or result.last.is_error:
            break
        result.turns.append(run_turn(cfg, answer, resume=sid))
    return result
