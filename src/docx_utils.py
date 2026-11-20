"""Small helpers for editable Word tables (python-docx)."""
from __future__ import annotations

import re

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

FONT = "Times New Roman"
CITE_RE = re.compile(r"\[(\d+(?:[,–-]\d+)*)\]")
TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|\[CHECK[^\]]*\]|\[\[MISSING:[^\]]*\]\]|\[\d+(?:[,–-]\d+)*\])")


def new_document(double=True, landscape=False):
    doc = Document()
    sec = doc.sections[0]
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Inches(11), Inches(8.5)
    else:
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    pf = st.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE if double else WD_LINE_SPACING.SINGLE
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_page_number(sec)
    return doc


def add_page_number(section):
    """Page number in the upper right corner of every page."""
    p = section.header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    run.font.name = FONT
    run.font.size = Pt(12)


def add_rich_text(paragraph, text, size=None):
    """Add text with **bold**, *italic*, [n] superscript citations and
    highlighted [CHECK ...] markers."""
    for tok in TOKEN_RE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.bold = True
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = paragraph.add_run(tok[1:-1])
            r.italic = True
        elif tok.startswith("[CHECK") or tok.startswith("[[MISSING"):
            r = paragraph.add_run(tok)
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif CITE_RE.fullmatch(tok):
            r = paragraph.add_run(tok[1:-1].replace("-", "–"))
            r.font.superscript = True
        else:
            r = paragraph.add_run(tok)
        if size:
            r.font.size = Pt(size)
    return paragraph


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def set_cell_border(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    for edge, val in edges.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val.get("val", "single"))
        el.set(qn("w:sz"), str(val.get("sz", 8)))
        el.set(qn("w:color"), val.get("color", "000000"))
        borders.append(el)


def three_line_table(doc, header, rows, widths, size=10):
    """Clean table: rule above and below the header, rule under the last row.
    rows: list of lists; a row whose first item starts with '##' is a section
    label spanning all columns."""
    t = doc.add_table(rows=1, cols=len(header))
    t.autofit = False
    line = {"val": "single", "sz": 8}
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = ""
        add_rich_text(c.paragraphs[0], f"**{h}**", size=size)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(c, top=line, bottom=line)
    for row in rows:
        cells = t.add_row().cells
        if str(row[0]).startswith("##"):
            m = cells[0].merge(cells[-1])
            m.text = ""
            add_rich_text(m.paragraphs[0], f"*{row[0][2:].strip()}*", size=size)
            continue
        for j, v in enumerate(row):
            cells[j].text = ""
            add_rich_text(cells[j].paragraphs[0], str(v), size=size)
            cells[j].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
    for c in t.rows[-1].cells:
        set_cell_border(c, bottom=line)
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(w)
    grid = t._tbl.tblGrid
    for j, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[j] * 1440)))
    for r in t.rows:
        for j, w in enumerate(widths):
            r.cells[j].width = Inches(w)
        for c in r.cells:
            for p in c.paragraphs:
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
    return t
