"""Build the printable student exam and separate teacher solutions."""

import argparse
import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
WIDTH, HEIGHT = A4
MARGIN = 44
INNER = WIDTH - MARGIN * 2
INK = colors.HexColor("#17212B")
SECONDARY = colors.HexColor("#475466")
RULE = colors.HexColor("#8492A0")
FAINT = colors.HexColor("#DDE3E8")
TEXT_FONT = "Traditional"
BOLD_FONT = "Traditional-Bold"
MATH_FONT = "Cambria"
MATH_BOLD = "Cambria-Bold"
TITLE = "國二上數學｜一元二次方程式"
EXAM_FILE = "國二上數學一元二次方程式進階考卷.pdf"
SOLUTION_FILE = "國二上數學一元二次方程式進階考卷參考詳解.pdf"
RADICAL = re.compile(r"√\{([^{}]+)\}")


def register_fonts(font, bold, math_font, math_bold):
    for name, path in ((TEXT_FONT, font), (BOLD_FONT, bold),
                       (MATH_FONT, math_font), (MATH_BOLD, math_bold)):
        pdfmetrics.registerFont(TTFont(name, path))
    pdfmetrics.registerFontFamily(TEXT_FONT, normal=TEXT_FONT, bold=BOLD_FONT)
    pdfmetrics.registerFontFamily(MATH_FONT, normal=MATH_FONT, bold=MATH_BOLD)


def font_runs(value, primary, fallback):
    """Choose a font with an actual glyph for every character."""
    glyphs = pdfmetrics.getFont(primary).face.charToGlyph
    spare = pdfmetrics.getFont(fallback).face.charToGlyph
    groups = []
    for char in value:
        font = primary if ord(char) in glyphs else fallback
        if ord(char) not in glyphs and ord(char) not in spare:
            raise ValueError(f"No glyph for {char!r} (U+{ord(char):04X})")
        if groups and groups[-1][0] == font:
            groups[-1][1].append(char)
        else:
            groups.append((font, [char]))
    return "".join(
        f'<font name="{font}">{escape("".join(chars))}</font>'
        for font, chars in groups
    )


def math_markup(value, math_font, text_font, bold=False, size=12):
    """Use a vector overbar joined to the radical sign, spanning its radicand."""
    value = value.replace("，", ", ").replace("、", ", ")
    offset = size * (0.91 if bold else 0.89)
    thickness = size * (0.075 if bold else 0.055)
    fragments = []
    start = 0
    for match in RADICAL.finditer(value):
        fragments.append(font_runs(value[start:match.start()], math_font, text_font))
        radicand = font_runs(match.group(1), math_font, text_font)
        symbol = font_runs("√", math_font, text_font)
        fragments.append(f'<nobr>{symbol}<u offset="{offset:.3f}" width="{thickness:.3f}">{radicand}</u></nobr>')
        start = match.end()
    fragments.append(font_runs(value[start:], math_font, text_font))
    if "√" in RADICAL.sub("", value):
        raise ValueError(f"Radicand must be enclosed in braces: {value!r}")
    return "".join(fragments)


def markup(value, bold=False, size=12):
    """Typeset the original's [[mathematical expressions]] in Cambria."""
    text = BOLD_FONT if bold else TEXT_FONT
    math_font = MATH_BOLD if bold else MATH_FONT
    segments = re.split(r"(\[\[.*?\]\])", value)
    return "".join(
        math_markup(segment[2:-2], math_font, text, bold, size)
        if segment.startswith("[[") and segment.endswith("]]")
        else font_runs(segment, text, math_font)
        for segment in segments
        if segment
    )


def paragraph(pdf, text, x, top, width, size=12, leading=18, bold=False, color=INK):
    style = ParagraphStyle(
        "Text", fontName=BOLD_FONT if bold else TEXT_FONT,
        fontSize=size, leading=leading, textColor=color, wordWrap="CJK",
        spaceAfter=0, allowWidows=1, allowOrphans=1,
    )
    block = Paragraph(markup(text, bold, size), style)
    _, height = block.wrap(width, HEIGHT)
    block.drawOn(pdf, x, top - height)
    return top - height


def label(pdf, value, x, baseline, size=12, bold=False, color=INK):
    pdf.setFillColor(color)
    pdf.setFont(BOLD_FONT if bold else TEXT_FONT, size)
    pdf.drawString(x, baseline, value)


def right_label(pdf, value, x, baseline, size=11, color=SECONDARY):
    pdf.setFillColor(color)
    pdf.setFont(TEXT_FONT, size)
    pdf.drawRightString(x, baseline, value)


def rule(pdf, x1, y, x2, color=RULE, weight=0.65):
    pdf.setStrokeColor(color)
    pdf.setLineWidth(weight)
    pdf.line(x1, y, x2, y)


def equation(pdf, tokens, x, top):
    """Draw displayed fractions with actual horizontal fraction bars."""
    if all(isinstance(token, str) for token in tokens):
        return paragraph(pdf, "[[" + "".join(tokens) + "]]",
                         x, top, WIDTH - MARGIN - x, size=14, leading=22)
    pdf.setFont(MATH_FONT, 14)
    pdf.setFillColor(INK)
    def measure(token):
        if isinstance(token, str):
            return pdfmetrics.stringWidth(token, MATH_FONT, 14)
        return max(pdfmetrics.stringWidth(part, MATH_FONT, 12) for part in token) + 8

    total = sum(measure(token) for token in tokens)
    if x + total > WIDTH - MARGIN:
        raise ValueError("Displayed equation exceeds the page width")
    for token in tokens:
        width = measure(token)
        if isinstance(token, str):
            pdf.setFont(MATH_FONT, 14)
            pdf.drawString(x, top - 22, token)
        else:
            numerator, denominator = token
            pdf.setFont(MATH_FONT, 12)
            pdf.drawCentredString(x + width / 2, top - 13, numerator)
            rule(pdf, x + 2, top - 17, x + width - 2, INK, 0.65)
            pdf.drawCentredString(x + width / 2, top - 30, denominator)
        x += width
    return top - 35


def header(pdf, title, section, subtitle=None):
    label(pdf, title, MARGIN, HEIGHT - 57, 24 if subtitle else 20, True)
    if subtitle:
        label(pdf, subtitle, MARGIN, HEIGHT - 82, 10.6, color=SECONDARY)
        rule(pdf, MARGIN, HEIGHT - 94, WIDTH - MARGIN)
        return HEIGHT - 106
    rule(pdf, MARGIN, HEIGHT - 72, WIDTH - MARGIN)
    label(pdf, section, MARGIN, HEIGHT - 98, 14, True)
    return HEIGHT - 115


def footer(pdf, page, total, kind):
    rule(pdf, MARGIN, 40, WIDTH - MARGIN, FAINT)
    label(pdf, f"{kind}｜國二上數學", MARGIN, 24, 9, color=SECONDARY)
    right_label(pdf, f"第 {page} 頁／共 {total} 頁", WIDTH - MARGIN, 24, 9)


def answer_line(pdf, prompt, x, baseline, width):
    end = paragraph(pdf, prompt, x, baseline + 11, width, 11.3, 14, color=SECONDARY)
    if end < baseline - 8:
        raise ValueError(f"Answer label too long: {prompt}")
    label_width = max(50, pdfmetrics.stringWidth(
        re.sub(r"\[\[(.*?)\]\]", r"\1", prompt), TEXT_FONT, 11.3) + 13)
    rule(pdf, x + label_width, baseline - 2, x + width - 5, INK, 0.7)


def fill_question(pdf, question, number, top, bottom):
    label(pdf, f"{number:02d}.", MARGIN, top - 14, 12, True)
    x = MARGIN + 34
    width = WIDTH - MARGIN - x
    cursor = paragraph(pdf, question["q"], x, top, width, 12.2, 18)
    if question.get("display"):
        cursor = equation(pdf, question["display"], x + 6, cursor - 1)
    line_y = bottom + 12
    if cursor < line_y + 10:
        raise ValueError(f"Question {number} exceeds its allocated space")
    answer_line(pdf, question["ask"], x, line_y, width)


def calculation_question(pdf, question, number, top, bottom):
    label(pdf, f"{number:02d}.", MARGIN, top - 15, 12, True)
    x = MARGIN + 34
    width = WIDTH - MARGIN - x
    cursor = paragraph(pdf, question["q"], x, top, width, 12.2, 18)
    if question.get("display"):
        cursor = equation(pdf, question["display"], x + 7, cursor - 4)
    for part in question.get("parts", []):
        cursor = paragraph(pdf, part, x + 6, cursor - 4, width - 6, 12, 18)
    if cursor < bottom + 115:
        raise ValueError(f"Insufficient working space for calculation {number}")
    y = cursor - 33
    while y > bottom + 15:
        rule(pdf, x, y, WIDTH - MARGIN, FAINT, 0.45)
        y -= 24


def create_exam(data, output):
    pdf = canvas.Canvas(str(output), pagesize=A4, pageCompression=1)
    pdf.setTitle(TITLE + " 考卷")
    pdf.setSubject("100 分鐘，填充題 60 分，計算題 40 分")
    pages = 2 + len(data["calc"])
    top = header(pdf, TITLE, "", "進階選考｜以部編92課綱為主｜含延伸內容｜100 分鐘｜100 分")
    label(pdf, "班級", MARGIN, top - 12)
    rule(pdf, MARGIN + 31, top - 14, MARGIN + 93, INK)
    label(pdf, "座號", MARGIN + 110, top - 12)
    rule(pdf, MARGIN + 141, top - 14, MARGIN + 188, INK)
    label(pdf, "姓名", MARGIN + 205, top - 12)
    rule(pdf, MARGIN + 236, top - 14, MARGIN + 359, INK)
    label(pdf, "得分", MARGIN + 380, top - 12)
    rule(pdf, MARGIN + 411, top - 14, WIDTH - MARGIN, INK)
    label(pdf, "一、填充題（15 題，每題 4 分，共 60 分）", MARGIN, top - 44, 14, True)
    paragraph(pdf, "每題只有一個答題欄，請填寫確切答案。本卷限用實數，毋須使用計算機。",
              MARGIN, top - 53, INNER, 10.2, 15, color=SECONDARY)
    top -= 75
    bottom = 53
    weights = (1.04, 1.16, 0.88, 1.03, 1.05, 0.99, 1.03, 1.02)
    step = (top - bottom) / sum(weights)
    for index, (question, weight) in enumerate(zip(data["fill"][:8], weights), 1):
        height = step * weight
        fill_question(pdf, question, index, top, top - height)
        top -= height
    footer(pdf, 1, pages, "學生作答卷")
    pdf.showPage()

    top = header(pdf, TITLE, "一、填充題（續）")
    step = (top - bottom) / 7
    for index, question in enumerate(data["fill"][8:], 9):
        fill_question(pdf, question, index, top, top - step)
        top -= step
    footer(pdf, 2, pages, "學生作答卷")
    pdf.showPage()

    for number, question in enumerate(data["calc"], 1):
        page = number + 2
        section = "二、計算題（共 40 分，各題配分見題末）" if number == 1 else "二、計算題（續）"
        top = header(pdf, TITLE, section)
        if number == 1:
            top = paragraph(pdf, "請寫出主要推導過程與最後答案。連續等價變形可用 [[⇔]]，並保留定義域及必要條件。",
                            MARGIN, top, INNER, 10.5, 16, color=SECONDARY) - 12
        else:
            top -= 5
        calculation_question(pdf, question, number, top, bottom)
        footer(pdf, page, pages, "學生作答卷")
        pdf.showPage()
    pdf.save()
    return pages


def solution_alternate(pdf, question, x, top, width):
    cursor = paragraph(pdf, "另解", x, top - 4, width, 11, 16, bold=True)
    for body in question["alternate"]:
        cursor = paragraph(pdf, body, x, cursor - 2, width, 10.9, 16.2)
    return cursor


def solution_question(pdf, question, number, top, calculation=False, include_alternate=True):
    x = MARGIN + 30
    width = WIDTH - MARGIN - x
    label(pdf, f"{number:02d}.", MARGIN, top - 14, 12.2, True)
    cursor = paragraph(pdf, question["q"], x, top, width, 11.9, 18, bold=True)
    if question.get("display"):
        cursor = equation(pdf, question["display"], x + 8, cursor - 2)
    for part in question.get("parts", []):
        cursor = paragraph(pdf, part, x + 5, cursor - 3, width - 5, 11.3, 16.5)
    cursor = paragraph(pdf, "答案　[[" + question["answer"] + "]]",
                       x, cursor - 7, width, 11.8, 17, bold=True)
    for body in question["solution"]:
        cursor = paragraph(pdf, body, x, cursor - 3, width, 10.9, 16.2)
    if include_alternate and question.get("alternate"):
        cursor = solution_alternate(pdf, question, x, cursor, width)
    if calculation:
        cursor = paragraph(pdf, "配分　" + question["rubric"], x, cursor - 6, width,
                           10.2, 15.5, color=SECONDARY)
    return cursor - 23


def create_solutions(data, output):
    pdf = canvas.Canvas(str(output), pagesize=A4, pageCompression=1)
    pdf.setTitle(TITLE + " 參考詳解")
    pdf.setSubject("逐題解答、重要步驟與計分參考")
    groups = [(0, 4), (4, 7), (7, 9), (9, 11), (11, 13), (13, 15)]
    separate_alternates = {1, 4}
    pages = len(groups) + len(data["calc"]) + len(separate_alternates)
    for page, (start, end) in enumerate(groups, 1):
        if page == 1:
            top = header(pdf, TITLE + " 參考詳解", "",
                         "教師參考詳解｜以部編92課綱為主｜含延伸內容｜100 分鐘｜100 分")
            label(pdf, "一、填充題（共 60 分）", MARGIN, top - 15, 14, True)
            top = paragraph(pdf, "每題一個答案，各 4 分。[[⇔]] 表示等價，逗號分隔同時成立的條件。",
                            MARGIN, top - 25, INNER, 10.5, 16, color=SECONDARY) - 8
        else:
            top = header(pdf, TITLE + " 參考詳解", "一、填充題（續）")
        for number, question in enumerate(data["fill"][start:end], start + 1):
            top = solution_question(pdf, question, number, top)
            if number < end:
                rule(pdf, MARGIN, top + 10, WIDTH - MARGIN, FAINT, 0.45)
        if top < 36:
            raise ValueError(f"Solution page {page} overflows by {36 - top:.1f} pt")
        footer(pdf, page, pages, "教師參考詳解")
        pdf.showPage()

    page = len(groups)
    for number, question in enumerate(data["calc"], 1):
        page += 1
        top = header(pdf, TITLE + " 參考詳解",
                     "二、計算題（共 40 分）" if number == 1 else "二、計算題（續）")
        top = solution_question(pdf, question, number, top, calculation=True,
                                include_alternate=number not in separate_alternates)
        if top < 36:
            raise ValueError(f"Solution page {page} overflows by {36 - top:.1f} pt")
        footer(pdf, page, pages, "教師參考詳解")
        pdf.showPage()

        if number in separate_alternates:
            page += 1
            top = header(pdf, TITLE + " 參考詳解", f"二、計算題（第 {number} 題續）")
            top = paragraph(pdf, question["q"], MARGIN, top, INNER, 11.9, 18, bold=True)
            top = solution_alternate(pdf, question, MARGIN, top - 5, INNER)
            if top < 36:
                raise ValueError(f"Solution page {page} overflows by {36 - top:.1f} pt")
            footer(pdf, page, pages, "教師參考詳解")
            pdf.showPage()

    pdf.save()
    return pages


def latex_formula(value):
    """Format the original question's equations as standard review Markdown math."""
    value = re.sub(r"(?<!√)\{([^{}]+)\}",
                   lambda match: r"\{" + match.group(1) + r"\}", value)
    value = RADICAL.sub(lambda match: r"\sqrt{" + match.group(1) + "}", value)
    value = value.replace("α/β", r"\frac{α}{β}").replace("β/α", r"\frac{β}{α}")
    powers = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ", "0123456789n")
    subscripts = str.maketrans("₀₁₂₃₄₅₆₇₈₉ₙ₋", "0123456789n-")
    value = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ]+",
                   lambda match: "^{" + match.group().translate(powers) + "}", value)
    value = re.sub(r"[₀₁₂₃₄₅₆₇₈₉ₙ₋]+",
                   lambda match: "_{" + match.group().translate(subscripts) + "}", value)
    replacements = {
        "α": r"\alpha ", "β": r"\beta ", "γ": r"\gamma ", "−": "-",
        "±": r"\pm ", "×": r"\times ", "≠": r"\ne ",
        "≥": r"\ge ", "≤": r"\le ", "Δ": r"\Delta ",
        "⇔": r"\Longleftrightarrow ", "∈": r"\in ", "ℤ": r"\mathbb{Z}",
        "，": ", ", "、": ", ", "。": "",
    }
    return "".join(replacements[char] if char in replacements
                   else r"\text{" + char + "}" if "\u4e00" <= char <= "\u9fff"
                   else char for char in value).strip()


def review_text(value):
    return re.sub(r"\[\[(.*?)\]\]", lambda match: "$" + latex_formula(match.group(1)) + "$", value)


def review_display(tokens):
    return "".join(
        latex_formula(token) if isinstance(token, str)
        else r"\frac{" + latex_formula(token[0]) + "}{" + latex_formula(token[1]) + "}"
        for token in tokens
    )


def write_review(data, show_solutions=False):
    title = "國二上數學｜一元二次方程式進階考卷"
    lines = [
        "# " + title + ("參考詳解" if show_solutions else ""),
        "",
        "**以部編92課綱為主，含延伸內容。** 100 分鐘，滿分 100 分。",
        "",
        "## 一、填充題（15 題，每題 4 分，共 60 分）",
        "",
    ]
    for number, question in enumerate(data["fill"], 1):
        lines.extend([f"### 第 {number} 題", "", review_text(question["q"]), ""])
        if question.get("display"):
            lines.extend(["$$", review_display(question["display"]), "$$", ""])
        if show_solutions:
            lines.extend(["**答案**　" + review_text("[[" + question["answer"] + "]]"), ""])
            for body in question["solution"]:
                lines.extend([review_text(body), ""])
            if question.get("alternate"):
                lines.extend(["**另解**", ""])
                for body in question["alternate"]:
                    lines.extend([review_text(body), ""])

    lines.extend(["## 二、計算題（共 40 分，各題配分見題末）", ""])
    for number, question in enumerate(data["calc"], 1):
        lines.extend([f"### 第 {number} 題", "", review_text(question["q"]), ""])
        if question.get("display"):
            lines.extend(["$$", review_display(question["display"]), "$$", ""])
        for part in question.get("parts", []):
            lines.extend([review_text(part), ""])
        if show_solutions:
            lines.extend(["**答案**　" + review_text("[[" + question["answer"] + "]]"), ""])
            for body in question["solution"]:
                lines.extend([review_text(body), ""])
            if question.get("alternate"):
                lines.extend(["**另解**", ""])
                for body in question["alternate"]:
                    lines.extend([review_text(body), ""])
            lines.extend(["配分　" + question["rubric"], ""])
    filename = "參考詳解審閱.md" if show_solutions else "題目審閱.md"
    (ROOT / filename).write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", default="C:/Windows/Fonts/mingliu.ttc")
    parser.add_argument("--font-bold", default="C:/Windows/Fonts/mingliu.ttc")
    parser.add_argument("--font-math", default="C:/Windows/Fonts/cambria.ttc")
    parser.add_argument("--font-math-bold", default="C:/Windows/Fonts/cambriab.ttf")
    args = parser.parse_args()
    register_fonts(args.font, args.font_bold, args.font_math, args.font_math_bold)
    data = json.loads((ROOT / "exam.json").read_text(encoding="utf-8"))
    if len(data["fill"]) != 15 or any("ask2" in question or "parts" in question
                                      for question in data["fill"]):
        raise ValueError("The exam requires 15 fill-in questions with one answer each")
    if sum(question["points"] for question in data["calc"]) != 40:
        raise ValueError("Calculation questions must total 40 points")
    BUILD.mkdir(exist_ok=True)
    work = BUILD / ".work"
    work.mkdir(exist_ok=True)
    exam_pages = create_exam(data, work / EXAM_FILE)
    solution_pages = create_solutions(data, work / SOLUTION_FILE)
    (work / EXAM_FILE).replace(BUILD / EXAM_FILE)
    (work / SOLUTION_FILE).replace(BUILD / SOLUTION_FILE)
    write_review(data)
    write_review(data, show_solutions=True)
    print(f"已建立 {exam_pages} 頁試卷與 {solution_pages} 頁參考詳解。")


if __name__ == "__main__":
    main()
