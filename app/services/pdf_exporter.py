
import re
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)


FONT_DIR = Path(
    r"C:\Users\User\Desktop\AutoPilot_AI fonts\app\fonts"
)

REGULAR_FONT = FONT_DIR / "NotoSansGeorgian-Regular.ttf"
BOLD_FONT = FONT_DIR / "NotoSansGeorgian-Bold.ttf"


def register_fonts():
    if not REGULAR_FONT.exists():
        raise FileNotFoundError(
            f"Regular font not found: {REGULAR_FONT}"
        )

    if not BOLD_FONT.exists():
        raise FileNotFoundError(
            f"Bold font not found: {BOLD_FONT}"
        )

    if "NotoGeorgian" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("NotoGeorgian", str(REGULAR_FONT))
        )

    if "NotoGeorgian-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("NotoGeorgian-Bold", str(BOLD_FONT))
        )

    pdfmetrics.registerFontFamily(
        "NotoGeorgian",
        normal="NotoGeorgian",
        bold="NotoGeorgian-Bold",
        italic="NotoGeorgian",
        boldItalic="NotoGeorgian-Bold"
    )


def create_pdf(product: dict) -> bytes:
    register_fonts()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=product["title"],
        author="AutoPilot AI"
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ProductTitle",
        parent=styles["Title"],
        fontName="NotoGeorgian-Bold",
        fontSize=18,
        leading=27,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=18
    )

    heading_style = ParagraphStyle(
        "ProductHeading",
        parent=styles["Heading2"],
        fontName="NotoGeorgian-Bold",
        fontSize=13,
        leading=21,
        spaceBefore=12,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        "ProductBody",
        parent=styles["BodyText"],
        fontName="NotoGeorgian",
        fontSize=10.5,
        leading=18,
        alignment=TA_LEFT,
        spaceAfter=8
    )

    story = []

    story.append(
        Paragraph(escape(product["title"]), title_style)
    )

    story.append(
        Paragraph(escape(product["description"]), body_style)
    )

    story.append(Spacer(1, 10))

    content = product.get("content_markdown", "")

    for line in content.splitlines():
        line = line.strip()

        if not line:
            story.append(Spacer(1, 5))
            continue

        if line.startswith("# "):
            story.append(
                Paragraph(escape(line[2:]), title_style)
            )

        elif line.startswith("## "):
            story.append(
                Paragraph(escape(line[3:]), heading_style)
            )

        elif re.match(r"^\d+\.\s", line):
            text = re.sub(r"^\d+\.\s", "", line)
            story.append(
                Paragraph("• " + escape(text), body_style)
            )

        elif line.startswith("- "):
            story.append(
                Paragraph("• " + escape(line[2:]), body_style)
            )

        else:
            story.append(
                Paragraph(escape(line), body_style)
            )

    document.build(story)

    return buffer.getvalue()
