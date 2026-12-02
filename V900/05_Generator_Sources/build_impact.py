# -*- coding: utf-8 -*-
"""Change Impact Analysis V900-CIA-001: what the V900 (no CP, no PP sense) delta changes in the T7-D09 V2 baseline.
Inputs: v900_delta.py, work/base.json and work/v900.json (dump_data.py), the V2 DBC. Output: out/V900_CIA_..._RevB.xlsx"""
import sys, re, json
sys.path[:0] = ["/home/claude/t7d/v900", "/home/claude/t7d/vv"]
import v900_delta as D
import common as C
from common import F, F_BOLD, F_BASE, F_NOTE, F_SUB, F_IN, FILL_LIGHT, FILL_YEL, BORDER, WRAP, WRAPC, CENTER, DXF, NAVY, widths, table, sec, setup, hdr, est_h
from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.chart import BarChart, Reference
from openpyxl.utils import get_column_letter as CL
import cantools

C.SUB = D.META["subtitle"]; C.DATE = D.META["date"]
DOC, REV = D.META["cia_doc"], "B"
OUT = sys.argv[1]
B = json.load(open("/home/claude/t7d/v900/work/base.json", encoding="utf-8"))
N = json.load(open("/home/claude/t7d/v900/work/v900.json", encoding="utf-8"))
DBC = "/home/claude/t7d/out/LECCS_IS17017-31_V2_T7D09.dbc"


def title(ws, t):
    C.title(ws, t, DOC, REV, sub=D.META["subtitle"])


def by(lst, key, k=0):
    return {(x[key] if isinstance(x, dict) else x[k]): x for x in lst} if isinstance(key, str) else {x[k]: x for x in lst}


bSYS, nSYS = {q["id"]: q for q in B["SYS"]}, {q["id"]: q for q in N["SYS"]}
bSSR, nSSR = {q["id"]: q for q in B["SSR"]}, {q["id"]: q for q in N["SSR"]}


def num(v):
    return ("%g" % v) if isinstance(v, (int, float)) else str(v)


def limits(q):
    p = []
    for k, lab in (("mn", "min"), ("nom", "nom"), ("mx", "max")):
        if q.get(k) not in (None, ""): p.append(f"{lab} {num(q[k])}")
    s = ", ".join(p)
    if s: s = f"{q.get('param') or 'Value'}: {s} {q.get('unit') or ''}".strip()
    if q.get("cond"): s += (" · " if s else "") + "Cond.: " + q["cond"]
    return s


def rq(q, sys_=True):
    if q is None: return "—"
    t = q["stmt"]
    l = limits(q)
    if l: t += "\n[" + l + "]"
    meta = []
    if sys_: meta.append("Src: " + q["src"])
    if q.get("status") and q["status"] != "Draft": meta.append("Status: " + q["status"])
    if sys_: meta.append("Test: " + q["tc"])
    return t + "\n" + " · ".join(meta)


IMP = ["SAF", "CMP", "INT", "HW", "FW", "VER", "DOC"]
REG = []   # (cid, area, item, action, baseline, v900, reason, imp, location, status, cat)


def add(cid, area, item, action, old, new, reason, imp, loc, status="Done - V900 Rev B", cat=""):
    REG.append((cid, area, item, action, old, new, reason, imp, loc, status, cat))


# ---------------------------------------------------------------- requirements
for c in D.SYS_CHANGES:
    o, n = bSYS.get(c["id"]), nSYS.get(c["id"])
    if c["action"] == "Modify" and o["stmt"] == n["stmt"] and limits(o) == limits(n) and o["src"] == n["src"]:
        ov, nv = "Rationale: " + o["rat"], "Rationale: " + n["rat"]
    else:
        ov, nv = rq(o), (rq(n) if n else "Deleted (no CP in V900)")
    add(c["cid"], "System requirement", c["id"], c["action"], ov, nv, c["reason"], c["imp"],
        "SOR SysReq · SyRS SyRS / VCRM / RTM / Allocation · DVPR Req_Coverage", cat=c["id"].split("-")[1])
for c in D.SSR_CHANGES:
    i = "SSR-" + c["id"]
    nq = nSSR.get(c["id"])
    add(c["cid"], "Subsystem requirement", i, c["action"], rq(bSSR.get(c["id"]), False), (rq(nq, False) + "\nParent: " + nq["parent"]) if nq else "Deleted",
        c["reason"], c["imp"], "SOR SubsysReq · SyRS SSR")
bN, nN = {x[0]: x for x in B["NEEDS"]}, {x[0]: x for x in N["NEEDS"]}
for c in D.NEED_CHANGES:
    add(c["cid"], "Stakeholder need", c["id"], "Modify", bN[c["id"]][2], nN[c["id"]][2], c["reason"], c["imp"], "SOR Needs · SyRS Needs / RTM")
bS, nS = {x[0]: x for x in B["SUBSYS"]}, {x[0]: x for x in N["SUBSYS"]}
for c in D.SUBSYS_CHANGES:
    add(c["cid"], "Subsystem scope", c["id"], "Modify", bS[c["id"]][2], nS[c["id"]][2], c["reason"], c["imp"], "SOR ConOps · SyRS Context")

# ---------------------------------------------------------------- analysis tables
fmt = {
    "PINS": lambda r: f"Contact {r[0]} {r[1]} ({r[2]}, {r[3]}): {r[4]} · Unmated / mated: {r[5]} / {r[6]} · Reqs {r[7]}",
    "PROT": lambda r: f"{r[1]} · {r[2]} via {r[3]} · Threshold {r[4]} ({r[5]}) · Persistence {r[6]} · {r[8]}: {r[9]} · Code {r[13]} · {r[14]}",
    "SAFETY_FUNCS": lambda r: f"{r[1]} · Response {r[2]} · Reqs {r[3]}",
    "HARA": lambda r: f"{r[1]} · Situation: {r[2]} · Cause: {r[3]} · S{r[5]} × L{r[6]} → L'{r[10]} · {r[7]} · Measures: {r[8]} · Reqs {r[9]}",
    "COMPL": lambda r: f"{r[0]} {r[1]} {r[2]} · Design: {r[4]} · Status {r[5]} · Reqs {r[6]} · {r[7]}",
    "TCS": lambda r: f"{r[1]} · {r[4]} · {r[5]} · Accept: {r[6]} · {r[7]}",
    "INT_IF": lambda r: f"{r[1]}: {r[2]} · {r[3]} · {r[4]} · {r[5]}",
    "TBC": lambda r: f"{r[1]}: {r[2]} · Affects {r[3]} · Impact: {r[4]} · Owner {r[5]}",
    "RISKS": lambda r: f"{r[1]} · L{r[2]} × S{r[3]} · Mitigation: {r[4]} · Owner {r[5]}",
}
TAB = [("PINS", D.PIN_CHANGES, 0, "Connector pin (ICD)", "SOR ICD 9.1 · Fig. 12-V900"),
       ("PROT", D.PROT_CHANGES, 0, "Protection function", "SOR Protection · CANoe EVSE node"),
       ("SAFETY_FUNCS", D.SF_CHANGES, 0, "Safety function", "SOR HARA · SyRS Safety"),
       ("HARA", D.HARA_CHANGES, 0, "Hazard (HARA)", "SOR HARA · SyRS Safety"),
       ("COMPL", D.COMPL_CHANGES, 1, "Compliance matrix", "SOR Compliance"),
       ("TCS", D.TC_CHANGES, 0, "Test case", "SOR TestCases · SyRS TCS"),
       ("INT_IF", D.INTIF_CHANGES, 0, "Internal interface", "SOR ICD · SyRS Context")]
for name, chs, k, area, loc in TAB:
    bt, nt = {r[k]: r for r in B[name]}, {r[k]: r for r in N[name]}
    for c in chs:
        add(c["cid"], area, c["key"], "Delete" if c.get("delete") else ("Add" if c.get("add") else "Modify"), "—" if c.get("add") else fmt[name](bt[c["key"]]),
            "Deleted" if c.get("delete") else fmt[name](nt[c["key"]]),
            c["reason"], c["imp"], loc)
for name, chs, area, loc in (("TBC", D.TBC_ADD, "TBC register", "SOR TBC · SyRS TBC"), ("RISKS", D.RISK_ADD, "Risk register", "SOR Risks")):
    for c in chs:
        add(c["cid"], area, c["new"][0], "Add", "—", fmt[name](c["new"]), c["reason"], c["imp"], loc)

bST, nST = {r[0]: r for r in B["STATES"]}, {r[0]: r for r in N["STATES"]}
COLS = {2: "Entry", 3: "Actions", 4: "CP band → Detection (CAN)", 9: "Exit", 10: "Guard", 11: "On fault"}
for s in bST:
    diffs = [i for i in COLS if bST[s][i] != nST[s][i]]
    if diffs:
        add(D.STATE_CHANGE["cid"], "State machine", f"State {s}", "Modify", "\n".join(f"{COLS[i]}: {bST[s][i]}" for i in diffs),
            "\n".join(f"{COLS[i]}: {nST[s][i]}" for i in diffs), D.STATE_CHANGE["reason"], D.STATE_CHANGE["imp"], "SOR StateMachine · Fig. 11-V900 · CANoe")

# ---------------------------------------------------------------- verification
bT, nT = {x["id"]: x for x in B["T"]}, {x["id"]: x for x in N["T"]}
for c in D.TEST_CHANGES:
    o, n = bT[c["id"]], nT[c["id"]]
    add(c["cid"], "DV test", c["id"], "Modify", f"{o['name']} · Std: {o['std']} · Accept: {o['acc']} · Reqs: {', '.join(r[4:] for r in o['reqs'])}",
        f"{n['name']} · Std: {n['std']} · Accept: {n['acc']} · Reqs: {', '.join(r[4:] for r in n['reqs'])}", c["reason"], c["imp"], "DVPR · EVT / DVT plans · SyRS DV_Tests")
for (o, n), item in zip(D.PLAN_SUBS, ("Shutdown-timing procedure (EVT / DVT)", "Test equipment EQ-04")):
    add(D.PLAN_CHANGE["cid"], "EVT / DVT plan", item, "Modify", o, n, D.PLAN_CHANGE["reason"], D.PLAN_CHANGE["imp"], "EVT / DVT plans: Procedures, Equipment")
bL = {x["el"]: x for x in B["L"]}; nL = {x["el"]: x for x in N["L"]}
dl = lambda x: f"{x['id']} {x['el']}: {x['fn']} · FM: {x['fm']} · Effect: {x['fe']} · S{x['S']} O{x['O']} D{x['D']} {x['cls'] or ''} · {x['req']}"
for c in D.DFMEA_CHANGES:
    n = nL[c["new"]["el"]]
    add(c["cid"], "DFMEA", n["id"], "Add" if c.get("add") else "Modify", "—" if c.get("add") else dl(bL[c["key"]]), dl(n), c["reason"], c["imp"], "DFMEA")

# ---------------------------------------------------------------- design calcs and text (V-64)
P = D.SRC_PATCH_INFO
for item, o, n in [
    ("SOR Calcs I", "I. Control pilot divider: CP-PS 12 V ±1 V (standard) and 11.6 V ±0.3 V (design), RP 887 Ω, CP-R 887 Ω; Permission band 5.37-6.25 V worst case; open-circuit check vs 12 V",
     "I. Connector withdrawal under load: PP lead 2 mm at 1 m/s = 2 ms before the DC contacts part; scooter stop 15 ms; charger stop 15 ms after the collapse. Check CHK_WD = NO: the scooter-held latch must prevent withdrawal under load"),
    ("SOR Datasheet §4", "Control pilot & proximity: V_CP-PS, RP, PP-R, Wait / Permission / Error bands, 3.9 V emergency threshold",
     "Detection and proximity (no CP, no PP sense): PP-R for the scooter, PP not connected, CP not connected, first-frame detection ≤ 100 ms, session end 1.2 s, withdrawal stop ≤ 30 ms"),
    ("SOR key result K-07", "CP-PS at 12 V ±1 V can exceed the 12 V Wait limit; the 11.6 V design value removes this", "Detection is CAN-only; at fast pulls only the latch prevents arcing (Calcs I)"),
    ("SOR ConOps / assumptions", "Purpose: '900 W Type 7 (LECCS) DC-only EVSE'; IF-03 'CP/PP'; A-01 governing standard IS 17017-31", "Purpose: V900 CAN-only detection charger; IF-03 'no CP, PP for the scooter only'; A-01 adds the D-01 deviation"),
    ("SyRS key design value", "CP Permission band, worst case 5.37-6.25 V (CHG-001/002)", "Withdrawal under load: PP leads the DC contacts by about 2 ms; latch must prevent withdrawal (CHG-007, PRT-018)"),
    ("SyRS scope and A-02", "Product: Type 7 (LECCS) EVSE; vehicles: any Type 7 light EV with Part 31 communication", "Product: CAN-only detection charger (D-01); vehicles: bundled scooters meeting IR-01; standard Type 7 EVs excluded (SAF-009); A-02 adds IR-01 and the 503H latch"),
    ("Revision history (SOR, SyRS)", "Rev A, A amd 1 (T7-D09)", "V900 Rev A (PP sense) and Rev B (no PP sense), with the V-01…V-79 change summary"),
]:
    add(P["cid"], "Design calcs & text", item, "Modify", o, n, P["reason"], P["imp"], "SOR Calcs / Datasheet / ConOps · SyRS Intro / Changes")

# ---------------------------------------------------------------- documents and items outside the workbooks
OI = {"V-65": ("INT", "Unchanged", "Done - DBC reused"), "V-66": ("FW VER", "Modify", "Done - V900 CANoe package"), "V-67": ("DOC", "Add", "Done - Fig. 11-V900"),
      "V-68": ("HW DOC", "Add", "Done - Fig. 12-V900"), "V-69": ("DOC", "Modify", "Open"), "V-70": ("DOC", "Modify", "Done - V900 simulator"), "V-71": ("DOC", "Unchanged", "No action"),
      "V-72": ("INT FW", "Add", "Open - TBC-25"), "V-73": ("HW", "Modify", "Open - BOM at EVT")}
for cid, item, doc, imp, act in D.OTHER_IMPACTS:
    i, a, st = OI[cid]
    add(cid, "Other document / item", item, a, f"{doc}: {imp}", act, "Consequence of D-01 outside the generated workbooks", i, "See Documents sheet", st)

# ---------------------------------------------------------------- workbook
wb = Workbook()
cov = wb.active; cov.title = "Cover"
C.cover(cov, "Change Impact Analysis: V900 (no CP, no PP sense) against T7-D09 V2", DOC,
        "Lists every item of the T7-D09 V2 baseline that changes when the charger is built without a control pilot (V900), with the old and new text, the reason and the impact class. "
        "The register is generated from the delta file v900_delta.py, the same file that generates the V900 document set, so the two cannot drift apart.",
        D.META["baseline"] + "; V900 set: SE-SOR-V900-001, SE-SyRS-V900-001, SE-DVP-V900-001, SE-EVT/DVT-V900-001, SE-FMEA-V900-001; delta file v900_delta.py",
        [("Summary", "Counts of changes by area, action and impact class; requirement balance; chart"),
         ("Concept", "How V900 works without CP, side by side with T7-D09 V2, and what is lost"),
         ("Register", "Master change register: one row per changed item, baseline text, V900 text, reason, impact class, location, status (filterable)"),
         ("Req_Detail", "Field-by-field difference for every changed system and subsystem requirement"),
         ("Ripple", "For each changed system requirement: tests, protection and safety functions, hazards and DFMEA lines that trace to it"),
         ("Deviations", "Declared deviations D-01 (no control pilot) and D-02 (restricted vehicle compatibility)"),
         ("Documents", "Every T7-D09 V2 deliverable: impact and V900 counterpart"),
         ("Unchanged", "What does not change: requirement categories and every CAN frame of the DBC"),
         ("Open_Items", "Open decisions and actions created by V900")],
        [("V-nn", "Change ID in v900_delta.py. One ID can cover several register rows (e.g. V-32 covers all states)."),
         ("Action", "Modify / Add / Delete / Unchanged (confirmed no change)"),
         ("Impact class", "SAF safety · CMP compliance · INT interoperability · HW hardware · FW firmware · VER verification · DOC documentation; ● = affected"),
         ("Baseline", "T7-D09 Rev A amd 1, aligned to Draft IS 17017-31 Version 2 (Annex AA / EE / FF)")],
        approvers=[("Prepared", "System Engineer"), ("Reviewed", "Safety & Compliance"), ("Reviewed", "Firmware Lead"), ("Approved", "Chief Engineer")])

# Register
wr = wb.create_sheet("Register")
WR = [7, 17, 14, 9, 52, 52, 30, 5, 5, 5, 5, 5, 5, 5, 24, 15, 6]
widths(wr, WR); title(wr, "Change register: T7-D09 V2 → V900")
wr["A4"] = "Filter on any column. ● marks an affected impact class. Cat = requirement category (helper for the Unchanged sheet)."; wr["A4"].font = F_NOTE
rows = [(cid, area, item, act, o, n, why, *["●" if k in imp.split() else "" for k in IMP], loc, st, cat) for cid, area, item, act, o, n, why, imp, loc, st, cat in REG]
R0 = 5
end = table(wr, R0, ["CID", "Area", "Item", "Action", "T7-D09 V2 (baseline)", "V900", "Reason", *IMP, "V900 location", "Status", "Cat"], rows, WR,
            center=(1, 4, 8, 9, 10, 11, 12, 13, 14, 17))
for r in range(R0 + 1, end + 1):
    wr.row_dimensions[r].height = min(wr.row_dimensions[r].height, 150)
wr.freeze_panes = "E6"; wr.auto_filter.ref = f"A{R0}:{CL(len(WR))}{end}"
for txt, col in (("Delete", "F8CBAD"), ("Add", "E2EFDA"), ("Modify", "FFF2CC")):
    wr.conditional_formatting.add(f"D{R0+1}:D{end}", CellIsRule(operator="equal", formula=[f'"{txt}"'], fill=DXF(col)))
wr.conditional_formatting.add(f"P{R0+1}:P{end}", FormulaRule(formula=[f'LEFT(P{R0+1},4)="Open"'], fill=DXF("FFE699")))
setup(wr, DOC, REV, rows=f"{R0}:{R0}", a3=True)
RL = f"$6:${end}"
rng = lambda col: f"Register!${col}${R0+1}:${col}${end}"

# Summary
ws = wb.create_sheet("Summary", 1)
widths(ws, [34, 11, 11, 11, 12, 11, 34]); title(ws, "Summary of impact")
r = 5; sec(ws, r, "Changes by area", 7); r += 1
hdr(ws, r, ["Area", "Modify", "Add", "Delete", "Unchanged (confirmed)", "Total", "Note"])
areas = list(dict.fromkeys(x[1] for x in REG))
a0 = r + 1
for i, a in enumerate(areas):
    rr = a0 + i
    ws.cell(rr, 1, a)
    for j, act in enumerate(("Modify", "Add", "Delete", "Unchanged"), 2):
        ws.cell(rr, j, f'=COUNTIFS({rng("B")},$A{rr},{rng("D")},"{act}")')
    ws.cell(rr, 6, f'=COUNTIF({rng("B")},$A{rr})')
    for c in range(1, 8):
        x = ws.cell(rr, c); x.border = BORDER; x.font = F_BASE; x.alignment = WRAPC if c > 1 else WRAP
a1 = a0 + len(areas) - 1
rt = a1 + 1
ws.cell(rt, 1, "Total register rows").font = F_BOLD
for c in range(2, 7):
    ws.cell(rt, c, f"=SUM({CL(c)}{a0}:{CL(c)}{a1})").font = F_BOLD
for c in range(1, 8):
    ws.cell(rt, c).border = BORDER; ws.cell(rt, c).fill = FILL_LIGHT; ws.cell(rt, c).alignment = WRAPC if c > 1 else WRAP
ws.cell(rt, 7, f'="Change IDs: "&SUMPRODUCT(({rng("A")}<>"")/COUNTIF({rng("A")},{rng("A")}&""))').font = F_BASE
r = rt + 2
sec(ws, r, "Rows by impact class (a row can carry several classes)", 7); r += 1
hdr(ws, r, ["Impact class", "Rows", "", "", "", "", "Meaning"])
MEAN = {"SAF": "Safety: hazards, safety functions, emergency paths", "CMP": "Compliance / certification", "INT": "Interoperability with vehicles",
        "HW": "Hardware design", "FW": "Firmware / state machine", "VER": "Verification plan and tests", "DOC": "Documentation only"}
i0 = r + 1
for i, k in enumerate(IMP):
    rr = i0 + i; col = CL(8 + i)
    ws.cell(rr, 1, k); ws.cell(rr, 2, f'=COUNTIF({rng(col)},"●")'); ws.cell(rr, 7, MEAN[k])
    for c in (1, 2, 7):
        ws.cell(rr, c).border = BORDER; ws.cell(rr, c).font = F_BASE; ws.cell(rr, c).alignment = WRAPC if c == 2 else WRAP
r = i0 + len(IMP) + 1
sec(ws, r, "System requirement balance", 7); r += 1
nb = len(B["SYS"])
bal = [("Baseline system requirements (T7-D09 V2)", nb, "Input: SE-SyRS-T7D-001 Rev A amd 1"),
       ("Deleted", f'=COUNTIFS({rng("B")},"System requirement",{rng("D")},"Delete")', ""),
       ("Modified", f'=COUNTIFS({rng("B")},"System requirement",{rng("D")},"Modify")', ""),
       ("Added", f'=COUNTIFS({rng("B")},"System requirement",{rng("D")},"Add")', ""),
       ("V900 system requirements (calculated)", None, "Baseline − deleted + added"),
       ("V900 system requirements (generated SyRS)", len(N["SYS"]), "Input: SE-SyRS-V900-001 Rev B"),
       ("Check", None, ""),
       ("Baseline requirements carried over unchanged", None, "Baseline − deleted − modified"),
       ("Share of baseline unchanged", None, "")]
b0 = r
for i, (k, v, note) in enumerate(bal):
    rr = b0 + i
    ws.cell(rr, 1, k); ws.cell(rr, 2, v); ws.cell(rr, 7, note)
ws.cell(b0 + 4, 2, f"=B{b0}-B{b0+1}+B{b0+3}")
ws.cell(b0 + 6, 2, f'=IF(B{b0+4}=B{b0+5},"OK","MISMATCH")')
ws.cell(b0 + 7, 2, f"=B{b0}-B{b0+1}-B{b0+2}")
ws.cell(b0 + 8, 2, f"=B{b0+7}/B{b0}"); ws.cell(b0 + 8, 2).number_format = "0.0%"
for i in range(len(bal)):
    for c in (1, 2, 7):
        x = ws.cell(b0 + i, c); x.border = BORDER; x.font = F_BASE; x.alignment = WRAPC if c == 2 else WRAP
for rr in (b0, b0 + 5):
    ws.cell(rr, 2).font = F_IN
r = b0 + len(bal) + 1
sec(ws, r, "Key messages", 7); r += 1
for m in ["V900 removes the control pilot and has no PP feedback. The charger learns of a scooter only from its first CAN frame and of an unplug from CAN silence; the emergency path is the scooter's contactor (IR-01) plus a new current-collapse detector.",
          "The CAN layer is untouched: all 22 frames and 150 signals of the V2 DBC are reused as they are (Unchanged sheet).",
          "Two deviations follow: D-01 V900 cannot claim IS 17017-31 conformity; D-02 only scooters on the V900 compatibility list will charge. Standard Type 7 EVs are never energised (SAF-009).",
          "One new hazard (H-14: the EV has no hardwired stop) is reduced to Serious by the current-collapse detector, the 1 s CAN timeout and hardware voltage limits; its acceptance is open (TBC-27).",
          "Before DVT: agree the certification route (TBC-26), put IR-01 in the scooter interface agreement (TBC-25), confirm module V / I (TBC-28) and decide the PE check (TBC-29)."]:
    ws.cell(r, 1, "•"); ws.cell(r, 1).alignment = Alignment(horizontal="right", vertical="top")
    ws.cell(r, 2, m).alignment = WRAP; ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=7)
    ws.row_dimensions[r].height = est_h([(m, 88)]); r += 1
ch = BarChart(); ch.type = "bar"; ch.style = 10; ch.title = "Register rows by area"
ch.add_data(Reference(ws, min_col=6, min_row=a0, max_row=a1), titles_from_data=False)
ch.set_categories(Reference(ws, min_col=1, min_row=a0, max_row=a1))
ch.legend = None; ch.roundedCorners = False; ch.x_axis.delete = False; ch.y_axis.delete = False
ch.title.overlay = False if hasattr(ch.title, "overlay") else None
ch.height = 14; ch.width = 17; ch.x_axis.scaling.orientation = "maxMin"; ch.x_axis.tickLblSkip = 1; ch.gapWidth = 60
ch.series[0].graphicalProperties.solidFill = "2F5597"
ws.add_chart(ch, "I5")
setup(ws, DOC, REV, land=True)

# Concept
wc = wb.create_sheet("Concept", 2)
widths(wc, [26, 50, 50, 34]); title(wc, "How V900 works without a control pilot")
CMP = [("Vehicle detection", "CP falls from 12 V (Wait band) when the EV's CP-R loads it; EV reads PP-R", "First valid EV frame on CAN. The charger has no CP and does not sense PP; PP-R stays in the connector for the scooter's PP-Detect", "CHG-004, CHG-009, CHG-021"),
       ("Start of CAN", "When CP and PP indicate a connected vehicle", "Scooter starts CAN on its own PP detection; the charger stays silent until the first EV frame", "CHG-009, IR-01"),
       ("Permission to energise", "CP Permission band (EV closes S2) AND CAN charging-enabled", "503H latched (scooter inlet) AND 500H B1 b0 charging-enabled AND handshake / authentication: digital only", "CHG-005, CHG-012, PRT-012"),
       ("Error (cable / circuit fault)", "CP Error band 0-4 V → error shutdown ≤ 100 ms (E301)", "No charger-side detection. An open PP-R makes the scooter stay silent; a broken DC path shows as a current collapse (E308)", "CHG-006 deleted, P-22 deleted"),
       ("Emergency on unplug", "CP < 3.9 V for 30 ms → relays open (E302)", "Scooter opens its contactor on PP-Detect loss (IR-01); charger opens relays on the current collapse ≤ 30 ms (E308). At fast pulls the latch is the real protection (Calcs I)", "CHG-007, PRT-018, SF-01"),
       ("End of session", "CP / PP open → state A at once", "No EV frame for 1.2 s with the output off → state A", "CHG-022, P-41"),
       ("EV hardwired stop", "EV opens S2 → CP leaves Permission → charger stops", "None. EV stops via CAN (stop flag, 1 s timeout) or by opening its contactor; the current-collapse detector stops the charger ≤ 30 ms (E308)", "PRT-018, P-40, SF-07, H-14"),
       ("Standard Type 7 EV plugged in", "Charges (full LECCS interoperability)", "Never energised: the EV waits for CP and never sends CAN, so the V900 stays silent in state A", "SAF-009, D-02"),
       ("Latch status", "Charger latch sense and 503H", "503H only (latch on the scooter inlet)", "PRT-012/013"),
       ("Standards claim", "IS 17017-31 conformity (Draft V2 alignment)", "Deviation D-01 declared; route TBC-26", "CER-001/002, D-01"),
       ("CAN frames and DBC", "Draft V2 Annex FF: 22 frames, 150 signals", "Unchanged", "V-65")]
r = table(wc, 5, ["Function", "T7-D09 V2", "V900", "V900 refs"], CMP, [26, 50, 50, 34], bold_first=True)
r += 2; sec(wc, r, "Concept notes from the delta file", 4); r += 1
table(wc, r, ["Aspect", "Description", "", ""], [(a, b, "", "") for a, b in D.CONCEPT], [26, 134, 1, 1], bold_first=True)
for i in range(len(D.CONCEPT) + 1):
    wc.merge_cells(start_row=r + i, start_column=2, end_row=r + i, end_column=4)
for i, (a, b) in enumerate(D.CONCEPT):
    wc.row_dimensions[r + 1 + i].height = est_h([(b, 125)])
setup(wc, DOC, REV, land=True)

# Req_Detail
wd = wb.create_sheet("Req_Detail")
WD = [8, 14, 9, 14, 56, 56]
widths(wd, WD); title(wd, "Requirement field differences")
FIELDS = ["stmt", "param", "mn", "nom", "mx", "unit", "cond", "parent", "rat", "src", "type", "prio", "method", "tc", "alloc", "risk", "status", "pf"]
rows = []
for c in D.SYS_CHANGES + D.SSR_CHANGES:
    sysreq = c in D.SYS_CHANGES
    key = c["id"]; o = (bSYS if sysreq else bSSR).get(key); n = (nSYS if sysreq else nSSR).get(key)
    item = key if sysreq else "SSR-" + key
    for f in FIELDS:
        ov = o.get(f) if o else None; nv = n.get(f) if n else None
        if f not in (o or n): continue
        if ov != nv and not (ov in (None, "") and nv in (None, "")):
            rows.append((c["cid"], item, c["action"], f, "—" if o is None else num(ov) if ov not in (None, "") else "(blank)",
                         "Deleted" if n is None else num(nv) if nv not in (None, "") else "(blank)"))
end = table(wd, 5, ["CID", "Item", "Action", "Field", "T7-D09 V2", "V900"], rows, WD, center=(1, 3))
wd.freeze_panes = "E6"; wd.auto_filter.ref = f"A5:F{end}"
setup(wd, DOC, REV, rows="5:5")

# Ripple
wp = wb.create_sheet("Ripple")
WP = [7, 13, 8, 22, 22, 20, 14, 16, 22, 12]
widths(wp, WP); title(wp, "Ripple: what traces to each changed system requirement")
wp["A4"] = "Tests from the DVP assignment (baseline and V900); protection / safety functions, hazards and DFMEA lines from their requirement references in the V900 set."; wp["A4"].font = F_NOTE
REF = re.compile(r"([A-Z]{3})-(\d{3})((?:/\d{3})*)(?:\s*…\s*(\d{3}))?")


def expand(text):
    out = set()
    for cat, a, more, b in REF.findall(str(text)):
        nums = [int(a)] + [int(x) for x in more.split("/") if x]
        if b: nums += list(range(int(a), int(b) + 1))
        out |= {f"SYS-{cat}-{n:03d}" for n in nums}
    return out


def refs(tab, k, i, prefix=""):
    return ", ".join(r[0] for r in tab if i in expand(r[k]))


rows = []
for c in D.SYS_CHANGES:
    i = c["id"]
    bt = ", ".join(x["id"] for x in B["T"] if i in x["reqs"]) or "—"
    nt = ", ".join(x["id"] for x in N["T"] if i in x["reqs"]) or ("— (deleted)" if c["action"] == "Delete" else "—")
    fm = ", ".join(x["id"] for x in N["L"] if i in expand(x["req"]))
    rows.append((c["cid"], i, c["action"], bt, nt, refs(N["PROT"], 14, i) or "—", refs(N["SAFETY_FUNCS"], 3, i) or "—", refs(N["HARA"], 9, i) or "—", fm or "—",
                 (nSYS.get(i) or bSYS[i])["tc"]))
end = table(wp, 5, ["CID", "Requirement", "Action", "DV tests (T7-D09 V2)", "DV tests (V900)", "Protection functions", "Safety functions", "Hazards", "DFMEA lines (V900)", "Test case"],
            rows, WP, center=(1, 3))
wp.freeze_panes = "C6"; wp.auto_filter.ref = f"A5:J{end}"
setup(wp, DOC, REV, rows="5:5")

# Deviations
wv = wb.create_sheet("Deviations")
WV = [8, 22, 40, 42, 44, 22]
widths(wv, WV); title(wv, "Declared deviations")
table(wv, 5, ["ID", "Deviation", "Requirement of the standard / baseline", "V900 implementation", "Consequence", "Change IDs"], D.DEVIATIONS, WV, center=(1,), bold_first=True)
r = 9
wv.cell(r, 1, "Deviations must be listed in the type-test plan (SYS-CER-001), on the product label and in the user manual, and accepted by the certification body before DVT (TBC-26).").font = F_NOTE
setup(wv, DOC, REV, land=True)

# Documents
wo = wb.create_sheet("Documents")
WO = [30, 22, 44, 36, 18]
widths(wo, WO); title(wo, "Documents and items affected")
cnt = lambda locs: sum(1 for x in REG if any(l in x[8] for l in locs))
DOCS = [
    ("SOR & technical specification", "SE-SOR-T7D-001 Rev A amd 1", "SysReq, SubsysReq, Needs, ConOps, Datasheet §4, Calcs I, Protection, StateMachine, ICD, HARA, Compliance, TestCases, TBC, Risks",
     "V900_SOR_Spec_SE-SOR-V900-001_RevB.xlsx (regenerated)", "Done"),
    ("System requirements specification", "SE-SyRS-T7D-001 Rev A amd 1", "SyRS, SSR, Needs, Context, VCRM, RTM, Allocation, Safety, TBC, key values, scope, revision history",
     "V900_SyRS_SE-SyRS-V900-001_RevB.xlsx (regenerated)", "Done"),
    ("DVP&R", "SE-DVP-T7D-001", "DV-CTL-01, DV-CTL-03, DV-INT-01, DV-SAF-02; requirement coverage", "V900_DVPR_SE-DVP-V900-001_RevB.xlsx", "Done"),
    ("EVT plan", "SE-EVT-T7D-001", "Shutdown-timing procedure; EQ-04 emulator", "V900_EVT_Plan_SE-EVT-V900-001_RevB.xlsx", "Done"),
    ("DVT plan", "SE-DVT-T7D-001", "As EVT; test matrix follows the DVP", "V900_DVT_Plan_SE-DVT-V900-001_RevB.xlsx", "Done"),
    ("DFMEA", "SE-FMEA-T7D-001", "CP generator → CAN detection; CP comparator → scooter contactor response (IR-01); new FM-065 current-collapse detector (CC)", "V900_DFMEA_SE-FMEA-V900-001_RevB.xlsx", "Done"),
    ("CAN database", "SE-CAN-T7D-001 (DBC)", "None", "LECCS_IS17017-31_V2_V900.dbc (identical frames and signals)", "Done"),
    ("CAN matrix", "T7D09 CAN matrix (CANoe package)", "None for frames and signals; V900 does not use E301 / E302; E308 added (current collapse)", "Included in the V900 CANoe package", "Done"),
    ("CANoe simulation", "T7D09_LECCS_CANoe.zip", "EVSE / EV nodes, control DBC, test module", "V900_LECCS_CANoe.zip", "Done"),
    ("Fig. 01 system context", "T7-D09 Fig. 01", "IF-03 label 'CP / PP'", "Redraw (label only)", "Open"),
    ("Fig. 02 power architecture", "T7-D09 Fig. 02", "Contact 6 CP and CP-PS / RP block", "Redraw; Fig. 12-V900 shows the new interface", "Open"),
    ("Fig. 03 state machine (Part 31)", "T7-D09 Fig. 03", "CP Wait / Permission annotations", "V900_Fig03_state_machine.png (Rev B)", "Done"),
    ("Fig. 04 status state machine", "T7-D09 Fig. 04", "'plugged in (PP + CP)'", "Label only", "Open"),
    ("Fig. 05 DC session flow", "T7-D09 Fig. 05", "'PP-R and CP detected?' decision; CP Wait", "Redraw", "Open"),
    ("Fig. 06 power-limit flow", "T7-D09 Fig. 06", "None", "Reuse", "No action"),
    ("Fig. 07 shutdown flow", "T7-D09 Fig. 07", "CP error band and CP < 3.9 V triggers", "Redraw with current collapse and CAN silence", "Open"),
    ("Fig. 08 fault handling", "T7-D09 Fig. 08", "P-22 'CP' monitor", "Label update", "Open"),
    ("Fig. 09 sequence", "T7-D09 Fig. 09", "CP Wait / Permission messages", "Redraw", "Open"),
    ("Fig. 10 V-model", "T7-D09 Fig. 10", "'≥ 3 OEMs' interoperability; '188 / 188' coverage", "Text update (listed scooters; 191 requirements)", "Open"),
    ("Fig. 11 system flow with CAN IDs", "T7-D09 Fig. 11 Rev B", "CP rows and CP emergency", "T7-D09_Fig11 → V900_Fig11_system_flow_can.png", "Done"),
    ("Fig. 12 vehicle interface (new)", "Draft V2 Fig. AA.1", "CP-PS, RP, CP-D removed; PP to the scooter only", "V900_Fig12_interface.png (Rev B)", "Done"),
    ("Interactive CAN simulator", "Artifact 'Ideal CAN Session Simulator'", "CP voltage display; CP band text", "V900 simulator (Rev B text)", "Done"),
    ("SyRS shared doc", "T7-D09 SyRS (Claude doc)", "Describes T7-D09", "No change; V900 uses the workbook", "No action"),
    ("Scooter interface agreement", "OEM (outside baseline)", "EV must start CAN on its own PP detection, not require CP and open its contactor ≤ 20 ms after PP loss (IR-01)", "New agreement (TBC-25)", "Open"),
    ("Controller BOM", "T7-D09 BOM", "CP parts out; no PP sense; current-collapse comparator in", "BOM update; CP footprint kept DNP (R-11)", "Open"),
]
end = table(wo, 5, ["Document / item", "T7-D09 V2 reference", "What is affected", "V900 counterpart / action", "Status"], DOCS, WO, center=(5,), bold_first=True)
wo.conditional_formatting.add(f"E6:E{end}", CellIsRule(operator="equal", formula=['"Open"'], fill=DXF("FFE699")))
wo.conditional_formatting.add(f"E6:E{end}", CellIsRule(operator="equal", formula=['"Done"'], fill=DXF("E2EFDA")))
setup(wo, DOC, REV, land=True, rows="5:5")

# Unchanged
wu = wb.create_sheet("Unchanged")
widths(wu, [12, 30, 13, 11, 11, 11, 13, 13, 6, 10, 26, 9, 13, 9])
title(wu, "What does not change")
sec(wu, 5, "System requirements by category", 8)
hdr(wu, 6, ["Category", "Name", "Baseline count", "Modified", "Added", "Deleted", "V900 count", "Unchanged"])
CATN = {"FUN": "Functions", "INP": "Supply", "DCO": "DC output", "ISO": "Insulation", "PRT": "Protection", "CHG": "Detection & sequence", "COM": "EV comms (CAN)",
        "CNX": "Connectivity", "HMI": "User interface", "MTR": "Energy display", "MEC": "Mechanical", "ENV": "Environment", "EMC": "EMC", "THM": "Thermal", "SAF": "Functional safety",
        "CYB": "Cyber security", "SWF": "Software / firmware", "RAM": "Reliability", "CER": "Certification", "INS": "Installation", "DOC": "Marking & docs", "CBL": "Cable assembly"}
cats = list(dict.fromkeys(q["id"].split("-")[1] for q in B["SYS"]))
u0 = 7
for i, cat in enumerate(cats):
    rr = u0 + i
    vals = [cat, CATN.get(cat, cat), sum(1 for q in B["SYS"] if q["id"].split("-")[1] == cat)]
    for j, v in enumerate(vals, 1): wu.cell(rr, j, v)
    for j, act in enumerate(("Modify", "Add", "Delete"), 4):
        wu.cell(rr, j, f'=COUNTIFS({rng("B")},"System requirement",{rng("Q")},$A{rr},{rng("D")},"{act}")')
    wu.cell(rr, 7, f"=C{rr}+E{rr}-F{rr}"); wu.cell(rr, 8, f"=C{rr}-D{rr}-F{rr}")
    for c in range(1, 9):
        x = wu.cell(rr, c); x.border = BORDER; x.font = F_IN if c == 3 else F_BASE; x.alignment = WRAPC if c > 2 else WRAP
ut = u0 + len(cats)
wu.cell(ut, 1, "Total").font = F_BOLD
for c in range(3, 9):
    wu.cell(ut, c, f"=SUM({CL(c)}{u0}:{CL(c)}{ut-1})").font = F_BOLD
for c in range(1, 9):
    wu.cell(ut, c).border = BORDER; wu.cell(ut, c).fill = FILL_LIGHT; wu.cell(ut, c).alignment = WRAPC
wu.cell(ut + 1, 1, "Baseline counts are inputs (blue) taken from SE-SyRS-T7D-001 Rev A amd 1; the other columns count the Register.").font = F_NOTE
db = cantools.database.load_file(DBC)
sec(wu, 5, "", 0) if False else None
wu.cell(5, 10, "CAN frames (Draft V2 Annex FF, DBC SE-CAN-T7D-001)").font = F_BOLD
for c in range(10, 15): wu.cell(5, c).fill = C.FILL_SEC; wu.cell(5, c).border = BORDER
hdr(wu, 6, ["ID", "Frame", "Sender", "Cycle (ms)", "Signals"], c0=10)
for i, m in enumerate(sorted(db.messages, key=lambda m: m.frame_id)):
    rr = 7 + i
    for j, v in enumerate([f"{m.frame_id:03X}H", m.name, ", ".join(m.senders), m.cycle_time or "event", len(m.signals)], 10):
        x = wu.cell(rr, j, v); x.border = BORDER; x.font = F_BASE; x.alignment = WRAPC if j != 11 else WRAP
fe = 7 + len(db.messages)
wu.cell(fe, 11, "Total signals").font = F_BOLD; wu.cell(fe, 14, f"=SUM(N7:N{fe-1})").font = F_BOLD
wu.cell(fe + 1, 10, "Status of every frame and signal in V900: unchanged (CP is not carried on CAN).").font = F_NOTE
setup(wu, DOC, REV, land=True)

# Open items
wq = wb.create_sheet("Open_Items")
WQ = [9, 40, 44, 18, 14, 12]
widths(wq, WQ); title(wq, "Open items created by V900")
OPEN = [(t["new"][0], t["new"][1], t["new"][2] + " · " + t["new"][4], t["new"][5], "Before DVT" if t["new"][0] != "TBC-25" else "Before EVT", "Open") for t in D.TBC_ADD]
OPEN += [(x["new"][0], x["new"][1], x["new"][4], x["new"][5], "Before DVT", "Open") for x in D.RISK_ADD]
OPEN += [("A-01", "Redraw Figs 01, 02, 04, 05, 07-10 for V900", "See Documents sheet", "Systems Eng", "Before PDR", "Open"),
         ("A-03", "Controller BOM and PCB: remove CP parts, add the current-collapse comparator, keep CP footprint DNP", "R-11 fallback to T7-D09 build", "HW Lead", "EVT build", "Open"),
         ("A-04", "Product label and manual: 'for listed scooter models only'; declare D-01", "D-02, R-12", "Product Mgmt", "DVT", "Open")]
end = table(wq, 5, ["ID", "Item", "Detail", "Owner", "Due", "Status"], OPEN, WQ, center=(1, 5, 6), bold_first=True)
setup(wq, DOC, REV, land=True, rows="5:5")

order = ["Cover", "Summary", "Concept", "Register", "Req_Detail", "Ripple", "Deviations", "Documents", "Unchanged", "Open_Items"]
wb._sheets = [wb[n] for n in order]
for w in wb.worksheets:
    for row in w.iter_rows():
        for c in row:
            if c.font and c.font.name != "Arial" and c.value is not None:
                c.font = F(bold=c.font.b, italic=c.font.i, color=c.font.color, size=c.font.sz or 9)
wb.save(OUT)
print("saved", OUT, "register rows", len(REG), "change IDs", len({x[0] for x in REG}))
