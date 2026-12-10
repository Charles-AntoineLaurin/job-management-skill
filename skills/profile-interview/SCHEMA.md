# Fact base format

Files live in `memory/profile/`. Each file is Markdown. An entry is a level-2 heading followed by `- key: value` lines, one value per line (use `;` to separate several values). Keys and the values marked below are English and must be written exactly as shown; free text uses the person's language. Order fields as listed.

## experiences.md

```
## E1
- title: Junior analyst
- organization: Company name
- type: job | internship | project | volunteering | training | other
- start: 2019-06
- end: 2021-05 | present
- context: one sentence
- responsibilities: short list separated by ;
- status: confirmed | to-confirm
- source: person (2026-12-10) | document: cv.pdf
```

## achievements.md

```
## R1
- experience: E1
- summary: one sentence
- context: ...
- action: ...
- result: ...
- metric: the number as the person gave it | none
- metric_nature: confirmed | estimate | absent
- tools: Python; SQL
- skills: Python
- status: confirmed | to-confirm
- source: person (2026-12-10) | document: cv.pdf
```

Identifiers are never reused or renumbered. `metric: none` goes with `metric_nature: absent`.

## skills.md

```
## Python
- evidence: R1; R3 | none
- support: supported | declared-no-evidence
- status: confirmed | to-confirm
```

## education.md

```
## D1
- degree: ...
- institution: ...
- year: 2019
- status: confirmed | to-confirm
- source: person (2026-12-10)
```

## identity.md

`- key: value` lines (name, email, phone, city, links, work status). Store only what the person agreed to record.

## voice.md

Short bullet lists under `## Tone`, `## Phrasings` and `## Highlight`, `## Avoid`, using the person's own words and examples.

## open-questions.md

One bullet per open point: what is missing and why it matters.

## `source` values

`person (date)` when the person said it in a conversation. `document: <name>` for what was read in a file. An entry read from a document and then approved by the person uses `document: <name>; person (date)`.
