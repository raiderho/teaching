"""Build one printable solution booklet from each numbered source file."""

import argparse
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate


ROOT = Path(__file__).resolve().parent
PDF_DIR = ROOT / "build"
BOOK_DIR = ROOT / "textbook_solutions"
INK = colors.HexColor("#182938")
ACCENT = colors.HexColor("#0D6566")
MUTED = colors.HexColor("#4D6370")
RULE = colors.HexColor("#CCDADC")
FONT = "TeachingTC"
BOLD = "TeachingTC-Bold"
MATH = "TeachingMath"


class SolutionDocument(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "Section":
            heading = flowable.getPlainText()
            key = "section-" + heading.split(maxsplit=1)[0]
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(heading, key)


def register_fonts(regular, bold, math):
    pdfmetrics.registerFont(TTFont(FONT, regular))
    pdfmetrics.registerFont(TTFont(BOLD, bold))
    pdfmetrics.registerFont(TTFont(MATH, math))
    pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=BOLD)


def markup(text):
    primary = pdfmetrics.getFont(FONT).face.charToGlyph
    fallback = pdfmetrics.getFont(MATH).face.charToGlyph
    formatted = []
    for char in text:
        if ord(char) in primary:
            formatted.append(escape(char))
        elif ord(char) in fallback:
            formatted.append(f'<font name="{MATH}">{escape(char)}</font>')
        else:
            raise ValueError(f"文字缺少字形：{char}（U+{ord(char):04X}）")
    text = "".join(formatted)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\^\{([^{}]+)\}", r"<super>\1</super>", text)
    text = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", text)
    return text


def make_styles():
    body = ParagraphStyle(
        "Body", fontName=FONT, fontSize=11.3, leading=17.2,
        textColor=INK, wordWrap="CJK", spaceAfter=5,
    )
    return {
        "title": ParagraphStyle(
            "Title", parent=body, fontName=BOLD, fontSize=24, leading=32,
            spaceAfter=6, keepWithNext=True,
        ),
        "guide": ParagraphStyle(
            "Guide", parent=body, fontSize=9.5, leading=15, textColor=MUTED,
            spaceAfter=14, keepWithNext=True,
        ),
        "section": ParagraphStyle(
            "Section", parent=body, fontName=BOLD, fontSize=15, leading=22,
            textColor=ACCENT, spaceBefore=15, spaceAfter=5, keepWithNext=True,
        ),
        "location": ParagraphStyle(
            "Location", parent=body, fontName=BOLD, fontSize=10.2, leading=15,
            spaceBefore=5, spaceAfter=3, keepWithNext=True,
        ),
        "answer": ParagraphStyle("Answer", parent=body, leftIndent=11),
    }


def read_book(book, styles):
    source = BOOK_DIR / f"{book:02d}.md"
    story = []
    section_count = 0
    exercise_count = 0
    current_section = ""
    location = None
    awaiting_answer = False
    seen_locations = set()
    for n, raw in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            kind, content = "title", line[2:]
        elif line.startswith("## "):
            kind, content = "section", line[3:]
            current_section = content
            section_count += 1
        elif line.startswith("### "):
            kind, content = "location", line[4:]
            key = (current_section, content)
            if key in seen_locations:
                raise ValueError(f"{source.name}:{n} 重複的題組定位：{content}")
            seen_locations.add(key)
            exercise_count += 1
        elif line.startswith("- "):
            if location is None:
                raise ValueError(f"{source.name}:{n} 詳解前須有題組定位")
            kind, content = "answer", line[2:]
        else:
            kind, content = "guide", line
        if awaiting_answer and kind != "answer":
            raise ValueError(f"{source.name}:{n} 題組缺少詳解：{location}")
        awaiting_answer = kind == "location"
        if kind != "answer":
            location = content if kind == "location" else None
        story.append(Paragraph(markup(content), styles[kind]))
    if awaiting_answer or not section_count or not exercise_count:
        raise ValueError(f"{source.name} 未包含完整題組")
    return story, section_count, exercise_count


def build(book, styles):
    PDF_DIR.mkdir(exist_ok=True)
    file = PDF_DIR / f"國中自然課本{book}參考解答.pdf"
    story, sections, exercises = read_book(book, styles)
    document = SolutionDocument(
        str(file), pagesize=A4, title=f"部編92課綱國中自然 第{book}冊參考解答",
        author="個人教學素材", subject="國中自然參考解答",
        leftMargin=49, rightMargin=49, topMargin=55, bottomMargin=52,
    )

    def frame(canvas, doc):
        width, height = A4
        canvas.saveState()
        canvas.setFont(FONT, 9)
        canvas.setFillColor(MUTED)
        canvas.drawString(doc.leftMargin, height - 33, "個人教學素材  /  部編92課綱國中自然")
        canvas.drawRightString(width - doc.rightMargin, height - 33, f"第 {book} 冊")
        canvas.setStrokeColor(RULE)
        canvas.line(doc.leftMargin, height - 40, width - doc.rightMargin, height - 40)
        canvas.line(doc.leftMargin, 40, width - doc.rightMargin, 40)
        canvas.drawRightString(width - doc.rightMargin, 26, str(doc.page))
        canvas.restoreState()

    document.build(story, onFirstPage=frame, onLaterPages=frame)
    print(f"{file.name}：{sections} 節、{exercises} 組")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("books", type=int, metavar="BOOK", nargs="*")
    parser.add_argument("--font", default="C:/Windows/Fonts/msjh.ttc")
    parser.add_argument("--font-bold", default="C:/Windows/Fonts/msjhbd.ttc")
    parser.add_argument("--font-math", default="C:/Windows/Fonts/cambria.ttc")
    options = parser.parse_args()
    if any(book not in range(1, 7) for book in options.books):
        parser.error("BOOK must be between 1 and 6")
    register_fonts(options.font, options.font_bold, options.font_math)
    styles = make_styles()
    for book in options.books or range(1, 7):
        build(book, styles)


if __name__ == "__main__":
    main()
