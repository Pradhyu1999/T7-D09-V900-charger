# Copy of the V900 Rev B common.py for SyRS Rev C: 750 W subtitle, date, "Public" marking
# -*- coding: utf-8 -*-
import math
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

FONT = "Arial"
NAVY = "1F3864"; MID = "D9E2F3"; LIGHT = "F2F5FB"; YEL = "FFF2CC"; RED = "F8CBAD"; GRN = "E2EFDA"; AMB = "FFE699"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
def F(**k): return Font(name=FONT, size=k.pop("size", 9), **k)
F_BASE = F(); F_BOLD = F(bold=True); F_HDR = F(bold=True, color="FFFFFF")
F_TITLE = F(size=15, bold=True, color=NAVY); F_SUB = F(size=11, bold=True, color=NAVY)
F_NOTE = F(size=8, italic=True, color="595959"); F_IN = F(color="0000FF", bold=True); F_LINK = F(color="008000")
FILL_HDR = PatternFill("solid", fgColor=NAVY); FILL_SEC = PatternFill("solid", fgColor=MID)
FILL_LIGHT = PatternFill("solid", fgColor=LIGHT); FILL_YEL = PatternFill("solid", fgColor=YEL)
def DXF(c): return PatternFill("solid", fgColor=c, bgColor=c)
WRAP = Alignment(wrap_text=True, vertical="top"); WRAPC = Alignment(wrap_text=True, vertical="top", horizontal="center")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

SUB = "750 W DC-only charger, Type 7 connector, charger transmits first (no CP, no PP sense) - Model V900"
DATE = "07-Dec-2026"

def est_h(pairs, base=12.0, line=11.5):
    n = 1
    for t, w in pairs:
        if t is None: continue
        s = str(t)
        if s.startswith("="): continue
        k = sum(max(1, math.ceil(len(p) / max(1.0, w * 1.2))) for p in s.split("\n"))
        n = max(n, k)
    return max(base, n * line + 3)

def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x

def hdr(ws, row, heads, c0=1, h=32):
    for c, t in enumerate(heads, c0):
        x = ws.cell(row=row, column=c, value=t); x.font = F_HDR; x.fill = FILL_HDR; x.alignment = CENTER; x.border = BORDER
    ws.row_dimensions[row].height = h

def title(ws, t, doc, rev="B", sub=SUB):
    ws["A1"] = t; ws["A1"].font = F_TITLE
    ws["A2"] = sub; ws["A2"].font = F_SUB
    ws["A3"] = f"{doc}  |  Rev {rev}  |  {DATE}  |  Public"; ws["A3"].font = F_NOTE

def setup(ws, doc, rev="B", land=True, rows=None, a3=False):
    ws.page_setup.orientation = "landscape" if land else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A3 if a3 else ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.3; ws.page_margins.top = ws.page_margins.bottom = 0.45
    if rows: ws.print_title_rows = rows
    ws.oddFooter.left.text = f"{doc} Rev {rev}"; ws.oddFooter.right.text = "&A  -  Page &P of &N"
    ws.oddFooter.left.size = ws.oddFooter.right.size = 8
    ws.sheet_view.zoomScale = 90

def table(ws, r0, heads, rows, w, center=(), c0=1, bold_first=False):
    hdr(ws, r0, heads, c0)
    for i, row in enumerate(rows):
        rr = r0 + 1 + i
        for c, v in enumerate(row, c0):
            x = ws.cell(row=rr, column=c, value=v); x.font = F_BOLD if (bold_first and c == c0) else F_BASE; x.border = BORDER
            x.alignment = WRAPC if (c - c0 + 1) in center else WRAP
        ws.row_dimensions[rr].height = est_h(zip(row, w))
    return r0 + len(rows)

def sec(ws, row, text, ncol):
    ws.cell(row=row, column=1, value=text).font = F_BOLD
    for c in range(1, ncol + 1):
        ws.cell(row=row, column=c).fill = FILL_SEC; ws.cell(row=row, column=c).border = BORDER
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncol)

def cover(ws, doc_title, doc, purpose, related, contents, conventions, rev="B", approvers=None):
    ws.sheet_view.showGridLines = False
    widths(ws, [24, 26, 22, 22, 22, 30])
    ws["A1"] = doc_title; ws["A1"].font = F(size=17, bold=True, color=NAVY)
    ws["A2"] = SUB; ws["A2"].font = F(size=12, bold=True, color="2F5597")
    ws["A3"] = "Prepared by Systems Engineering"; ws["A3"].font = F_NOTE
    r = 5; ws.cell(row=r, column=1, value="DOCUMENT CONTROL").font = F_SUB
    ctrl = [("Document number", doc), ("Revision", f"{rev} - Draft for review"), ("Date", DATE), ("Classification", "Public"),
            ("Purpose", purpose), ("Related documents", related), ("Document owner", "System Engineer - [Name]")]
    for i, (k, v) in enumerate(ctrl):
        rr = r + 1 + i
        a = ws.cell(row=rr, column=1, value=k); a.font = F_BOLD; a.fill = FILL_LIGHT; a.border = BORDER; a.alignment = WRAP
        b = ws.cell(row=rr, column=2, value=v); b.font = F_BASE; b.border = BORDER; b.alignment = WRAP
        ws.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=6)
        ws.row_dimensions[rr].height = est_h([(v, 120)])
    r = r + len(ctrl) + 2
    ws.cell(row=r, column=1, value="APPROVALS").font = F_SUB
    appr = approvers or [("Prepared", "System Engineer"), ("Reviewed", "Test & Validation Lead"), ("Reviewed", "Safety & Compliance"), ("Approved", "Chief Engineer")]
    table(ws, r + 1, ["Action", "Role", "Name", "Signature", "Date", "Comment"], [(a, b, "[Name]", "", "", "") for a, b in appr], [24, 26, 22, 22, 22, 30])
    r = r + len(appr) + 3
    ws.cell(row=r, column=1, value="CONTENTS").font = F_SUB
    end = table(ws, r + 1, ["Sheet", "Content", "", "", "", ""], [(a, b, "", "", "", "") for a, b in contents], [24, 120, 1, 1, 1, 1])
    for i in range(len(contents) + 1):
        ws.merge_cells(start_row=r + 1 + i, start_column=2, end_row=r + 1 + i, end_column=6)
    for i in range(len(contents)):
        ws.row_dimensions[r + 2 + i].height = est_h([(contents[i][1], 120)])
    r = end + 2
    ws.cell(row=r, column=1, value="CONVENTIONS").font = F_SUB
    end = table(ws, r + 1, ["Item", "Meaning", "", "", "", ""], [(a, b, "", "", "", "") for a, b in conventions], [24, 120, 1, 1, 1, 1])
    for i in range(len(conventions) + 1):
        ws.merge_cells(start_row=r + 1 + i, start_column=2, end_row=r + 1 + i, end_column=6)
    for i in range(len(conventions)):
        ws.row_dimensions[r + 2 + i].height = est_h([(conventions[i][1], 120)])
    setup(ws, doc, rev, land=False)

def gantt(ws, r0, rows, wk0, wk1, start_cell, phase_col_letter="C", s_col=4, e_col=5, first_week_col=6, colors=None):
    """rows: list of (id, name, phase, start_formula_or_value, end_formula_or_value). Header row r0."""
    from openpyxl.formatting.rule import FormulaRule
    heads = ["ID", "Test", "Phase", "Start wk", "End wk"]
    hdr(ws, r0, heads)
    for k, w in enumerate(range(wk0, wk1 + 1)):
        c = first_week_col + k
        x = ws.cell(row=r0, column=c, value=w); x.font = F_HDR; x.fill = FILL_HDR; x.alignment = CENTER; x.border = BORDER
        d = ws.cell(row=r0 - 1, column=c, value=f"={start_cell}+({get_column_letter(c)}{r0}-1)*7")
        d.number_format = "dd-mmm"; d.font = F(size=7); d.alignment = Alignment(text_rotation=90, horizontal="center")
        ws.column_dimensions[get_column_letter(c)].width = 3.2
    ws.row_dimensions[r0 - 1].height = 38
    for i, (a, b, ph, s, e) in enumerate(rows):
        rr = r0 + 1 + i
        for c, v in enumerate([a, b, ph, s, e], 1):
            x = ws.cell(row=rr, column=c, value=v); x.font = F_BASE; x.border = BORDER
            x.alignment = Alignment(horizontal="center" if c in (3, 4, 5) else "left", vertical="center")
        for k in range(wk1 - wk0 + 1):
            ws.cell(row=rr, column=first_week_col + k).border = Border(left=Side(style="hair", color="D9D9D9"), right=Side(style="hair", color="D9D9D9"),
                                                                     top=thin, bottom=thin)
    last = r0 + len(rows)
    rng = f"{get_column_letter(first_week_col)}{r0+1}:{get_column_letter(first_week_col + wk1 - wk0)}{last}"
    fc = get_column_letter(first_week_col)
    colors = colors or {"EVT": "8EA9DB", "DVT": "A9D08E", "PV": "F4B183"}
    for ph, col in colors.items():
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f'AND(${phase_col_letter}{r0+1}="{ph}",{fc}${r0}>=$D{r0+1},{fc}${r0}<=$E{r0+1})'], fill=DXF(col)))
    return last
