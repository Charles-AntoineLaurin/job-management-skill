# Letter form, motivation file and trace

## Form

- One page. At most three body paragraphs and about 250 words in total.
- Paragraph 1: a hook tied to the posting, with the person's own motivation. Paragraph 2: the two most relevant confirmed achievements. Paragraph 3: a short close.
- No stock phrases ("I am writing to express my keen interest", "je suis une personne dynamique"). Say something specific or leave it out.
- Not counted as paragraphs: sender block, date, recipient, salutation, closing, signature.

## letter_tool.py spec

```
{"sender": ["Name", "email", "phone"], "date": "11 décembre 2026", "recipient": ["Employer"],
 "salutation": "Madame, Monsieur,", "paragraphs": ["...", "...", "..."],
 "closing": "Cordialement,", "signature": "Name"}
```

The sender lines come from `identity.md`. The recipient is the employer named in `posting.md`.

## motivation.md (in the target folder)

```
# Motivation

## M1
- statement: what the person said, in their words
- source: person (2026-12-11)
```

Append only; the next entry takes the next number. Never edit a statement.

## Trace file

One line per paragraph of the letter: `ids | exact text`.

```
IDENTITY | Camille Roy
DATE | 11 décembre 2026
FORMULA | Madame, Monsieur,
M1 | Votre travail en analyse produit m'attire.
R3 | J'ai construit un tableau de bord Power BI ...
FORMULA | Cordialement,
```

Ids: `R`, `E`, `D` entries of the fact base; `skill:<name>`; `M<n>` a motivation statement; `IDENTITY` for contact details and the employer name; `DATE` for today's date; `FORMULA` for a salutation or closing (at most 12 words, no digits). Every number in a line must appear in the entries it cites.
