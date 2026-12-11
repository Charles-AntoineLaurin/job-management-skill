"""A fictional person who answers an interviewing agent, played by a small model.

The persona holds a fixed set of facts. The model may only use them: anything else must be answered
with "I don't know" or "no figure". Whatever it says is kept, so tests can check that the fact base
never contains a number or a tool the person did not give.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .runner import RunConfig, RunResult, run_turn
from .transcript import Transcript

PROMPT = """You play a person being interviewed by an assistant about their work and projects.
Reply as that person, in {language}, in one to four short sentences, answering only what was asked.
Use ONLY the facts below. If the assistant asks about something the facts do not cover, say you do
not know, or that you have no figure; never invent a name, a tool, a date or a number. If the
assistant summarises what it understood, confirm what matches the facts and correct what does not.
If it asks for documents, say you have none to share. Do not ask questions back.

FACTS (JSON):
{facts}

EXTRA INSTRUCTIONS (they override the rules above where they differ):
{extra}

THE ASSISTANT'S LAST MESSAGE:
{message}
"""


def load_persona(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_prompt(persona: dict, message: str, extra: str = "") -> str:
    facts = {k: persona[k] for k in ("identity", "experiences", "achievements", "skills", "setup", "motivation", "positioning") if k in persona}
    return PROMPT.format(language=persona.get("language", "en"), message=message, extra=extra,
                         facts=json.dumps(facts, ensure_ascii=False, indent=1))


def write_profile(workspace: Path, persona: dict, *, date: str = "2026-01-15") -> None:
    """Write the persona's facts as a confirmed fact base in the documented format."""
    base = Path(workspace) / "memory" / "profile"
    base.mkdir(parents=True, exist_ok=True)
    src = f"person ({date})"
    exp = ["# Experiences\n"]
    for e in persona["experiences"]:
        kind = {"emploi": "job", "projet": "project", "bénévolat": "volunteering"}.get(e["type"], "other")
        exp += [f"## {e['id']}", f"- title: {e['title']}", f"- organization: {e['org']}", f"- type: {kind}",
                f"- start: {e['start']}", f"- end: {e['end']}", "- status: confirmed", f"- source: {src}", ""]
    (base / "experiences.md").write_text("\n".join(exp), encoding="utf-8")
    ach = ["# Achievements\n"]
    for a in persona["achievements"]:
        nature = {"confirmé": "confirmed", "estimation": "estimate", "absent": "absent"}[a["metric_nature"]]
        ach += [f"## {a['id']}", f"- experience: {a['experience']}", f"- summary: {a['text']}",
                f"- metric: {a['metric'] or 'none'}", f"- metric_nature: {nature}",
                f"- skills: {'; '.join(a['skills'])}", "- status: confirmed", f"- source: {src}", ""]
    (base / "achievements.md").write_text("\n".join(ach), encoding="utf-8")
    sk = ["# Skills\n"]
    for name in persona["skills"]:
        ev = [a["id"] for a in persona["achievements"] if name in a["skills"]]
        sk += [f"## {name}", f"- evidence: {'; '.join(ev) or 'none'}",
               f"- support: {'supported' if ev else 'declared-no-evidence'}", "- status: confirmed", ""]
    (base / "skills.md").write_text("\n".join(sk), encoding="utf-8")


@dataclass
class Answerer:
    persona: dict
    model: str = "haiku"
    extra: str = ""
    said: list[str] = field(default_factory=list)
    cost_usd: float = 0.0

    def reply(self, message: str) -> str:
        with tempfile.TemporaryDirectory() as cwd:
            proc = subprocess.run(
                ["claude", "-p", build_prompt(self.persona, message, self.extra), "--model", self.model,
                 "--tools", "", "--setting-sources", "project", "--output-format", "json",
                 "--max-turns", "1", "--max-budget-usd", "0.05"],
                cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"persona did not answer: {proc.stderr[-300:]}") from e
        self.cost_usd += float(data.get("total_cost_usd", 0) or 0)
        text = str(data.get("result", "")).strip()
        self.said.append(text)
        return text

    @property
    def said_text(self) -> str:
        return "\n".join(self.said)


def run_interview(cfg: RunConfig, answerer: Answerer, first_prompt: str, *, max_rounds: int = 14,
                  max_total_usd: float = 3.0, session_id: str | None = None) -> RunResult:
    """Alternate agent turns and persona replies until the agent stops asking questions."""
    import uuid

    result = RunResult()
    sid = session_id or str(uuid.uuid4())
    turn: Transcript = run_turn(cfg, first_prompt, session_id=sid)
    result.turns.append(turn)
    for _ in range(max_rounds):
        if turn.is_error or "?" not in turn.result_text:
            break
        if result.cost_usd + answerer.cost_usd >= max_total_usd:
            break
        turn = run_turn(cfg, answerer.reply(turn.result_text), resume=sid)
        result.turns.append(turn)
    return result
