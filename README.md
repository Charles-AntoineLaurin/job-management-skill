# job-management-skill

This project is composed of different skills meant to automate job applications, resume modifications and other task related to job applications.

The agent prepares; the person submits. See `GLOSSARY.md` for the vocabulary and `docs/needs.md` for the decisions.

## Development

```
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest                      # offline tests (rendering tests need LibreOffice)
RUN_LIVE=1 .venv/bin/pytest -m live  # runs the real claude CLI; costs a few cents
```

Tests have one seam: a fixture workspace goes in, a skill runs against it through `claude -p`, and the files it leaves behind are checked. The Indeed connector is replaced by a fake MCP server (`tests/fake_indeed`). Personal data (`memory/`, `out/`) is never versioned.
