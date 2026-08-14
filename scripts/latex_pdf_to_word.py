from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
DELIVERABLES = ROOT / "deliverables"
PAGE_IMAGE = DELIVERABLES / "ritmoedge-actividad-1-page.png"
OUTPUT = DELIVERABLES / "ritmoedge-actividad-1.docx"


def main() -> None:
    if not PAGE_IMAGE.exists():
        raise FileNotFoundError(PAGE_IMAGE)

    document = Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Cm(29.7)
    section.page_height = Cm(21.0)
    section.top_margin = Inches(0.08)
    section.bottom_margin = Inches(0.08)
    section.left_margin = Inches(0.12)
    section.right_margin = Inches(0.12)
    section.header_distance = Inches(0)
    section.footer_distance = Inches(0)

    normal = document.styles["Normal"]
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1
    inline_shape = paragraph.add_run().add_picture(str(PAGE_IMAGE), width=Inches(11.43))
    inline_shape._inline.docPr.set(
        "descr",
        "Informe RitmoEdge: arquitectura, reconocimiento continuo, iteraciones y fusión de sensores",
    )

    document.core_properties.title = "RitmoEdge - Actividad 1"
    document.core_properties.subject = "Informe de una página generado desde la composición LaTeX"
    document.core_properties.keywords = "Edge Impulse, audio, acelerómetro, edge computing"
    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
