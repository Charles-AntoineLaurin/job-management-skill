---
name: job-setup
description: Set up the job-management workspace once: language, goals, field and level, CV template and where files are kept. Use when the user starts with these skills, wants to change their settings, or the configuration or template map is missing.
disable-model-invocation: true
---

# Job setup

Configure the workspace so the other skills know who they work for. Keep it short: five required questions, everything else has a default.

## Workspace

The workspace is the folder `${user_config.workspace_dir}`. If that text still appears literally or is empty, the workspace is the current directory. Scripts live in `${CLAUDE_SKILL_DIR}/scripts`; if that text appears literally, find the folder with Glob (`**/job-setup/scripts`). Work with `python3`, which needs `python-docx` for the template steps: when `explore.py` reports `python_docx: false`, give the person the command `python3 -m pip install python-docx` and wait. Never install anything silently.

## Rules

- Explore before asking: never ask what a script or a tool list can tell you.
- Ask one section at a time, with a recommended answer worded so that "yes" accepts it. Read [QUESTIONS.md](QUESTIONS.md) for the wording.
- Show a draft before writing it. Write only inside the workspace.
- A rerun keeps everything: show the current values and change only what the person asks.
- The scope is requests related to employment. Say so when a goal is outside it, and do not improvise.
- Never modify the person's original template; work on a copy in `memory/templates/`.
- Create nothing in the person's Drive or anywhere else without their explicit permission.
- Never submit or send anything.

## Process

1. **Explore.** Run `explore.py <workspace>`. If `git` is `NOT-IGNORED`, stop: explain that `memory/` and `out/` could be committed, offer to add them to the repository's `.gitignore`, and write nothing until that is done. Note which connectors are present (an Indeed connector, Google Drive or Docs) from your own tool list, and the language the person writes in. When a configuration exists, show it and switch to update mode.
2. **Required questions.** Language, goals, field and level with constraints, template, workspace folder.
3. **Template.** Copy the Word file into `memory/templates/`, inspect the copy with `${CLAUDE_SKILL_DIR}/../cv-tailor/scripts/docx_tool.py inspect`, and draft `memory/template-map.md` in the format of [../cv-tailor/TEMPLATE-MAP.md](../cv-tailor/TEMPLATE-MAP.md). Describe the map in plain words (sections found, page limit, language) and write it after the person confirms. Run `validate_map.py <workspace>` and fix the map until it prints `ok`. A template that cannot be filled reliably (scanned PDF, images of text, floating text boxes, unsupported format) is reported as unusable; offer to build a simple one after the profile interview. A Google Docs link needs the Google Drive or Docs connector: without it, say so and ask for a Word copy. With it, a `Candidatures` folder in the Drive is created only after explicit permission.
4. **Defaults.** Local tracker; job source `indeed-connector` when that connector is present, otherwise `pasted-links`; no schedule. Ask once, explicitly, whether anything must never be recorded about the person. Ask about the other defaults only when the person wants to change them.
5. **Write the configuration.** Show every value as a draft. After confirmation, run `config_tool.py set <workspace> '<json>'` (keys and values in [CONFIG.md](CONFIG.md)) and report what changed.
6. **Schedule.** Only when the person asks for a recurring search, follow [SCHEDULING.md](SCHEDULING.md).
7. **Close.** Summarise what was written. Suggest the profile interview next, and do not start it.
