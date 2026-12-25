"""PLAN.md -> a Hebrew Word file.   python3 make_plan.py hero.jpg out.docx"""
import os, re, sys
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
D = Document(); s = D.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(1.8); D.styles["Normal"].font.name = "Arial"; INK, BLUE = "0C0E11", "0066CC"
def on(el, tag, **kw): e = OxmlElement(tag); [e.set(qn("w:" + k), v) for k, v in kw.items()]; el.append(e); return e
def run(p, t, size, bold=False, col=INK, url=None):
    for part in re.findall(r"[^A-Za-z]+|[A-Za-z][\w .:/&+\-]*[\w]|[A-Za-z]", t):
        he = not re.match("[A-Za-z]", part); r = p.add_run(part); r.bold = bold; r.font.size = Pt(size); r.font.color.rgb = RGBColor.from_string(col); pr = r._r.get_or_add_rPr(); pr.get_or_add_rFonts().set(qn("w:cs"), "Arial")
        if bold: on(pr, "w:bCs")
        on(pr, "w:szCs", val=str(int(size * 2)))
        if url: r.underline = True; h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), D.part.relate_to(url, RT.HYPERLINK, is_external=True)); p._p.append(h); h.append(r._r)
        if he: on(pr, "w:rtl")
def para(t, size=10.5, bold=False, col=INK, box=None, style=None, after=4, before=0):
    p = box.paragraphs[0] if box is not None else D.add_paragraph(style=style); p.paragraph_format.space_after = Pt(after); p.paragraph_format.space_before = Pt(before); p.paragraph_format.line_spacing = 1.12; on(p._p.get_or_add_pPr(), "w:bidi"); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for q in re.split(r"(\*\*.+?\*\*|\[[^\]]+\]\([^)]+\))", t):
        m = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", q)
        if m: run(p, m[1], size, bold, BLUE, m[2])
        elif q.startswith("**"): run(p, q[2:-2], size, True, col)
        elif q: run(p, q, size, bold, col)
    return p
L = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "PLAN.md")).read().split("\n"); D.add_picture(sys.argv[1], width=Cm(17)); i = 0
while i < len(L):
    t = L[i]; i += 1
    if t.startswith("# "): para(t[2:], 20, True, after=2, before=6)
    elif t.startswith("## "): para(t[3:], 14.5, True, BLUE, after=4, before=11).paragraph_format.keep_with_next = True
    elif t.startswith("|"):
        R = [t]
        while i < len(L) and L[i].startswith("|"): R.append(L[i]); i += 1
        R = [[c.strip() for c in r.strip("|").split("|")] for r in R if not re.match(r"^\|[-|]+\|$", r)]; T = D.add_table(rows=0, cols=3); T.style = "Table Grid"; T.autofit = False; on(T._tbl.tblPr, "w:bidiVisual")
        for k, r in enumerate(R):
            row = T.add_row(); on(row._tr.get_or_add_trPr(), "w:cantSplit"); k == 0 and on(row._tr.get_or_add_trPr(), "w:tblHeader")
            for c, v, w in zip(row.cells, r, (3.4, 6.4, 7.2)):
                c.width = Cm(w); para(v, 9.5, k == 0, box=c, after=1)
                if k == 0: on(c._tc.get_or_add_tcPr(), "w:shd", val="clear", color="auto", fill="E8EEF5")
        for g, w in zip(T._tbl.tblGrid.findall(qn('w:gridCol')), (3.4, 6.4, 7.2)): g.set(qn('w:w'), str(int(w * 567)))
        D.add_paragraph().paragraph_format.space_after = Pt(0)
    elif t.startswith("- "): para(t[2:], style="List Bullet", after=2)
    elif re.match(r"\d\. ", t): para(t[3:], style="List Number", after=2)
    elif t: para(t)
D.save(sys.argv[2])
