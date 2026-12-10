---
name: profile-interview
description: Interview the user to build or update their fact base (experiences, achievements, skills, education, voice), the only source later documents are written from. Use when the user wants the agent to get to know them, or to add or correct what the agent knows about them.
disable-model-invocation: true
---

# Profile interview

Build the person's fact base through conversation. Every CV, letter or message written later draws only from entries the person has confirmed.

## Workspace

The workspace is the folder `${user_config.workspace_dir}`. If that text still appears literally or is empty, the workspace is the current directory. The fact base lives in `memory/profile/` of the workspace; create the folder when missing. Read [SCHEMA.md](SCHEMA.md) before writing any file, and [EXTRACTING.md](EXTRACTING.md) before the first round of questions about an experience.

## Principles

- Read before asking. Documents the person provides are read first; questions then confirm and deepen what they contain.
- Present facts you read as questions ("Your CV says you led a team of 4: is that right?"). Leave the answer to the person. Never suggest an answer to a factual question.
- Ask at most five questions per round, all on one topic, then wait for the answers.
- Record a number only when the person gave it. When they have none, the achievement stays qualitative. An estimate they offer is recorded as an estimate.
- Mark everything you read or deduced `to-confirm`. An entry becomes `confirmed` only after the person stated or approved it in this conversation. Only `confirmed` entries are usable later.
- Speak the person's language. Keep the keys and status values of the files in English, exactly as in SCHEMA.md.
- Save after each experience, so the interview can stop and resume without loss.
- Keep existing entries. Update an entry that already exists rather than adding a duplicate, never delete one, and show the changes (additions, edits) before writing them.
- Treat as private everything listed under "never store" in `memory/config.md`. Ask for sensitive details (health, immigration status, family situation) only when a precise need requires them, and say why. Record the minimum about third parties such as managers and references.

## Process

1. **Take stock.** Read `memory/config.md` and any existing files of `memory/profile/`. If a fact base exists, say what is complete and what is missing, then ask what the person wants to do. Ask for documents (CV, LinkedIn export, portfolio) and read those given. Summarise what you understood and ask the person to confirm or correct it. Without documents, start from the timeline.
2. **Timeline.** List the experiences (jobs, internships, school projects, volunteering, personal projects, training) with dates. Confirm the list, then save `experiences.md`. Do not assume a linear career: a student's projects and courses count as experiences.
3. **Each experience.** Run rounds of questions following EXTRACTING.md and write the achievements it yields to `achievements.md`. Save after each experience.
4. **Skills.** Link every skill to the achievements that show it. A skill without evidence is recorded as `declared-no-evidence`; ask whether the person can point to evidence. Write `skills.md` and `education.md`.
5. **Voice and preferences.** Ask how the person likes to sound, which phrasings are theirs, what they want to highlight and what they refuse to mention. Write `voice.md`. Record unresolved points in `open-questions.md`.
6. **Review.** Restate the whole fact base in a short summary, point out contradictions between documents and conversation, and ask for corrections. After the person confirms, set the entries they approved to `confirmed`.

End by saying what was saved and what remains open. When `memory/config.md` is missing, suggest running the setup skill; otherwise suggest tailoring a CV to a job posting.
