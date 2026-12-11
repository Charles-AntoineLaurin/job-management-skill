# Profile file, positioning and trace

## linkedin-profile.md

```
# LinkedIn profile text (v1)

## Headline
Analyste de données | SQL, Python, Power BI

## About
First paragraph.

Second paragraph.

## Experience: E2
- Up to three bullets, each from an achievement of E2

## Experience: E1
- ...

## Skills
SQL; Python; Power BI

## Education
Degree, institution (year)

## Notes for the person (not for LinkedIn)
- What changed against the current text; claims of the current text that are not in the fact base
```

- One `## Experience: E<n>` section per confirmed experience worth showing, citing only achievements of that experience.
- The Skills line lists only skills that are confirmed and supported, separated by `;`.
- Everything under "Notes for the person" is for the person only and is not checked.

## Limits

The checker uses prudent limits because LinkedIn does not state them on its help pages (except up to 100 skills): headline 120 characters, About 2000, each experience description 1500, three bullets per experience. The person compares the counts with LinkedIn's own counter.

## positioning.md (in `out/linkedin/`)

```
# Positioning

## P1
- statement: what the person said, in their words
- source: person (2026-12-11)
```

Append only; the next entry takes the next number. Never edit a statement.

## Trace file

One line per line of text of the profile file (bullets without their dash): `ids | exact text`.

```
P1 | Je transforme des données en décisions simples pour les équipes produit.
skill:SQL; skill:Power BI | Analyste de données | SQL, Power BI
R3 | Utilisé par 12 personnes
D1 | Baccalauréat en informatique, Université fictive (2019)
skill:SQL; skill:Power BI | SQL; Power BI
```

Ids: `R`, `E`, `D` entries of the fact base; `skill:<name>`; `P<n>` a positioning statement. Contact details, formulas and motivation statements are not allowed. Every number in a line must appear in the entries it cites.

## Official data export

LinkedIn offers "Download your data" in its settings (the official help page says it covers positions, skills, education and more, and that the About text can take up to 48 hours). The page does not state the file format. Read whatever text or file the person gives.
