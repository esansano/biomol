#!/usr/bin/env python3
"""Genera dos PDFs a partir de las preguntas de preguntes.json.

- cuestionario.pdf: enunciados sin soluciones.
- cuestionario_solucion.pdf: enunciados con solución en negrita, explicación y referencia.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List
from xml.sax.saxutils import escape

try:
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import (
        BaseDocTemplate,
        Frame,
        PageBreak,
        PageTemplate,
        Paragraph,
        Spacer,
    )
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "La librería reportlab es necesaria. Instálala con: pip install reportlab"
    ) from exc


BASE_PATH = Path(__file__).resolve().parent
JSON_PATH = BASE_PATH / "preguntes.json"
OUTPUT_EXAM = BASE_PATH / "cuestionario.pdf"
OUTPUT_SOLUTIONS = BASE_PATH / "cuestionario_solucion.pdf"


def load_questions(path: Path) -> List[dict]:
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    return sorted(
        data,
        key=lambda q: (
            q.get("unit") or "",
            q.get("id") or 0,
        ),
    )


def build_styles():
    styles = getSampleStyleSheet()
    base = styles["Normal"]
    base.fontSize = 7
    base.leading = 9
    styles.add(
        ParagraphStyle(
            name="QuestionTitle",
            parent=styles["Heading3"],
            fontSize=8,
            leading=10,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="UnitTag",
            parent=styles["Normal"],
            fontSize=6,
            leading=8,
            textColor="#555555",
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Statement",
            parent=styles["Normal"],
            alignment=TA_LEFT,
            leftIndent=12,
            spaceAfter=1,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Option",
            parent=styles["Normal"],
            alignment=TA_LEFT,
            leftIndent=12,
            spaceAfter=1,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Explanation",
            parent=styles["Normal"],
            leftIndent=12,
            spaceBefore=6,
            spaceAfter=1,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Reference",
            parent=styles["Normal"],
            leftIndent=12,
            fontSize=6,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Normal"],
            fontSize=8,
            leftIndent=0,
            spaceBefore=3,
            spaceAfter=1,
        )
    )
    return styles


def question_story(
    questions: Iterable[dict],
    styles,
    *,
    include_solutions: bool,
) -> List:
    story = []
    for index, question in enumerate(questions, 1):
        story.append(
            Paragraph(
                f"{index}. {escape(question.get('question', '').strip())}",
                styles["QuestionTitle"],
            )
        )

        unit = (question.get("unit") or "").strip()
        if unit:
            story.append(Paragraph(escape(unit), styles["UnitTag"]))

        statements = question.get("options") or []
        if statements:
            story.append(Paragraph("Opciones:", styles["SectionHeading"]))
            for pos, statement in enumerate(statements, 1):
                story.append(
                    Paragraph(f"{pos}. {escape(statement)}", styles["Statement"])
                )

        possible = question.get("possible_answers") or []
        if possible:
            story.append(Paragraph("Respuestas:", styles["SectionHeading"]))
            correct_letter = (question.get("correct_answer") or "").strip().upper()
            for option in possible:
                option_text = option.strip()
                option_letter = option_text.split(":", 1)[0].strip().upper()
                if include_solutions and option_letter == correct_letter:
                    story.append(
                        Paragraph(f"<b>{escape(option_text)}</b>", styles["Option"])
                    )
                else:
                    story.append(Paragraph(escape(option_text), styles["Option"]))

        if include_solutions:
            explanation = (question.get("explanation") or "").strip()
            if explanation:
                story.append(
                    Paragraph(f"<b>Explicación:</b> {escape(explanation)}", styles["Explanation"])
                )
            reference = (question.get("reference") or "").strip()
            if reference:
                story.append(
                    Paragraph(f"<i>Referencia:</i> {escape(reference)}", styles["Reference"])
                )

        story.append(Spacer(1, 8))

        if (index % 25) == 0:
            story.append(PageBreak())

    return story


def build_pdf(output_path: Path, story: List):
    doc = BaseDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=48,
        bottomMargin=48,
    )
    column_gap = 12
    frame_width = (doc.width - column_gap) / 2
    frames = [
        Frame(
            doc.leftMargin,
            doc.bottomMargin,
            frame_width,
            doc.height,
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        ),
        Frame(
            doc.leftMargin + frame_width + column_gap,
            doc.bottomMargin,
            frame_width,
            doc.height,
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        ),
    ]
    template = PageTemplate(id="TwoColumns", frames=frames)
    doc.addPageTemplates([template])
    doc.build(story)


def main():
    questions = load_questions(JSON_PATH)
    styles = build_styles()

    exam_story = question_story(questions, styles, include_solutions=False)
    build_pdf(OUTPUT_EXAM, exam_story)

    solutions_story = question_story(questions, styles, include_solutions=True)
    build_pdf(OUTPUT_SOLUTIONS, solutions_story)

    print(f"Generados: {OUTPUT_EXAM.name} y {OUTPUT_SOLUTIONS.name}")


if __name__ == "__main__":
    main()
