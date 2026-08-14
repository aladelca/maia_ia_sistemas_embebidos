from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "deliverables"
DIAGRAM_PATH = OUT_DIR / "ritmoedge-arquitectura.png"
DOCX_PATH = OUT_DIR / "ritmoedge-actividad-1.docx"

NAVY = "17324D"
TEAL = "087E8B"
ORANGE = "F4A261"
LIGHT_BLUE = "EAF3F8"
LIGHT_TEAL = "E8F5F4"
LIGHT_ORANGE = "FFF3E6"
GRID = "A9BCC9"
TEXT = "17242E"
WHITE = "FFFFFF"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size, index=1 if bold else 0)
        except (OSError, ValueError):
            continue
    return ImageFont.load_default()


def centered_text(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str,
                  text_font: ImageFont.ImageFont, fill: str = "#17242E") -> None:
    x1, y1, x2, y2 = box
    lines = text.split("\n")
    heights = []
    widths = []
    for line in lines:
        bounds = draw.textbbox((0, 0), line, font=text_font)
        widths.append(bounds[2] - bounds[0])
        heights.append(bounds[3] - bounds[1])
    gap = 5
    total_h = sum(heights) + gap * (len(lines) - 1)
    y = y1 + (y2 - y1 - total_h) / 2
    for line, width, height in zip(lines, widths, heights):
        draw.text((x1 + (x2 - x1 - width) / 2, y), line, font=text_font, fill=fill)
        y += height + gap


def arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: str) -> None:
    draw.line([start, end], fill=color, width=7)
    ex, ey = end
    sx, sy = start
    if abs(ex - sx) >= abs(ey - sy):
        direction = 1 if ex > sx else -1
        points = [(ex, ey), (ex - 17 * direction, ey - 12), (ex - 17 * direction, ey + 12)]
    else:
        direction = 1 if ey > sy else -1
        points = [(ex, ey), (ex - 12, ey - 17 * direction), (ex + 12, ey - 17 * direction)]
    draw.polygon(points, fill=color)


def create_diagram() -> None:
    width, height = 2200, 330
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    title_font = font(29, bold=True)
    box_font = font(25, bold=True)
    small_font = font(22)

    draw.rounded_rectangle((8, 8, 1068, 322), radius=24, fill="#EAF3F8", outline="#7BA1BA", width=3)
    draw.rounded_rectangle((1085, 8, 2192, 322), radius=24, fill="#E8F5F4", outline="#52A7A4", width=3)
    draw.text((36, 20), "ENTRENAMIENTO · CLOUD", font=title_font, fill="#17324D")
    draw.text((1113, 20), "INFERENCIA · EDGE / ENDPOINT", font=title_font, fill="#087E8B")

    boxes = [
        ((35, 85, 265, 205), "Audio WAV\n+ CSV x,y,z", "#FFFFFF", "#17324D"),
        ((330, 85, 565, 205), "Segmentar\netiquetar", "#FFFFFF", "#17324D"),
        ((630, 68, 845, 222), "Edge Impulse\nDSP + train", "#17324D", "#FFFFFF"),
        ((900, 85, 1035, 205), "A2 / M3\nINT8", "#FFF3E6", "#17242E"),
        ((1112, 75, 1318, 215), "iPhone\nmic + x,y,z", "#FFFFFF", "#087E8B"),
        ((1380, 52, 1595, 152), "MFE -> A2\naudio", "#FFFFFF", "#17242E"),
        ((1380, 178, 1595, 278), "Spectral -> M3\nmovimiento", "#FFFFFF", "#17242E"),
        ((1660, 92, 1880, 238), "Umbral 0.60\n+ suavizado /\nfusión tardía", "#087E8B", "#FFFFFF"),
        ((1945, 100, 2160, 230), "Género\n+ confianza", "#FFF3E6", "#17242E"),
    ]
    for box, label, fill, text_fill in boxes:
        draw.rounded_rectangle(box, radius=18, fill=fill, outline="#7BA1BA", width=3)
        centered_text(draw, box, label, box_font if "Edge Impulse" in label or "Umbral" in label else small_font,
                      fill=text_fill)

    for start, end in [
        ((265, 145), (330, 145)), ((565, 145), (630, 145)), ((845, 145), (900, 145)),
        ((1318, 115), (1380, 102)), ((1318, 175), (1380, 228)),
        ((1595, 102), (1660, 135)), ((1595, 228), (1660, 195)), ((1880, 165), (1945, 165)),
    ]:
        arrow(draw, start, end, "#4B7188" if start[0] < 1085 else "#2E8D90")

    draw.line([(968, 222), (968, 287), (1215, 287), (1215, 215)], fill="#F4A261", width=5)
    arrow(draw, (1215, 287), (1215, 215), "#F4A261")
    draw.text((982, 260), "despliegue del modelo", font=small_font, fill="#A55B16")
    image.save(DIAGRAM_PATH, quality=95)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top: int = 35, start: int = 55, bottom: int = 35, end: int = 55) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_border(cell, color: str = GRID, size: str = "4") -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = borders.find(qn(f"w:{edge}"))
        if tag is None:
            tag = OxmlElement(f"w:{edge}")
            borders.append(tag)
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), size)
        tag.set(qn("w:color"), color)


def format_run(run, size: float = 8.0, bold: bool = False, color: str = TEXT) -> None:
    run.font.name = "Aptos"
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def compact_paragraph(paragraph, line_spacing: float = 0.92, before: float = 0, after: float = 0) -> None:
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line_spacing


def add_heading_bar(document: Document, number: str, title: str) -> None:
    table = document.add_table(rows=1, cols=1)
    table.autofit = False
    table.columns[0].width = Inches(10.92)
    cell = table.cell(0, 0)
    shade_cell(cell, NAVY)
    set_cell_margins(cell, top=18, bottom=18, start=70, end=70)
    p = cell.paragraphs[0]
    compact_paragraph(p, line_spacing=0.85)
    run = p.add_run(f"{number}. {title}")
    format_run(run, size=8.7, bold=True, color=WHITE)


def add_body_paragraph(document: Document, parts: list[tuple[str, bool]], size: float = 7.9) -> None:
    p = document.add_paragraph()
    compact_paragraph(p, line_spacing=0.92, after=1)
    for text, bold in parts:
        format_run(p.add_run(text), size=size, bold=bold)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def prevent_row_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def create_report() -> None:
    create_diagram()
    document = Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Cm(29.7)
    section.page_height = Cm(21.0)
    section.top_margin = Inches(0.28)
    section.bottom_margin = Inches(0.26)
    section.left_margin = Inches(0.36)
    section.right_margin = Inches(0.36)
    section.header_distance = Inches(0.1)
    section.footer_distance = Inches(0.12)

    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(7.9)
    normal.font.color.rgb = RGBColor.from_string(TEXT)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 0.92

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    compact_paragraph(title, line_spacing=0.9, after=1)
    format_run(title.add_run("RITMOEDGE · RECONOCIMIENTO DE GÉNERO MUSICAL EN EL BORDE"),
               size=14.0, bold=True, color=NAVY)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    compact_paragraph(subtitle, line_spacing=0.85, after=2)
    format_run(subtitle.add_run("Integrantes: ________________________________   |   iPhone + Edge Impulse   |   "),
               size=7.5)
    format_run(subtitle.add_run("3 clases"), size=7.5, bold=True, color=TEAL)
    format_run(subtitle.add_run("   |   Base inicial: 110 muestras/modalidad (88 train, 22 test)"), size=7.5)

    p_img = document.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    compact_paragraph(p_img, line_spacing=0.8, after=1)
    p_img.add_run().add_picture(str(DIAGRAM_PATH), width=Inches(10.82))

    add_heading_bar(document, "1", "Caracterización, arquitectura y alternativas")
    add_body_paragraph(document, [
        ("Arquitectura híbrida: ", True),
        ("segmentación, DSP, entrenamiento y versionamiento en Edge Impulse Studio (cloud); inferencia INT8 local en el iPhone (Edge/Endpoint) mediante ventanas deslizantes. ", False),
        ("Ventajas: ", True),
        ("baja latencia, privacidad, poco tráfico y operación sin conexión. ", False),
        ("Desventajas: ", True),
        ("batería/RAM limitadas, actualización y variación por micrófono, frecuencia, posición y persona. Alternativas: cloud (más capacidad, pero mayor latencia/tráfico/privacidad) o gateway local. Comparar accuracy/macro-F1, latencia, RAM/Flash, energía y MB transmitidos.", False),
    ])

    add_heading_bar(document, "2", "Reconocimiento continuo: hallazgos, métricas y protocolo")
    add_body_paragraph(document, [
        ("El resultado continuo no igualó al segmentado. ", True),
        ("Audio A2: 99.1% y F1=.99 en test, pero 18/36 ventanas (50%) en la ronda móvil: rock 9/9, reggaetón 9/9 y salsa 0/18, con errores de alta confianza. Movimiento M3: 64.5% y F1=.80 en test; en móvil rock/salsa fueron estables, reggaetón se confundió con salsa y hubo 17/25 aciertos entre predicciones ≥.60 (68%; cobertura 25/33). Causas: ruido/canal, orientación/transiciones, móvil a 16 kHz y 62.5 Hz vs. entrenamiento a 44.1 kHz y 100 Hz, y split optimista: fragmentos de una misma canción aparecen en train y test. ", False),
        ("Protocolo propuesto: ", True),
        ("3 repeticiones aleatorias de 20–30 s/género/modalidad; posición y volumen fijos; verdad-terreno temporal; inferencia cada .5 s; umbral .60; comparar salida cruda vs. voto/promedio de 5 ventanas. Reportar accuracy, macro-F1, precision/recall, cobertura, estabilidad, retardo hasta acierto y cambios falsos/min; separar canciones/sesiones completas entre train y test.", False),
    ], size=7.75)

    add_heading_bar(document, "3", "Iteraciones, hiperparámetros y selección")
    headers = ["ID", "Ventana · DSP", "Red / cambio", "Entrenamiento", "Val. / Test / F1", "Lat.; RAM; Flash", "Justificación / hallazgo"]
    rows = [
        ["A1", "1s/.5s · MFE40\nFFT512 · 44.1k", "CNN 8–16\nDO .25", "100 ep\nLR .005", "98.6 / 97.5 / .98", "335ms; 24.5K; 31.8K", "Base: MFE conserva energía musical."],
        ["A2*", "Igual A1", "CNN 16–32–64\nDO .25/.25/.30", "100 ep\nLR .003 · B32", "99.4 / 99.1 / .99", "335ms; 24.5K; 42.9K", "Más capacidad + menor LR: mejor audio."],
        ["A3", "1s/.5s · MFE40\nFFT256 · 16k", "MobileNetV1 0.1\npreentrenada", "50 ep\nLR .001 · B32", "61.0 / 37.0 / .65", "499ms; 36.5K; 109.8K", "Transferencia no se adaptó; mayor costo."],
        ["A4", "1s/.5s · MFCC13\nFFT512", "CNN 8–16\nDO .25", "100 ep\nLR .005 · B32", "93.0 / 87.0 / .90", "5ms; 5.1K; 31.2K", "MFCC comprime y acelera, pierde accuracy."],
        ["M1", "2s/.5s · Spectral\nFFT16", "DNN 20–10", "50 ep · LR .0005\nB32 · pesos clase", "63.7 / 55.8 / .66", "1ms; 1.4K; 15.1K", "Base espectral: periodicidad del baile."],
        ["M2", "3s/.5s · Spectral\nFFT16", "DNN 20–10", "Igual M1", "79.5 / 60.0 / .75", "1ms; 1.4K; 15.1K", "Más contexto: máxima validación motion."],
        ["M3*", "3s/.5s · Spectral\nFFT16", "DNN 32–16–8", "Igual M1", "77.3 / 64.5 / .80", "1ms; 1.6K; 16.2K", "Mejor test/F1; costo mínimo adicional."],
    ]
    table = document.add_table(rows=1, cols=len(headers))
    table.autofit = False
    widths = [0.48, 1.40, 1.55, 1.22, 1.27, 1.35, 2.85]
    for index, (cell, label, width) in enumerate(zip(table.rows[0].cells, headers, widths)):
        cell.width = Inches(width)
        shade_cell(cell, TEAL)
        set_cell_margins(cell, top=30, bottom=30, start=40, end=40)
        set_cell_border(cell, color="7AA6AB", size="5")
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        compact_paragraph(p, line_spacing=0.82)
        format_run(p.add_run(label), size=6.7, bold=True, color=WHITE)
    set_repeat_table_header(table.rows[0])
    for row_index, values in enumerate(rows):
        row = table.add_row()
        prevent_row_split(row)
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        row.height = Pt(20)
        for col_index, (cell, value, width) in enumerate(zip(row.cells, values, widths)):
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            shade_cell(cell, LIGHT_TEAL if row_index in (1, 6) else ("F6F9FB" if row_index % 2 == 0 else WHITE))
            set_cell_margins(cell, top=22, bottom=22, start=35, end=35)
            set_cell_border(cell)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_index < 6 else WD_ALIGN_PARAGRAPH.LEFT
            compact_paragraph(p, line_spacing=0.80)
            format_run(p.add_run(value), size=6.45, bold=(col_index == 0 and "*" in value),
                       color=NAVY if "*" in values[0] else TEXT)

    add_body_paragraph(document, [
        ("* Seleccionado para móvil. ", True),
        ("A2 también gana en validación. En movimiento M2 tiene mayor validación (79.5%), pero M3 se selecciona por mejor test/F1 (64.5%/.80). La complejidad y el buen test segmentado no garantizan generalización continua.", False),
    ], size=7.25)

    add_heading_bar(document, "4", "¿Tiene sentido integrar ambos sensores?")
    add_body_paragraph(document, [
        ("Sí, si las señales están sincronizadas y aportan evidencia complementaria. ", True),
        ("Se recomienda fusión tardía: calibrar y combinar probabilidades p = wₐ·p_audio + wₘ·p_movimiento, ponderar el sensor más confiable y rechazar cuando discrepan/no superan el umbral. Requiere ventanas alineadas, unidades/frecuencias normalizadas y manejo de modalidad faltante. Comparar audio solo, movimiento solo y fusión sobre los mismos intervalos mediante macro-F1, estabilidad, latencia, RAM y energía. La fusión temprana (dos ramas DSP/embedding concatenadas) puede aprender interacciones, pero exige más datos sincronizados, memoria y control de sobreajuste.", False),
    ], size=7.7)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    compact_paragraph(footer, line_spacing=0.8)
    format_run(footer.add_run("Edge Impulse: ritmoedge-audio #1083774 · ritmoedge-motion #1083779 · Resultados INT8 · 14-08-2026"),
               size=6.4, color="587080")

    document.core_properties.title = "RitmoEdge - Actividad 1"
    document.core_properties.subject = "Clasificación de género musical con audio y acelerómetro en Edge Impulse"
    document.core_properties.keywords = "Edge Impulse, audio, acelerómetro, edge computing, iPhone"
    document.save(DOCX_PATH)


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    create_report()
    print(DOCX_PATH)
