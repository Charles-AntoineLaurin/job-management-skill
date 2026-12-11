# job-management-skill

This project is composed of different skills meant to automate job applications, resume modifications and other task related to job applications.

The agent prepares; the person submits. See `GLOSSARY.md` for the vocabulary and `docs/needs.md` for the decisions.

## Install

```
/plugin install job-management --marketplace Charles-AntoineLaurin/job-management-skill
```

Claude Code asks for one setting: the workspace folder where your memory and generated files are kept. Keep it out of any git repository you publish. Then run `/job-management:job-setup`.

## Skills

| Skill | What it does |
|---|---|
| `job-setup` | One-time configuration: language, goals, field, CV template, workspace |
| `profile-interview` | Builds the fact base about the person by conversation |
| `cv-tailor` | Tailors a CV to a posting from confirmed facts, with a trace of every line |
| `job-discovery` | Finds postings through the Indeed connector, scores them, keeps the queue |
| `cover-letter` | Writes a short cover letter from confirmed facts and the person's own motivation |
| `linkedin-profile` | Prepares LinkedIn profile text to paste (headline, About, experiences, skills); never opens LinkedIn |

Typical order: setup, profile interview, then discovery and tailoring; a cover letter on request.

## Requirements for the skills

The CV skill runs small Python scripts: `python3` with `python-docx` (`python3 -m pip install python-docx`), `pypdf` is optional. LibreOffice is needed to render PDFs and check the page count; without it the CV is delivered as a Word file and the person is told the layout was not checked.

## Development

```
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest                      # offline tests (rendering tests need LibreOffice)
RUN_LIVE=1 .venv/bin/pytest -m live  # runs the real claude CLI; costs a few cents
```

Tests have one seam: a fixture workspace goes in, a skill runs against it through `claude -p`, and the files it leaves behind are checked. The Indeed connector is replaced by a fake MCP server (`tests/fake_indeed`). Personal data (`memory/`, `out/`) is never versioned.
