"""Build the three fictional CV templates used by the tests.

Run once (``python tests/fixtures/templates/build_templates.py``); the generated .docx files are
committed. They hold fake data and have deliberately different structures, so that no skill can
rely on one particular layout.
"""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Cm

OUT = Path(__file__).parent

NAME = "Prénom Nom"
CONTACT = "ville · courriel@example.invalid · 555-0100"
SUMMARY = "Analyste de données avec plusieurs années d'expérience en SQL, Python et visualisation."
JOBS = [
    ("Analyste de données", "Entreprise A", "2021 – 2025",
     ["Construit des tableaux de bord de suivi", "Écrit les requêtes du reporting mensuel"]),
    ("Analyste junior", "Entreprise B", "2019 – 2021",
     ["Automatisé un rapport hebdomadaire", "Documenté la base clients"]),
]
SKILLS = ["SQL", "Python", "Power BI"]
EDUCATION = [("Baccalauréat en informatique", "Université fictive", "2019")]


def single_column(path: Path) -> None:
    d = Document()
    for s in d.sections:
        s.top_margin = s.bottom_margin = Cm(2)
    h = d.add_heading(NAME, level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = d.add_paragraph(CONTACT)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    d.add_heading("Sommaire", level=1)
    d.add_paragraph(SUMMARY)
    d.add_heading("Expérience", level=1)
    for title, org, dates, bullets in JOBS:
        d.add_paragraph(f"{title}, {org} ({dates})").runs[0].bold = True
        for b in bullets:
            d.add_paragraph(b, style="List Bullet")
    d.add_heading("Compétences", level=1)
    d.add_paragraph(", ".join(SKILLS))
    d.add_heading("Formation", level=1)
    for degree, school, year in EDUCATION:
        d.add_paragraph(f"{degree}, {school} ({year})")
    d.save(path)


def two_column(path: Path) -> None:
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Cm(1.5)
    d.add_heading(NAME, level=0)
    d.add_paragraph(CONTACT)
    table = d.add_table(rows=1, cols=2)
    left, right = table.rows[0].cells
    left.width, right.width = Cm(5.5), Cm(12)
    left.paragraphs[0].add_run("Compétences").bold = True
    for s in SKILLS:
        left.add_paragraph(s)
    left.add_paragraph("")
    left.paragraphs[-1].add_run("Formation").bold = True
    for degree, school, year in EDUCATION:
        left.add_paragraph(f"{degree}\n{school}, {year}")
    right.paragraphs[0].add_run("Profil").bold = True
    right.add_paragraph(SUMMARY)
    right.add_paragraph("").add_run("Expérience").bold = True
    for title, org, dates, bullets in JOBS:
        right.add_paragraph(f"{title} · {org} · {dates}").runs[0].italic = True
        for b in bullets:
            right.add_paragraph("• " + b)
    d.save(path)


def dense(path: Path) -> None:
    d = Document()
    for s in d.sections:
        s.top_margin = s.bottom_margin = Cm(1.2)
        s.left_margin = s.right_margin = Cm(1.2)
    normal = d.styles["Normal"]
    normal.font.size = Pt(9)
    normal.font.name = "Arial"
    d.add_paragraph().add_run(NAME.upper()).bold = True
    d.add_paragraph(CONTACT)
    for title in ("PROFIL", "EXPÉRIENCE", "COMPÉTENCES", "FORMATION"):
        t = d.add_table(rows=1, cols=2)
        t.style = "Table Grid"
        t.rows[0].cells[0].text = title
        body = t.rows[0].cells[1]
        body.width = Cm(14)
        if title == "PROFIL":
            body.text = SUMMARY
        elif title == "EXPÉRIENCE":
            body.text = ""
            for job_title, org, dates, bullets in JOBS:
                body.add_paragraph(f"{dates} | {job_title} | {org}").runs[0].bold = True
                for b in bullets:
                    body.add_paragraph("– " + b)
        elif title == "COMPÉTENCES":
            body.text = " | ".join(SKILLS)
        else:
            body.text = "; ".join(f"{a}, {b} ({c})" for a, b, c in EDUCATION)
        d.add_paragraph("")
    d.save(path)


if __name__ == "__main__":
    single_column(OUT / "single_column.docx")
    two_column(OUT / "two_column.docx")
    dense(OUT / "dense.docx")
    print("built", [p.name for p in OUT.glob("*.docx")])
