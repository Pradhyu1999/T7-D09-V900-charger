# -*- coding: utf-8 -*-
"""LECCS V2 CAN communication matrix (T7-D09 and V900): messages, signals, bit layout, value tables, bus load,
live decoder and encoder driven by Excel formulas. Source: spec.py (single source of the DBC). Usage: build_matrix.py OUT.xlsx"""
import sys
sys.path[:0] = ["/home/claude/t7d/v900/can/tools", "/home/claude/t7d/vv"]
import spec
import common as C
from common import F, F_BASE, F_BOLD, F_NOTE, F_SUB, F_IN, BORDER, WRAP, WRAPC, CENTER, FILL_LIGHT, FILL_YEL, FILL_SEC, DXF, widths, hdr, table, setup, sec, est_h
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule, CellIsRule
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter as CL

OUT = sys.argv[1]
DOC, REV = "SE-CAN-T7D-001", "B"
C.DATE = "02-Dec-2026"
SUBT = "LECCS CAN layer, Draft IS 17017-31 Version 2 Annex FF - T7-D09 (with CP) and V900 (CAN-only detection, no CP, no PP sense): identical frames"
C.SUB = SUBT; C.title.__defaults__ = ("A", SUBT)
def title(ws, t): C.title(ws, t, DOC, REV, sub=SUBT)

MSGS = sorted(spec.MESSAGES, key=lambda m: m["id"])
NODE_DESC = {"EV": "Scooter BMS / VCU (EV side)", "EVSE": "Charger T7-D09 / V900"}
PAL = ["DDEBF7", "FCE4D6", "E2EFDA", "FFF2CC", "EDE7F6", "D9F2F0", "FBE2EC", "E7E6E6"]
INPUT_FILL = PatternFill("solid", fgColor="FFFF99")


def idh(m): return f"{m['id']:03X}H"
def kind(s):
    if s.get("ascii"): return "ASCII"
    if s["length"] == 1: return "Flag"
    if s.get("values") and not any(str(v).lower().startswith("not_available") for v in s["values"].values()): return "Enum"
    return "Value"
def na_code(s):
    for k, v in (s.get("values") or {}).items():
        if str(v).lower().startswith("not_available"): return k
    return None


wb = Workbook()

# ===================================================================================== Signals (data source for formulas)
wsg = wb.active; wsg.title = "Signals"
WS = [10, 8, 20, 4, 30, 6, 5, 6, 6, 9, 7, 8, 7, 8, 9, 7, 9, 9, 8, 34, 8, 60]
widths(wsg, WS); title(wsg, "3. Signals")
wsg["A4"] = "One row per signal. Key = ID#n is used by the Decoder and Encoder sheets. Byte / bit = position of the signal's least significant bit (DBC start bit = 8 x byte + bit, Intel)."; wsg["A4"].font = F_NOTE
H = ["Key", "ID", "Message", "#", "Signal", "Byte", "Bit", "Start", "Length", "Order", "Signed", "Scale", "Offset", "Min", "Max", "Unit",
     "Init (raw)", "N/A (raw)", "Type", "Value table", "Receiver", "Description (Draft V2 Table FF.2 / FF.3)"]
rows = []
for m in MSGS:
    rx = "EVSE" if m["tx"] == "EV" else "EV"
    for k, s in enumerate(m["signals"], 1):
        vt = "; ".join(f"{a} = {b}" for a, b in sorted((s.get("values") or {}).items()))
        rows.append((f"{idh(m)}#{k}", idh(m), m["name"], k, s["name"], s["start"] // 8, s["start"] % 8, s["start"], s["length"], "Intel", "No",
                     s["factor"], s["offset"], s["min"], s["max"], s["unit"] or "", s["init"], na_code(s), kind(s), vt, rx, s["comment"]))
S0 = 6
end = table(wsg, S0 - 1, H, rows, WS, center=(2, 4, 6, 7, 8, 9, 10, 11, 17, 18, 19, 21))
for r in range(S0, end + 1): wsg.row_dimensions[r].height = min(wsg.row_dimensions[r].height, 48)
wsg.freeze_panes = "F6"; wsg.auto_filter.ref = f"A5:{CL(len(H))}{end}"
SIG_END = end
setup(wsg, DOC, REV, rows="5:5", a3=True)
def SR(col): return f"Signals!${col}${S0}:${col}${SIG_END}"

# ===================================================================================== Value tables
wv = wb.create_sheet("ValueTables")
widths(wv, [34, 30, 8, 30, 12]); title(wv, "5. Value tables")
wv["A4"] = "Every value description in the DBC (VAL_). Keys feed the Decoder (raw -> text) and the Encoder (text -> raw)."; wv["A4"].font = F_NOTE
vr = []
for m in MSGS:
    for s in m["signals"]:
        for a, b in sorted((s.get("values") or {}).items()):
            vr.append((f"{s['name']}|{a}", f"{s['name']}|{b}", a, b, idh(m)))
V0 = 6
vend = table(wv, V0 - 1, ["Key (signal|raw)", "Key (signal|text)", "Raw", "Meaning", "Frame"], vr, [34, 30, 8, 30, 12], center=(3, 5))
wv.freeze_panes = "A6"; wv.auto_filter.ref = f"A5:E{vend}"
setup(wv, DOC, REV, rows="5:5")
VA, VB, VC, VD = (f"ValueTables!${c}${V0}:${c}${vend}" for c in "ABCD")

# ===================================================================================== Messages + bus load
wm = wb.create_sheet("Messages", 0)
WM = [9, 7, 22, 8, 8, 5, 8, 8, 8, 9, 9, 9, 60]
widths(wm, WM); title(wm, "2. Messages and bus load")
wm["A4"] = "Bit rate"; wm["A4"].font = F_BOLD
wm["C4"] = 500000; wm["C4"].font = F_IN; wm["C4"].fill = INPUT_FILL; wm["C4"].number_format = "#,##0"; wm["D4"] = "bit/s (Annex FF: 500 kbit/s)"; wm["D4"].font = F_NOTE
mh = ["ID", "ID (dec)", "Name", "Sender", "Receiver", "DLC", "Cycle (ms)", "Signals", "Bits used", "Frame bits (worst)", "Frames / s", "Bus load", "Description"]
mr = []
M0 = 7
for i, m in enumerate(MSGS):
    r = M0 + i
    cyc = m["cycle"] if m["cycle"] else 0
    mr.append((idh(m), m["id"], m["name"], m["tx"], "EVSE" if m["tx"] == "EV" else "EV", 8, cyc,
               f'=COUNTIF({SR("B")},A{r})', f'=SUMIF({SR("B")},A{r},{SR("I")})',
               f"=44+8*F{r}+INT((34+8*F{r}-1)/4)", f'=IF(G{r}>0,1000/G{r},0)', f"=J{r}*K{r}/$C$4", m["comment"]))
mend = table(wm, M0 - 1, mh, mr, WM, center=(1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12))
for r in range(M0, mend + 1):
    wm.cell(r, 7).font = F_IN; wm.cell(r, 11).number_format = "0.0"; wm.cell(r, 12).number_format = "0.00%"
    wm.row_dimensions[r].height = min(wm.row_dimensions[r].height, 40)
t = mend + 1
wm.cell(t, 3, "Total, all frames cyclic").font = F_BOLD
for c, f in ((8, f"=SUM(H{M0}:H{mend})"), (9, f"=SUM(I{M0}:I{mend})"), (11, f"=SUM(K{M0}:K{mend})"), (12, f"=SUM(L{M0}:L{mend})")):
    x = wm.cell(t, c, f); x.font = F_BOLD; x.border = BORDER; x.alignment = WRAPC
wm.cell(t, 11).number_format = "0.0"; wm.cell(t, 12).number_format = "0.00%"
wm.cell(t + 1, 3, "Worst case, 504H / 50BH (AC only) not sent").font = F_BASE
wm.cell(t + 1, 12, f'=L{t}-SUMIF(A{M0}:A{mend},"504H",L{M0}:L{mend})-SUMIF(A{M0}:A{mend},"50BH",L{M0}:L{mend})').number_format = "0.00%"
wm.cell(t + 3, 1, "Frame bits (worst) = 44 overhead bits + 8 x DLC data bits + worst-case stuff bits INT((34 + 8 x DLC - 1) / 4); standard 11-bit ID. "
                  "Cycle times are inputs (blue) from Draft V2 Annex FF; 584H-587H are sent every 1000 ms.").font = F_NOTE
wm.freeze_panes = "D7"
for r in range(M0, mend + 1):
    c = "DEEAF6" if wm.cell(r, 4).value == "EV" else "E2EFDA"
    wm.cell(r, 4).fill = PatternFill("solid", fgColor=c)
setup(wm, DOC, REV, rows="6:6")
MSG_IDS = f"Messages!$A${M0}:$A${mend}"

# ===================================================================================== Bit layout
wl = wb.create_sheet("Bit_Layout")
widths(wl, [10, 1] + [15] * 8 + [3, 40])
title(wl, "4. Bit layout of every frame")
wl["A4"] = "Each frame: 8 bytes x 8 bits, bit 7 on the left. A coloured block is one signal; 16-bit values continue in the next byte (low byte first, Intel). Grey = not used."; wl["A4"].font = F_NOTE
r = 6
for m in MSGS:
    wl.cell(r, 1, f"{idh(m)}  {m['name']}  ({m['tx']} -> {'EVSE' if m['tx'] == 'EV' else 'EV'}, {m['cycle']} ms)").font = F_SUB
    r += 1
    hdr(wl, r, ["Byte", ""] + [f"bit {b}" for b in range(7, -1, -1)], h=18)
    owner = {}
    for si, s in enumerate(m["signals"]):
        for b in range(s["start"], s["start"] + s["length"]): owner[b] = si
    for byte in range(8):
        rr = r + 1 + byte
        a = wl.cell(rr, 1, byte); a.font = F_BOLD; a.alignment = CENTER; a.border = BORDER; a.fill = FILL_LIGHT
        wl.cell(rr, 2).border = BORDER
        col = 3; bit = 7
        while bit >= 0:
            sb = byte * 8 + bit; si = owner.get(sb)
            run = 1
            while bit - run >= 0 and owner.get(byte * 8 + bit - run) == si: run += 1
            c0, c1 = col, col + run - 1
            if si is None:
                for c in range(c0, c1 + 1):
                    x = wl.cell(rr, c); x.fill = PatternFill("solid", fgColor="F2F2F2"); x.border = BORDER
            else:
                s = m["signals"][si]
                part = ""
                if s["length"] > 8 or (s["start"] // 8 != (s["start"] + s["length"] - 1) // 8):
                    nb = (s["start"] + s["length"] - 1) // 8 - s["start"] // 8 + 1
                    part = f" [{byte - s['start'] // 8 + 1}/{nb}{' low' if byte == s['start'] // 8 else ''}]"
                txt = s["name"].split("_", 1)[1] + part
                x = wl.cell(rr, c0, txt); x.font = F(size=8); x.alignment = CENTER
                fill = PatternFill("solid", fgColor=PAL[si % len(PAL)])
                for c in range(c0, c1 + 1):
                    y = wl.cell(rr, c); y.fill = fill; y.border = BORDER
                if c1 > c0: wl.merge_cells(start_row=rr, start_column=c0, end_row=rr, end_column=c1)
            col += run; bit -= run
        wl.row_dimensions[rr].height = 24
    r += 11
wl.sheet_view.zoomScale = 85
setup(wl, DOC, REV, land=True)

# ===================================================================================== Decoder
wd = wb.create_sheet("Decoder")
WD = [5, 30, 6, 5, 6, 8, 8, 7, 10, 12, 28, 50, 4, 4, 6]
widths(wd, WD); title(wd, "6. Frame decoder (live)")
wd["A4"] = "Fill the yellow cells: pick the frame ID and type the 8 data bytes in hex as the trace shows them (leading zero optional, e.g. 4 = 04). Every signal of that frame is decoded below."; wd["A4"].font = F_NOTE
wd["A6"] = "Frame ID"; wd["A6"].font = F_BOLD
wd["C6"] = "508H"
for c in ("C6",):
    wd[c].font = F_IN; wd[c].fill = INPUT_FILL; wd[c].border = BORDER; wd[c].alignment = CENTER
wd.merge_cells("C6:D6")
dv = DataValidation(type="list", formula1=f"={MSG_IDS}", allow_blank=False); wd.add_data_validation(dv); dv.add("C6")
wd["F6"] = f'=IFERROR(INDEX(Messages!$C${M0}:$C${mend},MATCH(C6,{MSG_IDS},0)),"unknown ID")'; wd["F6"].font = F_BOLD
wd.merge_cells("F6:K6")
wd["A8"] = "Byte"; wd["A9"] = "Hex"; wd["A10"] = "Decimal"; wd["A11"] = "Binary"
for a in ("A8", "A9", "A10", "A11"): wd[a].font = F_BOLD
EX = ["0C", "C0", "B0", "4", "E8", "3", "FF", "FF"]       # example: frame 9311 of the user's trace (508H)
BC = [CL(3 + k) for k in range(8)]                         # byte columns C..J
for k in range(8):
    c = 3 + k; L = CL(c)
    x = wd.cell(8, c, k); x.font = F_BOLD; x.alignment = CENTER; x.fill = FILL_LIGHT; x.border = BORDER
    x = wd.cell(9, c, EX[k]); x.font = F_IN; x.fill = INPUT_FILL; x.alignment = CENTER; x.border = BORDER; x.number_format = "@"
    x = wd.cell(10, c, f'=IF(TRIM({L}9)="",0,HEX2DEC(TRIM({L}9)))'); x.alignment = CENTER; x.border = BORDER
    x = wd.cell(11, c, f'=DEC2BIN({L}10,8)'); x.alignment = CENTER; x.border = BORDER; x.font = F(size=8)
dvh = DataValidation(type="custom", formula1='=AND(LEN(TRIM(C9))<=2,ISNUMBER(HEX2DEC(TRIM(C9))))', allow_blank=True,
                     showErrorMessage=True, errorTitle="Hex byte", error="Enter 0-FF")
wd.add_data_validation(dvh)
for k in range(8): dvh.add(f"{BC[k]}9")
DEC = "$C$10,$D$10,$E$10,$F$10,$G$10,$H$10,$I$10,$J$10"
widths(wd, [9, 7, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6])
D0 = 15
dh = ["#", "Signal", "Byte", "Bit", "Length", "Scale", "Offset", "Unit", "Raw", "Physical", "Meaning", "Description"]
# signal table uses its own columns starting at A, widths set below
cols = {"k": 1, "sig": 2, "byte": 3, "bit": 4, "len": 5, "scale": 6, "off": 7, "unit": 8, "raw": 9, "phys": 10, "mean": 11, "desc": 12,
        "row": 14, "type": 15, "na": 16, "word": 17}
hdr(wd, D0 - 1, dh)
for c, t_ in ((14, "row"), (15, "type"), (16, "N/A"), (17, "word")):
    x = wd.cell(D0 - 1, c, t_); x.font = F_NOTE
for k in range(1, 17):
    r = D0 + k - 1
    R_ = f"$N{r}"
    def g(col): return f'IF({R_}="","",INDEX(Signals!${col}${S0}:${col}${SIG_END},{R_}))'
    wd.cell(r, 14, f'=IFERROR(MATCH($C$6&"#"&{k},{SR("A")},0),"")')
    wd.cell(r, 1, k)
    wd.cell(r, 2, "=" + g("E")); wd.cell(r, 3, "=" + g("F")); wd.cell(r, 4, "=" + g("G")); wd.cell(r, 5, "=" + g("I"))
    wd.cell(r, 6, "=" + g("L")); wd.cell(r, 7, "=" + g("M")); wd.cell(r, 8, f'=IF({R_}="","",INDEX(Signals!$P${S0}:$P${SIG_END},{R_})&"")'); wd.cell(r, 12, "=" + g("V"))
    wd.cell(r, 15, "=" + g("S")); wd.cell(r, 16, f'=IF({R_}="","",IF(INDEX(Signals!$R${S0}:$R${SIG_END},{R_})="","",INDEX(Signals!$R${S0}:$R${SIG_END},{R_})))')
    lo = f"C{r}"
    byte = lambda n: f"IFERROR(CHOOSE({lo}+{n}+1,{DEC}),0)"
    wd.cell(r, 17, f'=IF(B{r}="","",{byte(0)}+256*{byte(1)}+65536*{byte(2)})')
    wd.cell(r, 9, f'=IF(B{r}="","",MOD(INT(Q{r}/2^D{r}),2^E{r}))')
    wd.cell(r, 10, f'=IF(B{r}="","",IF(O{r}="ASCII","",IF(AND(P{r}<>"",I{r}=P{r}),"",I{r}*F{r}+G{r})))')
    wd.cell(r, 11, f'=IF(B{r}="","",IF(O{r}="ASCII",IF(AND(I{r}>=32,I{r}<=126),"\'"&CHAR(I{r})&"\'","(no char)"),'
                    f'IF(AND(P{r}<>"",I{r}=P{r}),"Not available",IFERROR(INDEX({VD},MATCH(B{r}&"|"&I{r},{VA},0)),""))))')
    for c in range(1, 13):
        x = wd.cell(r, c); x.border = BORDER; x.font = F_BASE; x.alignment = WRAPC if c in (1, 3, 4, 5, 6, 7, 8, 9, 10) else WRAP
    wd.cell(r, 2).font = F_BOLD; wd.cell(r, 11).font = F(bold=True, color="1F3864")
    wd.cell(r, 10).number_format = "General"
    for c in (14, 15, 16, 17): wd.cell(r, c).font = F(size=8, color="A6A6A6")
    wd.row_dimensions[r].height = 30
DE = D0 + 15
wd.cell(DE + 2, 1, "ASCII text (ID / VIN frames)").font = F_BOLD
wd.cell(DE + 2, 4, "=" + "&".join(f'IF(O{D0 + k}="ASCII",IF(AND(I{D0 + k}>=32,I{D0 + k}<=126),CHAR(I{D0 + k}),""),"")' for k in range(16)))
wd.cell(DE + 2, 4).font = F(bold=True, size=11, color="1F3864")
wd.cell(DE + 4, 1, "How it works: raw = MOD(INT(word / 2^bit), 2^length), where word = byte[lo] + 256 x byte[lo+1] + 65536 x byte[lo+2] (Intel: low byte first). "
                   "Physical = raw x scale + offset. Meaning comes from the ValueTables sheet; raw = N/A code (FF / FFFF) means 'Not available'. Grey columns N-Q are helpers.").font = F_NOTE
widths(wd, [9, 26, 9, 9, 9, 9, 9, 9, 9, 10, 22, 54, 2, 6, 7, 6, 9])
wd.freeze_panes = "A14"
setup(wd, DOC, REV, land=True)

# ===================================================================================== Encoder
we = wb.create_sheet("Encoder")
title(we, "7. Frame encoder (live)")
we["A4"] = ("Pick a frame ID, then type values in the yellow column: a number in physical units, a meaning from the value table (e.g. Success, Error, Not_Available) or one character for ID / VIN frames. "
            "Empty = start value from the DBC. The frame bytes appear at the top. Example filled in: 509H with 900 W, 54.2 V, 16.5 A, 95 min.")
we["A4"].font = F_NOTE
we["A6"] = "Frame ID"; we["A6"].font = F_BOLD
we["C6"] = "509H"; we["C6"].font = F_IN; we["C6"].fill = INPUT_FILL; we["C6"].border = BORDER; we["C6"].alignment = CENTER
dv2 = DataValidation(type="list", formula1=f"={MSG_IDS}", allow_blank=False); we.add_data_validation(dv2); dv2.add("C6")
we["E6"] = f'=IFERROR(INDEX(Messages!$C${M0}:$C${mend},MATCH(C6,{MSG_IDS},0)),"unknown ID")'; we["E6"].font = F_BOLD
E0 = 15
eh = ["#", "Signal", "Byte", "Bit", "Length", "Scale", "Offset", "Unit", "Value to send", "Raw", "Note"] + [f"B{j}" for j in range(8)] + ["row", "type", "init", "max raw"]
hdr(we, E0 - 1, eh)
for k in range(1, 17):
    r = E0 + k - 1
    R_ = f"$T{r}"
    def g(col): return f'IF({R_}="","",INDEX(Signals!${col}${S0}:${col}${SIG_END},{R_}))'
    we.cell(r, 20, f'=IFERROR(MATCH($C$6&"#"&{k},{SR("A")},0),"")')
    we.cell(r, 1, k)
    we.cell(r, 2, "=" + g("E")); we.cell(r, 3, "=" + g("F")); we.cell(r, 4, "=" + g("G")); we.cell(r, 5, "=" + g("I"))
    we.cell(r, 6, "=" + g("L")); we.cell(r, 7, "=" + g("M")); we.cell(r, 8, f'=IF({R_}="","",INDEX(Signals!$P${S0}:$P${SIG_END},{R_})&"")')
    we.cell(r, 21, "=" + g("S")); we.cell(r, 22, f'=IF({R_}="","",N(INDEX(Signals!$Q${S0}:$Q${SIG_END},{R_})))')
    we.cell(r, 23, f'=IF(B{r}="","",2^E{r}-1)')
    x = we.cell(r, 9, {1: 1, 2: 900, 3: 54.2, 4: 16.5, 5: 95}.get(k)); x.fill = INPUT_FILL; x.font = F_IN
    txtraw = f'INDEX({VC},MATCH(B{r}&"|"&I{r},{VB},0))'
    we.cell(r, 10, f'=IF(B{r}="","",IF(I{r}="",V{r},IF(U{r}="ASCII",CODE(I{r}&" "),IF(ISNUMBER(I{r}),MIN(W{r},MAX(0,ROUND((I{r}-G{r})/F{r},0))),IFERROR({txtraw},V{r})))))')
    we.cell(r, 11, f'=IF(B{r}="","",IF(I{r}="","start value",IF(ISNUMBER(I{r}),IF(ROUND((I{r}-G{r})/F{r},0)>W{r},"clipped to max",""),IF(U{r}="ASCII","",IF(ISERROR({txtraw}),"text not in value table: start value","")))))')
    for j in range(8):
        c = 12 + j
        we.cell(r, c, f'=IF(B{r}="",0,IF({j}<C{r},0,MOD(INT(J{r}*2^D{r}/256^({j}-C{r})),256)))')
        we.cell(r, c).font = F(size=8, color="7F7F7F")
    for c in range(1, 12):
        x = we.cell(r, c); x.border = BORDER; x.alignment = WRAPC if c not in (2, 11) else WRAP
        if c != 9: x.font = F_BASE
    we.cell(r, 2).font = F_BOLD
    for c in (20, 21, 22, 23): we.cell(r, c).font = F(size=8, color="A6A6A6")
EE = E0 + 15
we["A8"] = "Byte"; we["A9"] = "Decimal"; we["A10"] = "Hex"; we["A12"] = "Frame"
for a in ("A8", "A9", "A10", "A12"): we[a].font = F_BOLD
for j in range(8):
    c = 3 + j; colj = CL(12 + j)
    x = we.cell(8, c, j); x.font = F_BOLD; x.fill = FILL_LIGHT; x.alignment = CENTER; x.border = BORDER
    x = we.cell(9, c, f"=SUM({colj}{E0}:{colj}{EE})"); x.alignment = CENTER; x.border = BORDER
    x = we.cell(10, c, f"=DEC2HEX({CL(c)}9,2)"); x.alignment = CENTER; x.border = BORDER; x.font = F(bold=True, color="1F3864", size=11)
we["C12"] = '=C6&"   "&' + '&" "&'.join(f"{CL(3 + j)}10" for j in range(8))
we["C12"].font = F(bold=True, size=12, color="1F3864")
we.cell(EE + 2, 1, "How it works: raw = ROUND((value - offset) / scale) clipped to 0 ... 2^length - 1; each signal adds MOD(INT(raw x 2^bit / 256^(byte - first byte)), 256) to its bytes (Intel). "
                   "Signals never overlap, so the byte is the sum. Columns L-S show each signal's share; T-W are helpers.").font = F_NOTE
widths(we, [5, 26, 6, 5, 7, 7, 7, 6, 16, 8, 24, 5, 5, 5, 5, 5, 5, 5, 5, 5, 7, 6, 7])
for c in range(3, 11):
    if we.column_dimensions[CL(c)].width < 7: we.column_dimensions[CL(c)].width = 7
we.freeze_panes = "A14"
setup(we, DOC, REV, land=True)

# ===================================================================================== Error codes and examples
wc = wb.create_sheet("ErrorCodes")
WC = [7, 40, 34, 34, 9, 7, 7]
widths(wc, WC); title(wc, "8. Charger error and info codes and their CAN flags")
EC = [("E101", "Mains over-voltage (> 276 V for 1 s)", "508H Malfunction", "Error shutdown", "P-01", "Yes", "Yes"),
      ("E103", "Mains under-voltage (< 176 V for 1 s)", "508H Malfunction", "Error shutdown", "P-03", "Yes", "Yes"),
      ("E204", "DC over-voltage (above confirmed EV limit)", "508H ChargingSysError; 50AH DCOverVoltage", "Error shutdown, 200 A/s", "P-13", "Yes", "Yes"),
      ("E205", "DC absolute over-voltage > 150 V", "508H ChargingSysError; 50AH DCOverVoltage", "Emergency, HW path <= 30 ms", "P-14", "Yes", "Yes"),
      ("E207", "Short-circuit test on DC cable failed", "508H ChargingSysError; 50AH ShortCircuitFail", "Error shutdown", "P-16", "Yes", "Yes"),
      ("E208", "Insulation fault (pre-check)", "508H ChargingSysError + Malfunction", "Error shutdown", "P-17", "Yes", "Yes"),
      ("E301", "CP error band (T7-D09 only; V900 Rev B has no CP and no PP sense)", "508H ChargingSysError", "Error shutdown", "P-22", "Yes", "No"),
      ("E302", "CP < 3.9 V while energised (T7-D09 only; not used in V900)", "508H ChargingSysError", "Emergency, HW path <= 30 ms", "P-23", "Yes", "No"),
      ("E304", "CAN timeout (1000 ms)", "508H ChargingSysError; 50AH CANCommFail", "Error shutdown", "P-25", "Yes", "Yes"),
      ("E305", "Handshake timeout (6 s)", "508H ChargingSysError", "Error shutdown, never energised", "P-26", "Yes", "Yes"),
      ("E306", "Incompatible EV (protocol, AC mode, V_lim > 120 V)", "508H EVIncompatibility stays 1", "No energy transfer", "P-27", "Yes", "Yes"),
      ("E307", "EV reported an error (500H / 503H flags)", "508H ChargingSysError", "Error shutdown", "P-28", "Yes", "Yes"),
      ("E308", "Current collapse: EV contactor opened or connector pulled under load (V900)", "508H ChargingSysError", "Emergency, HW path <= 30 ms", "P-40", "No", "Yes"),
      ("E401", "Over-temperature", "508H Malfunction; 50AH OverTemperature", "Error shutdown", "P-29", "Yes", "Yes"),
      ("I601", "Stopped by the user at the charger", "508H StopControl = 1 during shutdown", "Normal shutdown", "P-37", "Yes", "Yes"),
      ("I603", "Authentication failed or not completed in 60 s", "508H EVAuthStatus = Failed (1)", "Back to B1", "P-39", "Yes", "Yes")]
table(wc, 5, ["Code", "Meaning", "CAN flags set", "Reaction", "SOR P-ID", "T7-D09", "V900"], EC, WC, center=(1, 5, 6, 7), bold_first=True)
setup(wc, DOC, REV, land=True, rows="5:5")

wx = wb.create_sheet("Examples")
WX = [8, 9, 30, 30, 70]
widths(wx, WX); title(wx, "9. Worked examples from a real trace")
wx["A4"] = ("Frames from the V2 reference session in github.com/chargeforbharat/LECCS (6 kW charger), decoded with this database (Python cantools). "
            "Type any of them into the Decoder sheet to see the same result.")
wx["A4"].font = F_NOTE
EXR = [("9311", "508H", "0C C0 B0 04 E8 03 FF FF", "Charger status", "Incompatible = 1, wait-for-auth = 1, auth = Pending; comm toggle = 1, unlock request = 1; rated 120.0 V; available 100.0 A; confirmed limit not available"),
       ("9312", "509H", "01 78 EC 01 00 00 FF FF", "Charger output", "Protocol 1 (V2); available power 0x78 = 120 x 50 W = 6000 W; output 0x01EC = 492 x 0.1 = 49.2 V; 0.0 A; remaining time not available"),
       ("9309", "500H", "00 22 00 00 FA FF FA FF", "EV request", "No error flags; enabled = 0; byte 1 = 0x22: reserved bit 1 = 1, comm toggle (b5) = 1; I_req 0.0 A; target and limit 0xFFFA = 6553.0 V (not set)"),
       ("9310", "501H", "01 0E A0 8C FF FF 00 00", "EV protocol / SoC", "Protocol 1 (V2); SoC 0x0E = 14 %; max charging time 0x8CA0 = 36000 s; estimated time not available"),
       ("9345", "505H", "EC 01 00 00 00 00 00 00", "EV battery", "BMS battery voltage 0x01EC = 49.2 V (matches 509H output); BMS current 0.0 A"),
       ("9314", "50AH", "04 00 00 00 00 00 00 00", "Charger capability / faults", "Byte 0 = 0x04: DC capability = 0, AC = 0, safe to unlatch = 1 (bit 2); no DC or AC error flags"),
       ("9306", "588H", "4D 59 48 00 00 00 00 00", "EV VIN 1", "ASCII 'M' 'Y' 'H' = WMI of the VIN")]
table(wx, 6, ["Trace #", "ID", "Data bytes (hex)", "Content", "Decoded"], EXR, WX, center=(1, 2), bold_first=True)
setup(wx, DOC, REV, land=True)

# ===================================================================================== Cover
cov = wb.create_sheet("Cover", 0)
C.cover(cov, "CAN communication matrix - LECCS V2 (IS 17017-31 Annex FF)", DOC,
        "Defines every CAN frame and signal between the charger (T7-D09 or V900) and the scooter, as in LECCS_IS17017-31_V2_T7D09.dbc and LECCS_IS17017-31_V2_V900.dbc (identical frames). "
        "Includes a live decoder and encoder for learning and bench work.",
        "Draft IS 17017-31 Version 2 (Jul-30), github.com/chargeforbharat/LECCS; SE-SOR-T7D-001 / SE-SOR-V900-001; V900-CIA-001",
        [("Messages", "22 frames: sender, receiver, cycle, signal count, bits used, bus load per frame and total"),
         ("Signals", "150 signals: byte, bit, start, length, scale, offset, range, unit, start value, N/A code, type, value table, description"),
         ("Bit_Layout", "8 x 8 bit map of every frame, one colour per signal"),
         ("ValueTables", "All value descriptions (raw <-> meaning)"),
         ("Decoder", "Type ID + 8 hex bytes from a trace -> every signal decoded (raw, physical, meaning)"),
         ("Encoder", "Type values or meanings -> the 8 bytes to send"),
         ("ErrorCodes", "Charger error / info codes, CAN flags, T7-D09 vs V900"),
         ("Examples", "Real trace frames decoded step by step")],
        [("Yellow cells", "Inputs you can change (Decoder bytes and ID, Encoder values and ID, bit rate, cycle times)"),
         ("Blue text", "Constants from the draft standard"),
         ("Byte order", "Intel (little-endian): the low byte comes first; bit 0 = least significant bit"),
         ("N/A", "FF (8-bit) / FFFF (16-bit) = not available, where the draft defines it"),
         ("Status", "Draft standard: re-check when IS 17017-31 V2 is published (TBC-09)")],
        rev=REV, approvers=[("Prepared", "System Engineer"), ("Reviewed", "Firmware Lead"), ("Approved", "Chief Engineer")])
for row in cov.iter_rows():
    for c in row:
        if isinstance(c.value, str) and "Company Confidential" in c.value: c.value = c.value.replace("Company Confidential", "Public")
order = ["Cover", "Messages", "Signals", "Bit_Layout", "ValueTables", "Decoder", "Encoder", "ErrorCodes", "Examples"]
wb._sheets = [wb[n] for n in order]
wb.active = 5
for w in wb.worksheets:
    if w["A3"].value and "Company Confidential" in str(w["A3"].value): w["A3"].value = str(w["A3"].value).replace("Company Confidential", "Public")
wb.save(OUT)
print("saved", OUT, "signals", len(rows), "value rows", len(vr))
