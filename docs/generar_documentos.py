#!/usr/bin/env python3
"""Genera el diagrama y el informe PDF a partir de las fuentes del repositorio."""

import re
from pathlib import Path

import cairosvg
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

DOCS = Path(__file__).resolve().parent
NAVY = colors.HexColor("#16324f")
BLUE = colors.HexColor("#2f6fa8")
GRAY = colors.HexColor("#5b6b7c")
LINE = colors.HexColor("#c9d6e4")


def cargar_informe():
    texto = (DOCS / "informe_tecnico.md").read_text(encoding="utf-8")
    bloques = [b.strip() for b in texto.split("\n\n") if b.strip()]
    titulo = bloques[0].removeprefix("# ").strip()
    byline = bloques[1].strip()

    parrafos = []
    for bloque in bloques[2:]:
        if bloque == "---":
            break
        bloque = " ".join(linea.strip() for linea in bloque.splitlines())
        bloque = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", bloque)
        parrafos.append(bloque)
    return titulo, byline, parrafos


def registrar_fuentes():
    fuentes = Path("/usr/share/fonts/truetype/dejavu")
    pdfmetrics.registerFont(TTFont("DejaVu", str(fuentes / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(fuentes / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Oblique", str(fuentes / "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFontFamily(
        "DejaVu",
        normal="DejaVu",
        bold="DejaVu-Bold",
        italic="DejaVu-Oblique",
        boldItalic="DejaVu-Bold",
    )


def generar_diagrama():
    cairosvg.svg2png(
        url=str(DOCS / "arquitectura.svg"),
        write_to=str(DOCS / "arquitectura.png"),
        output_width=2400,
    )
    cairosvg.svg2pdf(
        url=str(DOCS / "arquitectura.svg"),
        write_to=str(DOCS / "arquitectura.pdf"),
    )


def generar_informe(titulo, byline, parrafos):
    registrar_fuentes()
    styles = {
        "kicker": ParagraphStyle(
            "kicker", fontName="DejaVu-Bold", fontSize=8, leading=10, textColor=BLUE, spaceAfter=4
        ),
        "title": ParagraphStyle(
            "title", fontName="DejaVu-Bold", fontSize=17, leading=21, textColor=NAVY, spaceAfter=4
        ),
        "byline": ParagraphStyle(
            "byline", fontName="DejaVu", fontSize=8.5, leading=11.5, textColor=GRAY, spaceAfter=10
        ),
        "body": ParagraphStyle(
            "body",
            fontName="DejaVu",
            fontSize=9.6,
            leading=13.9,
            alignment=TA_JUSTIFY,
            textColor=colors.HexColor("#1c2733"),
            spaceAfter=7.5,
        ),
    }

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.7)
        canvas.line(54, 38, A4[0] - 54, 38)
        canvas.setFont("DejaVu", 7.5)
        canvas.setFillColor(GRAY)
        canvas.drawString(54, 25, "Integrante 2 · Servidor de impresión remota")
        canvas.drawRightString(A4[0] - 54, 25, "1 / 1")
        canvas.restoreState()

    salida = DOCS / "informe_tecnico.pdf"
    doc = SimpleDocTemplate(
        str(salida),
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=48,
        bottomMargin=50,
        title="Informe técnico — Servidor de impresión remota",
        author="Integrante 2",
    )
    story = [
        Paragraph("INFORME TÉCNICO", styles["kicker"]),
        Paragraph(titulo, styles["title"]),
        Paragraph(byline, styles["byline"]),
        HRFlowable(width="100%", thickness=0.9, color=LINE, spaceBefore=0, spaceAfter=11),
    ]
    for parrafo in parrafos:
        story.append(Paragraph(parrafo, styles["body"]))
    story.append(Spacer(1, 3))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Generado: {salida}")


def main():
    titulo, byline, parrafos = cargar_informe()
    generar_diagrama()
    generar_informe(titulo, byline, parrafos)
    print("Diagrama e informe generados correctamente.")


if __name__ == "__main__":
    main()
