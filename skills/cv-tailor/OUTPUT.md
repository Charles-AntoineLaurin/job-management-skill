# Output of a tailoring run

## Folder

One folder per target in `out/applications/`, created with `application.py new-folder`: `<date>_<employer>_<role>`, ASCII, no special characters. The same employer and role reuse the folder.

## Files

| File | Content |
|---|---|
| `posting.md` | Posting text, link, date |
| `match.md` | Requirement table, blockers, score and reason, gaps, questions |
| `CV - <name> - <employer>.docx` | The CV (for a Google Docs template: a link file instead, `cv-link.md`) |
| `CV - <name> - <employer>.pdf` | Rendered CV, ready to attach |
| `trace.md` | Source of every CV line |

Names come from `application.py versioned-name`: a second version is `..._v2`, never a replacement. Everything is kept; nothing is deleted.

## trace.md

One line per paragraph of the CV: `ids | exact text`.

```
IDENTITY | Camille Roy · 555-0100
FIXED | Expérience
E2 | Analyste de données · Studio Fjord · 2021 – 2025
R3 | Construit un tableau de bord Power BI de suivi des abonnements
R3 | Utilisé par 12 personnes
skill:SQL; skill:Power BI | SQL, Power BI
```

Ids: `R` achievements, `E` experiences, `D` education, `skill:<name>`, `IDENTITY` for contact details from `identity.md`, `FIXED` for text identical to the template, `LABEL` for a short heading or label (at most 5 words, no digits) that you translated or reworded. Every number in a line must appear in the entries it cites.
