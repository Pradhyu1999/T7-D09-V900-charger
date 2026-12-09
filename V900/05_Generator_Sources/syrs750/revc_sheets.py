# -*- coding: utf-8 -*-
# Inserted into build_syrs750.py before the sheet ordering (shares its namespace: wb, cell, note, hdr, title, setup, widths, ...).
# =====================================================================================================  REV C: STATES, TRANSITIONS, PROTECTION, PARAMETERS, HMI, ERROR CODES
_IDRE = re.compile(r"\b(SSR-)?([A-Z]{3,4})-(\d{3})\b")
def _check_refs(text, where):
    for m in _IDRE.finditer(text or ""):
        if m.group(1):
            assert "SSR-" + m.group(2) + "-" + m.group(3) in SSR_SET, (where, m.group(0))
        elif m.group(2) in CAT:
            assert f"SYS-{m.group(2)}-{m.group(3)}" in SYS_SET, (where, m.group(0))
def _first(text):
    m = re.search(r"\b(SYS-)?([A-Z]{3})-(\d{3})\b", text or "")
    return f"SYS-{m.group(2)}-{m.group(3)}" if m else ""
SYSID = f"SyRS!$A${R0}:$A${LS}"

# ---------------------------------------------------------------- States
wst = wb.create_sheet("State_Overview")
STC = [("st", "State", 9), ("name", "Name", 16), ("alias", "Name in V900 drawing / CAN matrix", 17), ("entry", "Entry condition", 26), ("act", "EVSE actions", 42),
       ("out", "Output / power module", 22), ("s508", "508H se_param_1 values", 40), ("s509", "509H, 510H, 50AH values", 34), ("evfr", "Scooter frames", 18),
       ("hmi", "Status light (HMI sheet)", 13), ("exit", "Exit → next state", 34), ("tmo", "Time limit → action", 28), ("flt", "Faults", 28), ("ocpp", "OCPP status", 12),
       ("req", "Requirements", 16)]
widths(wst, [c[2] for c in STC]); title(wst, "3.B State overview: one row per state with the CAN values (detail in the States sheet)", DOC, REV)
note(wst, 4, "Summary of each state and the 508H / 509H / 510H / 50AH values it transmits. The binding entry and action conditions are in the States sheet (SYS-CHG-008). Signal names: LECCS repo DBC.")
hdr(wst, 5, [c[1] for c in STC], h=30)
for i, s in enumerate(TB.STATES):
    r = R0 + i
    _check_refs(s["req"], s["st"])
    for j, (k, h, w) in enumerate(STC, 1):
        cell(wst, r, j, s[k], font=F_BOLD if k == "st" else F_BASE, al=WRAPC if k in ("st", "ocpp") else WRAP)
    wst.row_dimensions[r].height = min(409, est_h([(s[k], w) for k, h, w in STC]))
LSTA = R0 + len(TB.STATES) - 1
wst.freeze_panes = "C6"; wst.auto_filter.ref = f"A5:{CL(len(STC))}{LSTA}"
note(wst, LSTA + 2, "Annex EE E2 (charging permission reset) is not used: aborts before energisation return to A or B1 with the codes shown. The V900 drawing's 'Fault State E2 (recoverable)' is E3 here; its 'E3 non-recoverable' is SHUTDOWN.")
note(wst, LSTA + 3, "Charger_OpReq / Charger_CtrlMode are the V900 internal commands to the power module (IDs TBC-35). Values in 508H / 50AH not listed for a state are as in state A.")
setup(wst, DOC, REV, a3=True, rows="5:5")


# ---------------------------------------------------------------- States: entry conditions and action conditions (binding, SYS-CHG-008, SYS-STM-035)
import revc_states as SC, check_states as CS, revc_timing as TT
wsc = wb.create_sheet("States")
WSC = [13, 8, 10, 13, 6, 12, 36, 46, 16, 11, 13, 15, 9, 9, 4]
widths(wsc, WSC); title(wsc, "3.A State requirements: entry conditions and action conditions for every state, with priority", DOC, REV)
note(wsc, 4, "EC = entry condition: from which state and when the state is entered, and what the EVSE does on entry. AC = action condition: while in the state, when the condition is true the EVSE shall act within the timing, then stay or go to the next state. "
             "Priority (SYS-STM-035): every cycle the ranked conditions are evaluated in rank order; the first true condition that leaves the state, or the first true Block (guard), ends the evaluation; true conditions ranked before it that stay are also executed; Continuous conditions always run.")
hdr(wsc, 5, SC.HDR + ["From list"], h=30)
BAND = PatternFill("solid", start_color="D9E1F2")
LSC = R0 + len(SC.ROWS) + len(TB.STATES) - 1
r = R0
SINFO = {s["st"]: s for s in TB.STATES}
order_st = [s["st"] for s in TB.STATES]
assert {x[1] for x in SC.ROWS} == set(order_st), {x[1] for x in SC.ROWS} ^ set(order_st)
for st in order_st:
    s = SINFO[st]
    band = f"{s['name']}  |  V900 drawing / CAN matrix: {s['alias']}  |  Output: {s['out']}  |  Status light: {s['hmi']}  |  OCPP: {s['ocpp']}"
    for j_, v in enumerate([st, st, "State", band], 1):
        cell(wsc, r, j_, v, font=F_BOLD, al=WRAP if j_ == 4 else WRAPC, fill=BAND)
    for j_ in range(5, 15): cell(wsc, r, j_, None, fill=BAND)
    wsc.merge_cells(start_row=r, start_column=4, end_row=r, end_column=14)
    wsc.row_dimensions[r].height = est_h([(band, sum(WSC[3:14]) * 0.95)])
    r += 1
    for x in [x for x in SC.ROWS if x[1] == st]:
        _check_refs(x[8], x[0])
        assert x[9] in TC_NAME, (x[0], x[9])
        rk = SC.RANK.get(x[0], "—")
        chk = (f'=IF(COUNTIF({SYSID},"{_first(x[8])}")=0,"NO REQ",IF(COUNTIF(TCS!$A${R0}:$A${LTC},M{r})=0,"NO TC",'
               f'IF(AND(E{r}<>"—",COUNTIFS($B${R0}:$B${LSC},B{r},$E${R0}:$E${LSC},E{r})>1),"DUP RANK","OK")))')
        vals = [x[0], x[1], x[2], SC.CLS[x[0]], rk, x[3], x[4], x[5], x[6], x[7], SC.VIA.get(x[0], "—" if x[7] in ("Stay", "—") else ""), x[8], x[9], chk,
                f'=IF(C{r}="Entry condition",","&SUBSTITUTE(F{r}," ","")&",","")']
        for j_, v in enumerate(vals, 1):
            cell(wsc, r, j_, v, font=F_BOLD if j_ == 1 else F_BASE, al=WRAPC if j_ in (1, 2, 3, 4, 5, 6, 9, 10, 11, 13, 14) else WRAP)
        wsc.row_dimensions[r].height = est_h(zip(vals[:14], WSC))
        r += 1
assert r - 1 == LSC
wsc.column_dimensions["O"].hidden = True
wsc.conditional_formatting.add(f"C{R0}:C{LSC}", FormulaRule(formula=[f'C{R0}="Entry condition"'], fill=DXF(GRN)))
wsc.conditional_formatting.add(f"C{R0}:C{LSC}", FormulaRule(formula=[f'C{R0}="Action condition"'], fill=DXF(YEL)))
for k_, col in (("Non-recoverable fault", RED), ("Emergency fault", RED), ("Error fault", AMB)):
    wsc.conditional_formatting.add(f"D{R0}:D{LSC}", FormulaRule(formula=[f'D{R0}="{k_}"'], fill=DXF(col)))
OKRED(wsc, f"N{R0}:N{LSC}", f"N{R0}")
wsc.freeze_panes = "C6"; wsc.auto_filter.ref = f"A5:N{LSC}"
r = LSC + 2
sec(wsc, r, "Priority classes (rank order inside each state follows this order)", 14); r += 1
table(wsc, r, ["#", "Class", "Meaning", "", "", "", "", "", "", "", "", "", "", ""],
      [(k_ + 1, c_, SC.CLASS_TXT[c_]) + (None,) * 11 for k_, c_ in enumerate(SC.CLASSES)], WSC, center=(1,))
for k_ in range(len(SC.CLASSES) + 1): wsc.merge_cells(start_row=r + k_, start_column=3, end_row=r + k_, end_column=14)
setup(wsc, DOC, REV, a3=True, rows="5:5")
N_EC = sum(1 for x in SC.ROWS if x[2] == "Entry condition"); N_AC = len(SC.ROWS) - N_EC

# ---------------------------------------------------------------- State_Checks
wck = wb.create_sheet("State_Checks")
NS = len(order_st)
WCK = [12] + [7.2] * NS + [10]
widths(wck, WCK); title(wck, "3.H State-machine checks: transition matrix, per-state checks and build-script checks", DOC, REV)
note(wck, 4, "Parts A and B are formulas on the States sheet and update when it changes. Part C is the result of check_states.py at build time (graph checks that formulas cannot do).")
sec(wck, 5, "Result", NS + 2)
cell(wck, 6, 1, "Total failures", font=F_BOLD)
wck.merge_cells(start_row=6, start_column=1, end_row=6, end_column=4)
r = 8
sec(wck, r, "A. Transition matrix: number of exits from the row state to the column state. NO ENTRY = exit with no matching entry condition; NO EXIT = entry condition with no matching exit; 'any' = entered from any state", NS + 2); r += 1
hdr(wck, r, ["From → to"] + order_st + ["Exits"], h=24)
M0 = r + 1
SB, SCK, SJ, SN = (f"States!$B${R0}:$B${LSC}", f"States!$C${R0}:$C${LSC}", f"States!$J${R0}:$J${LSC}", f"States!$O${R0}:$O${LSC}")
for a_, fr in enumerate(order_st):
    rr = M0 + a_
    cell(wck, rr, 1, fr, font=F_BOLD, al=WRAPC)
    for b_, to in enumerate(order_st):
        cc = CL(b_ + 2)
        n_ = f'COUNTIFS({SB},"{fr}",{SCK},"Action condition",{SJ},"{to}")'
        m_ = f'COUNTIFS({SB},"{to}",{SCK},"Entry condition",{SN},"*,{fr},*")'
        y_ = f'COUNTIFS({SB},"{to}",{SCK},"Entry condition",{SN},",Anystate,")'
        f_ = f'=IF(AND({n_}=0,{m_}=0),IF({y_}>0,"any",""),IF({n_}=0,"NO EXIT",IF(OR({m_}>0,{y_}>0),{n_},"NO ENTRY")))'
        cell(wck, rr, b_ + 2, f_, al=WRAPC, fill=FILL_LIGHT if fr == to else None)
    cell(wck, rr, NS + 2, f'=COUNTIFS({SB},"{fr}",{SCK},"Action condition")-COUNTIFS({SB},"{fr}",{SCK},"Action condition",{SJ},"Stay")', font=F_BOLD, al=WRAPC)
M1 = M0 + NS - 1
MR = f"B{M0}:{CL(NS + 1)}{M1}"
wck.conditional_formatting.add(MR, FormulaRule(formula=[f'OR(B{M0}="NO ENTRY",B{M0}="NO EXIT")'], fill=DXF(RED)))
wck.conditional_formatting.add(MR, FormulaRule(formula=[f'ISNUMBER(B{M0})'], fill=DXF(GRN)))
r = M1 + 2
sec(wck, r, "B. Per-state checks (formulas)", NS + 2); r += 1
PSH = ["State", "Entry conditions", "Action conditions", "Exits", "Ranked", "Must handle scooter loss", "Scooter-loss rows", "Result"]
hdr(wck, r, PSH, h=44)
for k_ in range(len(PSH)): pass
P0 = r + 1
for a_, st in enumerate(order_st):
    rr = P0 + a_
    must = "Y" if st in CS.REQ_LOSS else "N"
    vals = [st, f'=COUNTIFS({SB},A{rr},{SCK},"Entry condition")', f'=COUNTIFS({SB},A{rr},{SCK},"Action condition")',
            f'=C{rr}-COUNTIFS({SB},A{rr},{SCK},"Action condition",{SJ},"Stay")', f'=COUNTIFS({SB},A{rr},States!$E${R0}:$E${LSC},">0")', must,
            f'=COUNTIFS({SB},A{rr},{SCK},"Action condition",States!$G${R0}:$G${LSC},"*no 500H received for 1.2 s*")+COUNTIFS({SB},A{rr},{SCK},"Action condition",States!$G${R0}:$G${LSC},"*missing for 1000 ms*")',
            f'=IF(AND(B{rr}>0,D{rr}>0,OR(F{rr}="N",G{rr}>0)),"OK","CHECK")']
    for j_, v in enumerate(vals, 1): cell(wck, rr, j_, v, font=F_BOLD if j_ == 1 else F_BASE, al=WRAPC)
P1 = P0 + NS - 1
OKRED(wck, f"H{P0}:H{P1}", f"H{P0}")
r = P1 + 2
sec(wck, r, "C. Build-script checks (check_states.py; graph checks)", NS + 2); r += 1
hdr(wck, r, ["ID", "Check", "", "", "", "", "", "", "Result", "Details"] + [""] * (NS - 8), h=24)
for k_ in range(r, r + 1): wck.merge_cells(start_row=k_, start_column=2, end_row=k_, end_column=8); wck.merge_cells(start_row=k_, start_column=10, end_row=k_, end_column=NS + 2)
S0 = r + 1
CS_RES = CS.run()
for a_, x in enumerate(CS_RES):
    rr = S0 + a_
    cell(wck, rr, 1, x[0], font=F_BOLD, al=WRAPC); cell(wck, rr, 2, x[1]); cell(wck, rr, 9, x[2], font=F_BOLD, al=WRAPC); cell(wck, rr, 10, x[3])
    for c_ in list(range(3, 9)) + list(range(11, NS + 3)): cell(wck, rr, c_, None)
    wck.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=8); wck.merge_cells(start_row=rr, start_column=10, end_row=rr, end_column=NS + 2)
    wck.row_dimensions[rr].height = est_h([(x[1], 50), (x[3], 70)])
S1 = S0 + len(CS_RES) - 1
wck.conditional_formatting.add(f"I{S0}:I{S1}", FormulaRule(formula=[f'I{S0}="PASS"'], fill=DXF(GRN)))
wck.conditional_formatting.add(f"I{S0}:I{S1}", FormulaRule(formula=[f'I{S0}="FAIL"'], fill=DXF(RED)))
cell(wck, 6, 5, f'=COUNTIF({MR},"NO ENTRY")+COUNTIF({MR},"NO EXIT")+COUNTIF(H{P0}:H{P1},"CHECK")+COUNTIF(I{S0}:I{S1},"FAIL")', font=F_BOLD, al=WRAPC)
wck.conditional_formatting.add("E6", FormulaRule(formula=['E6=0'], fill=DXF(GRN)))
wck.conditional_formatting.add("E6", FormulaRule(formula=['E6>0'], fill=DXF(RED)))
wck.freeze_panes = "B6"
CS.export("/home/claude/t7d/v900/syrs750/out/V900_State_Table_SE-SyRS-V900-001_RevC.json")
setup(wck, DOC, REV, a3=True)

# ---------------------------------------------------------------- Timing_Budget
wtb = wb.create_sheet("Timing_Budget")
WTB = [7, 28, 15, 14, 9, 9, 8, 9, 9, 10, 8, 9, 8, 22, 8, 9, 14, 34]
widths(wtb, WTB); title(wtb, "3.I Timing budget of the safety reactions against Draft IS 17017-31 V2 (formulas)", DOC, REV)
note(wtb, 4, "Each chain adds the time of every element from the start event to the end point (ms). Inputs (blue on yellow) are design assumptions; change one and every chain re-checks. 'OK (tight)' = margin below 20 % of the limit.")
r = 5; sec(wtb, r, "A. Inputs", 18); r += 1
hdr(wtb, r, ["ID", "Input", "Value", "Unit", "Basis", "", "", "", "", "Status"], h=22)
wtb.merge_cells(start_row=r, start_column=5, end_row=r, end_column=9)
TI = {}
for x in TT.INPUTS:
    r += 1; TI[x[0]] = f"$C${r}"
    cell(wtb, r, 1, x[0], font=F_BOLD, al=WRAPC); cell(wtb, r, 2, x[1]); cell(wtb, r, 3, x[2], font=F_IN, al=WRAPC, fill=FILL_YEL)
    cell(wtb, r, 4, x[3], al=WRAPC); cell(wtb, r, 5, x[4]); cell(wtb, r, 10, x[5], al=WRAPC)
    for c_ in (6, 7, 8, 9): cell(wtb, r, c_, None)
    wtb.merge_cells(start_row=r, start_column=5, end_row=r, end_column=9)
    wtb.row_dimensions[r].height = est_h([(x[1], 28), (x[4], 40)])
def _f(e): return re.sub(r"\{(TI-\d+)\}", lambda m: TI[m.group(1)], e)
r += 2; sec(wtb, r, "B. Reaction chains (ms)", 18); r += 1
hdr(wtb, r, ["ID", "Reaction", "Timing starts at", "Ends at"] + TT.COLS + ["Total", "Limit", "Limit source", "Margin", "Result", "Requirements", "Note"], h=40)
B0 = r + 1
for x in TT.ROWS:
    r += 1
    _check_refs(x[7], x[0])
    els = ["=" + _f(e) for e in x[4]]
    vals = [x[0], x[1], x[2], x[3]] + els + [f"=SUM(E{r}:K{r})", "=" + _f(x[5]), x[6], f"=M{r}-L{r}", f'=IF(O{r}<0,"OVER",IF(O{r}<0.2*M{r},"OK (tight)","OK"))', x[7], x[8]]
    for j_, v in enumerate(vals, 1):
        c = cell(wtb, r, j_, v, font=F_BOLD if j_ in (1, 12, 16) else F_BASE, al=WRAPC if 5 <= j_ <= 13 or j_ in (1, 15, 16) else WRAP)
        if 5 <= j_ <= 13 or j_ == 15: wtb.cell(row=r, column=j_).number_format = "0.0"
    wtb.row_dimensions[r].height = est_h([(x[1], 28), (x[2], 15), (x[3], 14), (x[6], 22), (x[8], 34)])
B1 = r
wtb.conditional_formatting.add(f"P{B0}:P{B1}", FormulaRule(formula=[f'P{B0}="OK"'], fill=DXF(GRN)))
wtb.conditional_formatting.add(f"P{B0}:P{B1}", FormulaRule(formula=[f'P{B0}="OK (tight)"'], fill=DXF(AMB)))
wtb.conditional_formatting.add(f"P{B0}:P{B1}", FormulaRule(formula=[f'P{B0}="OVER"'], fill=DXF(RED)))
note(wtb, B1 + 2, "Limits use the stricter value where Draft V2 is inconsistent (TBC-49). Chains assume the element times in part A (TBC-50); confirm them from the power-module, relay and supply datasheets.")
wtb.freeze_panes = "C6"
setup(wtb, DOC, REV, a3=True)
N_TB = len(TT.ROWS)

# ---------------------------------------------------------------- Transitions
wtr = wb.create_sheet("Transitions")
WTR = [7, 12, 12, 46, 46, 13, 20, 10]
widths(wtr, WTR); title(wtr, "3.C State transitions: trigger, guard, action and maximum latency", DOC, REV)
note(wtr, 4, "Latency = from the trigger (frame received, timer expired, fault detected) to the new state's values on the bus or the output reaction. Check = the first cited requirement exists in SyRS (formula).")
hdr(wtr, 5, ["ID", "From", "To", "Trigger / guard", "Actions on the transition", "Max latency", "Requirements", "Check"])
for i, t_ in enumerate(TB.TRANS):
    r = R0 + i
    _check_refs(t_[6], t_[0])
    vals = list(t_) + [f'=IF(COUNTIF({SYSID},"{_first(t_[6])}")>0,"OK","MISSING")']
    for j, v in enumerate(vals, 1): cell(wtr, r, j, v, font=F_BOLD if j == 1 else F_BASE, al=WRAPC if j in (1, 2, 3, 6, 8) else WRAP)
    wtr.row_dimensions[r].height = est_h(zip(vals, WTR))
LTR = R0 + len(TB.TRANS) - 1
OKRED(wtr, f"H{R0}:H{LTR}", f"H{R0}")
wtr.freeze_panes = "B6"; wtr.auto_filter.ref = f"A5:H{LTR}"
setup(wtr, DOC, REV, land=True, rows="5:5")

# ---------------------------------------------------------------- Error codes (built before Protection: Protection checks against it)
codes = []
for p_ in TB.PROT:
    if p_[17] != "—" and p_[17] not in codes: codes.append(p_[17])
assert all(c in TB.ERRTXT for c in codes), [c for c in codes if c not in TB.ERRTXT]
GRP = {"1": "1 supply", "2": "2 output", "3": "3 scooter / CAN", "4": "4 temperature", "5": "5 internal"}
wec = wb.create_sheet("Error_Codes")
WEC = [8, 9, 30, 30, 44, 18, 16, 20, 9, 9]
widths(wec, WEC); title(wec, "3.E Error, warning and information codes shown to the user (app, status light, OCPP)", DOC, REV)
note(wec, 4, "E = error (charging stopped), W = warning (charging continues, derated), I = information. Texts are the English app texts (Hindi per TBC-24). # rows = Protection rows using the code (formula).")
hdr(wec, 5, ["Code", "Kind", "Fault (Protection sheet)", "App text", "User action", "Status light", "Recovery", "OCPP error code", "# rows", "Check"])
codes.sort(key=lambda c: (c[1], c))
LEC = R0 + len(codes) - 1
for i, c in enumerate(codes):
    r = R0 + i
    p_ = next(x for x in TB.PROT if x[17] == c)
    kind = {"E": "Error", "W": "Warning", "I": "Info"}[c[0]]
    light = "Shutdown" if p_[12].startswith("SHUTDOWN") else ("Fault: blink group " + GRP[c[1]] if c[0] == "E" else ("Derated / normal" if c[0] == "W" else "State light"))
    vals = [c, kind, p_[2], TB.ERRTXT[c][0], TB.ERRTXT[c][1], light, p_[12], p_[16], f"=COUNTIF(Protection!$R${R0}:$R${R0 + len(TB.PROT) - 1},A{r})", f'=IF(I{r}>0,"OK","UNUSED")']
    for j, v in enumerate(vals, 1): cell(wec, r, j, v, font=F_BOLD if j == 1 else F_BASE, al=WRAPC if j in (1, 2, 9, 10) else WRAP)
    wec.row_dimensions[r].height = est_h(zip(vals, WEC))
OKRED(wec, f"J{R0}:J{LEC}", f"J{R0}")
wec.freeze_panes = "B6"; wec.auto_filter.ref = f"A5:J{LEC}"
setup(wec, DOC, REV, land=True, rows="5:5")

# ---------------------------------------------------------------- Protection
wpr = wb.create_sheet("Protection")
WPR = [6, 6, 20, 24, 18, 22, 14, 9, 14, 13, 13, 26, 15, 16, 30, 23, 18, 7, 20, 8]
widths(wpr, WPR); title(wpr, "3.D Protection and fault table: thresholds, timing, reaction, recovery and CAN flags (part of SYS-FLT-002)", DOC, REV)
note(wpr, 4, "Flow F# = fault number in the V900 charging-flow fault list. Reaction classes per Draft V2 6.4.10 (Tables 1 and 2). Recovery: Auto, E3 (back to B4, max 3 per session) or SHUTDOWN (restart / service) - split TBC-47. Check = code has a user text.")
hdr(wpr, 5, TB.PROT_HDR + ["Check"], h=30)
LPR = R0 + len(TB.PROT) - 1
for i, p_ in enumerate(TB.PROT):
    r = R0 + i
    _check_refs(p_[18], p_[0])
    vals = list(p_) + [f'=IF(R{r}="—","n/a",IF(COUNTIF(Error_Codes!$A${R0}:$A${LEC},R{r})>0,"OK","NO TEXT"))']
    for j, v in enumerate(vals, 1): cell(wpr, r, j, v, font=F_BOLD if j == 1 else F_BASE, al=WRAPC if j in (1, 2, 8, 18, 20) else WRAP)
    wpr.row_dimensions[r].height = est_h(zip(vals, WPR))
wpr.conditional_formatting.add(f"K{R0}:K{LPR}", FormulaRule(formula=[f'ISNUMBER(SEARCH("Emergency",K{R0}))'], fill=DXF(RED)))
wpr.conditional_formatting.add(f"K{R0}:K{LPR}", FormulaRule(formula=[f'ISNUMBER(SEARCH("Derate",K{R0}))'], fill=DXF(AMB)))
wpr.conditional_formatting.add(f"M{R0}:M{LPR}", FormulaRule(formula=[f'ISNUMBER(SEARCH("SHUTDOWN",M{R0}))'], fill=DXF(RED)))
wpr.conditional_formatting.add(f"T{R0}:T{LPR}", FormulaRule(formula=[f'T{R0}="OK"'], fill=DXF(GRN)))
wpr.conditional_formatting.add(f"T{R0}:T{LPR}", FormulaRule(formula=[f'T{R0}="NO TEXT"'], fill=DXF(RED)))
wpr.freeze_panes = "D6"; wpr.auto_filter.ref = f"A5:T{LPR}"
setup(wpr, DOC, REV, a3=True, rows="5:5")

# ---------------------------------------------------------------- State requirements, two-column form (3.L)
import revc_statereq as SRQ
from openpyxl.cell.rich_text import CellRichText as _CRT, TextBlock as _TB
from openpyxl.cell.text import InlineFont as _IF
wsr = wb.create_sheet("State_Requirements")
WSR = [41, 143]
widths(wsr, WSR); title(wsr, "3.L State requirements: entry and action requirements for every system state", DOC, REV)
note(wsr, 4, "The customer's reworked state requirements (9 Dec 2026) as one complete sentence per row, each starting 'The System shall', then the action, then the condition (when, while, until, on entering), with Fault Management and SHUTDOWN as states. Every transition is written once in the source state (exit) and once in the target state (entry) with the same condition, and each state with more than one exit has a priority row, so the System is in exactly one state (checked when the workbook is built). The comment on each Summary cell gives the customer's wording and the reason for any change. Values from the Parameters sheet (PAR-nnn). Every condition with a CAN signal is written as CAN ID, signal and value. Changes C-26 to C-34.")
wsr.merge_cells("A4:B4"); wsr["A4"].alignment = Alignment(wrap_text=True, vertical="top"); wsr.row_dimensions[4].height = 40
SR_H = 6
hdr(wsr, SR_H, ["System State (Entry / Action)", "Summary"], h=24)
import revc_custsent as CUSTS
from openpyxl.comments import Comment as _CMT
SR_ROWS = CUSTS.rows()
_ex, _en = CUSTS.transitions(); assert _ex == _en, ('one-sided transitions', sorted(_ex ^ _en))
assert all(r[1][0][1].count('shall') == 1 for r in SR_ROWS), 'State_Requirements row without exactly one shall'
assert all(r[1][0][1].startswith('The System shall ') for r in SR_ROWS), 'State_Requirements row not starting with The System shall'
_SIGV = set()
import revc_canmatrix as _CANM0
for _m in _CANM0.CANSPEC.MESSAGES:
    for _s in _m['signals']: _SIGV.add(_s['name']); _SIGV |= set((_s.get('values') or {}).values())
if _SIGV:
    _bad = {w for r in SR_ROWS for w in re.findall(r"\b[A-Za-z]+(?:_[A-Za-z0-9]+)+\b", r[1][0][1])} - _SIGV - {'Fault_Management', 'CAN_Matrix', 'LED_color', 'LED_Pattern', 'LED_Rate'}
    assert not _bad, ('State_Requirements names not in the DBC', sorted(_bad))
_ifb = _IF(rFont=F_BASE.name, sz=10, b=True); _ifn = _IF(rFont=F_BASE.name, sz=10)
FILL_SA = PatternFill("solid", fgColor="F2F2F2")
_prev, _band = None, False
for i, (lab, lines, st_, _orig) in enumerate(SR_ROWS):
    r = SR_H + 1 + i
    plain = "\n".join((a or "") + b for a, b in lines)
    _check_refs(plain, lab)
    if st_ != _prev: _band = not _band; _prev = st_
    runs = []
    for k, (a, b) in enumerate(lines):
        if a: runs.append(_TB(_ifb, a))
        runs.append(_TB(_ifn, b + ("\n" if k < len(lines) - 1 else "")))
    c1 = cell(wsr, r, 1, lab, font=F_BOLD, al=WRAP)
    c2 = cell(wsr, r, 2, "", font=F_BASE, al=WRAP); c2.value = _CRT(runs)
    if _band: c1.fill = FILL_SA
    _cm = _CMT(_orig, "SyRS"); _cm.width = 420; _cm.height = 160; c2.comment = _cm
    wsr.row_dimensions[r].height = est_h([(lab, WSR[0]), (plain, WSR[1] * 0.88)])
SR_LAST = SR_H + len(SR_ROWS)
wsr.freeze_panes = f"A{SR_H + 1}"; wsr.auto_filter.ref = f"A{SR_H}:B{SR_LAST}"
setup(wsr, DOC, REV, a3=False, rows=f"{SR_H}:{SR_H}")
N_SR = len(SR_ROWS)

# ---------------------------------------------------------------- CAN matrix (3.K), customer format
import os
import revc_canmatrix as CANM
from openpyxl.styles import PatternFill
wcm = wb.create_sheet("CAN_Matrix")
WCM = [14, 8, 9, 24, 34, 9, 9, 78, 30, 34]
widths(wcm, WCM); title(wcm, "3.K CAN matrix: one requirement per CAN signal, charger view (TX = the charger sends, RX = the charger receives)", DOC, REV)
note(wcm, 4, "Columns A–H in the customer CAN-matrix format; I–J trace each row to its SyRS parent requirements and to the States-sheet rules that set or read the signal. Signal names, scaling and value names as in DBC "
             "LECCS_IS17017-31_V2_V900.dbc (SYS-COM-011). Bus: 500 kbit/s, 11-bit IDs, DLC 8, Intel byte order (SYS-COM-001, SYS-COM-011). 'Not used' = AC-only frame (504H, 50BH): the DC-only V900 ignores 504H and never sends 50BH.")
CM_H = 6
hdr(wcm, CM_H, ["Requirement ID", "CAN ID", "Message Type", "Messages", "Signals/Node", "Scope", "Cycle (ms)", "State", "Parent requirement (SyRS)", "Used in (States sheet)"], h=32)
_dbc = None
for _p in (os.path.join(os.path.dirname(os.path.abspath(CANM.__file__)), "..", "..", "04_CAN", "LECCS_IS17017-31_V2_V900.dbc"),
           "/home/claude/t7d/v900/can/dist/V900_LECCS_CANoe/dbc/LECCS_IS17017-31_V2_V900.dbc"):
    if os.path.exists(_p): _dbc = open(_p, encoding="utf-8", errors="replace").read(); break
assert _dbc, "DBC not found"
CM_ROWS = CANM.rows()
FILL_TX = PatternFill("solid", fgColor="EAF1FB"); FILL_RX = PatternFill("solid", fgColor="F2F2F2"); FILL_NU = PatternFill("solid", fgColor="FBE5D6")
_prev = None; _band = False
for i, x in enumerate(CM_ROWS):
    r = CM_H + 1 + i
    assert re.search(r"^ SG_ " + re.escape(x["sig"]) + r" ", _dbc, re.M), x["sig"]
    assert re.search(r"^BO_ %d " % int(x["canid"], 16), _dbc, re.M), x["canid"]
    _check_refs(x["parent"], x["rid"]); _check_refs(x["state"], x["rid"])
    if x["canid"] != _prev: _band = not _band; _prev = x["canid"]
    used = CANM.used_in(SC.ROWS, x["m"], x["sig"])
    vals = [x["rid"], x["canid"], x["mtype"], x["msg"], x["sig"], x["scope"], x["cycle"], x["state"], x["parent"], used]
    fill = FILL_NU if x["scope"] != "SW" else (FILL_TX if x["mtype"] == "TX" else FILL_RX) if _band else None
    for j, v in enumerate(vals, 1):
        c_ = cell(wcm, r, j, v, font=F_BOLD if j == 5 else F_BASE, al=WRAPC if j in (1, 2, 3, 6, 7) else WRAP)
        if fill is not None and j <= 7: c_.fill = fill
    wcm.row_dimensions[r].height = est_h(zip(vals, [w * 0.95 for w in WCM]))
CM_LAST = CM_H + len(CM_ROWS)
r = CM_LAST + 2; sec(wcm, r, "Summary", 10); r += 1
for lab, f_ in [("Signals the charger transmits (TX)", f'=COUNTIFS(C{CM_H + 1}:C{CM_LAST},"TX",F{CM_H + 1}:F{CM_LAST},"SW")'),
                ("Signals the charger receives (RX)", f'=COUNTIFS(C{CM_H + 1}:C{CM_LAST},"RX",F{CM_H + 1}:F{CM_LAST},"SW")'),
                ("Signals in AC-only frames, not used (504H, 50BH)", f'=COUNTIF(F{CM_H + 1}:F{CM_LAST},"Not used")'),
                ("Messages listed", f'=SUMPRODUCT(1/COUNTIF(B{CM_H + 1}:B{CM_LAST},B{CM_H + 1}:B{CM_LAST}))')]:
    cell(wcm, r, 4, lab, font=F_BOLD); cell(wcm, r, 5, f_, al=WRAPC); r += 1
wcm.freeze_panes = f"F{CM_H + 1}"; wcm.auto_filter.ref = f"A{CM_H}:J{CM_LAST}"
setup(wcm, DOC, REV, a3=True, rows=f"{CM_H}:{CM_H}")
N_CM = len(CM_ROWS)

# ---------------------------------------------------------------- Fault management (3.J)
import revc_faults as FMD
wfm = wb.create_sheet("Fault_Management")
#        A   B   C   D   E   F   G   H   I   J   K   L   M   N   O  P  Q   R
WFM = [17, 30, 11, 24, 34, 34, 15, 36, 12, 32, 34, 34, 26, 20, 7, 7, 11, 14]
widths(wfm, WFM); title(wfm, "3.J Fault management: requirement, CAN signal, category, trigger and recovery of every fault, the state after it clears, and which faults are auto-recoverable (SYS-FLT-001…012)", DOC, REV)
note(wfm, 4, "Section 2 lists every Protection row. Columns A–F: requirement ID, CAN signal (fault flags the charger sends while the fault is active; every error or emergency shutdown also sets 508H ev_supply_equipment_stop_control = 1, FLT-003), "
             "category, fault name, trigger condition, recovery condition. Columns G–N give the recovery class, the state after it clears and how the fault is entered and monitored ('no output on' = INIT, A, SLEEP, UNAV, B1–B4, PAUSE, E1; "
             "'output on' = D1–D4; rule IDs from the States sheet). Recovery: green = clears by itself, amber = clears by itself with a limit, re-plug or start block, red = non-recoverable. Check = row still matches the Protection sheet.")
_RULE = re.compile(r"\b(?:AC|EC)-[A-Z0-9]+-\d{2}\b")
_IDS = {x[0] for x in SC.ROWS}
def _rules_ok(t, where):
    for m in _RULE.findall(t or ""): assert m in _IDS, (where, m)
def _mrow(ws, r, spans, vals, font=F_BASE, fill=None, al=WRAP):
    hmax = 12.0
    for (c0, c1), v in zip(spans, vals):
        for c in range(c0, c1 + 1):
            x = ws.cell(row=r, column=c); x.border = BORDER
            if fill: x.fill = fill
        x = ws.cell(row=r, column=c0, value=v); x.font = font; x.alignment = al
        if c1 > c0: ws.merge_cells(start_row=r, start_column=c0, end_row=r, end_column=c1)
        hmax = max(hmax, est_h([(v, sum(WFM[c0 - 1:c1]) * 0.8)]))
    ws.row_dimensions[r].height = hmax
r = 6; sec(wfm, r, "1. Recovery classes: which faults clear by themselves and which do not", 17); r += 1
CSP = [(1, 1), (2, 3), (4, 4), (5, 5), (6, 7), (8, 10), (11, 12), (13, 14), (15, 17)]
_mrow(wfm, r, CSP, ["#", "Recovery class", "# faults", "Faults (codes)", "What happens", "While the fault is active", "State after it clears", "Limit / escalation", "Status"], font=F_HDR, fill=FILL_HDR, al=CENTER); r += 1
FM_C0 = r; FM_N = len(FMD.CLASSES)
FM0 = FM_C0 + FM_N + 3; FM1 = FM0 + len(TB.PROT) - 1
assert FM0 == FMD.FM0, (FM0, FMD.FM0)
for i, (cl, what, act, after, lim) in enumerate(FMD.CLASSES):
    codes_ = ", ".join((p_[17] if p_[17] != "—" else p_[0]) for p_ in TB.PROT if FMD.FM[p_[0]][0] == cl)
    for t in (what, act, after, lim): _rules_ok(t, cl); _check_refs(t, cl)
    _mrow(wfm, r, CSP, [i + 1, cl, f'=COUNTIF($G${FM0}:$G${FM1},B{r})', codes_, what, act, after, lim, f'=IF(D{r}>0,"OK","UNUSED")'], al=WRAP)
    wfm.cell(row=r, column=2).font = F_BOLD
    for c_ in (1, 4, 15): wfm.cell(row=r, column=c_).alignment = WRAPC
    r += 1
r += 1; sec(wfm, r, "2. Every fault: requirement, CAN signal, trigger and recovery, then entering, monitoring and the state after it clears (one row per Protection row; filter column G for the recovery class)", 17); r += 1
assert r == FM0 - 1, (r, FM0)
hdr(wfm, r, ["Requirement ID", "CAN signal", "Category", "Fault name", "Trigger condition", "Recovery condition", "Recovery class", "State after it clears", "Reaction class",
             "Entering with no output on", "Entering with the output on (D1–D4)", "While the fault is active (monitoring)", "Limit / escalation", "Status light / app",
             "Prot. ID", "Code", "Check", "Protection recovery"], h=42)
for i, p_ in enumerate(TB.PROT):
    r = FM0 + i
    cl, idle, out, act, after, lim, light, xreq = FMD.FM[p_[0]]
    req = FMD.req_id(p_); rec = FMD.recovery_cond(p_)
    for t in (idle, out, act, after, lim, rec): _rules_ok(t, p_[0]); _check_refs(t, p_[0])
    _check_refs(req, p_[0])
    vals = [req, FMD.can_signal(p_), FMD.category(p_), FMD.fault_name(p_), FMD.trigger(p_), rec, cl, after, p_[10], idle, out, act, lim, light, p_[0], p_[17],
            f'=IF(AND(INDEX(Protection!$R${R0}:$R${LPR},MATCH(O{r},Protection!$A${R0}:$A${LPR},0))=P{r},INDEX(Protection!$K${R0}:$K${LPR},MATCH(O{r},Protection!$A${R0}:$A${LPR},0))=I{r},'
            f'INDEX(Protection!$M${R0}:$M${LPR},MATCH(O{r},Protection!$A${R0}:$A${LPR},0))=R{r}),"OK","CHANGED IN PROTECTION")', p_[12]]
    for j, v in enumerate(vals, 1):
        cell(wfm, r, j, v, font=F_BOLD if j in (4, 7) else F_BASE, al=WRAPC if j in (3, 15, 16, 17) else WRAP)
    wfm.row_dimensions[r].height = est_h(zip(vals[:16], [w * 0.82 for w in WFM]))
wfm.column_dimensions["R"].hidden = True
for rng in (f"G{FM0}:G{FM1}", f"B{FM_C0}:B{FM_C0 + FM_N - 1}"):
    f0 = rng.split(":")[0]
    wfm.conditional_formatting.add(rng, FormulaRule(formula=[f'ISNUMBER(SEARCH("Non-recoverable",{f0}))'], fill=DXF(RED)))
    wfm.conditional_formatting.add(rng, FormulaRule(formula=[f'OR({f0}="Auto-recoverable",{f0}="Derating only (auto)",{f0}="Restart at power-up (auto)")'], fill=DXF(GRN)))
    wfm.conditional_formatting.add(rng, FormulaRule(formula=[f'OR(ISNUMBER(SEARCH("escalates",{f0})),ISNUMBER(SEARCH("PAUSE",{f0})),ISNUMBER(SEARCH("re-plug",{f0})),ISNUMBER(SEARCH("blocked",{f0})))'], fill=DXF(AMB)))
OKRED(wfm, f"Q{FM0}:Q{FM1}", f"Q{FM0}")
OKRED(wfm, f"O{FM_C0}:O{FM_C0 + FM_N - 1}", f"O{FM_C0}")
r = FM1 + 2; sec(wfm, r, "3. Fault reaction by state: what each class of fault does in every state (rule IDs from the States sheet)", 17); r += 1
SSP = [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14)]
_mrow(wfm, r, SSP, ["State"] + FMD.STATE_COLS, font=F_HDR, fill=FILL_HDR, al=CENTER); r += 1
for row in FMD.BY_STATE:
    for t in row[1:]: _rules_ok(t, row[0])
    _mrow(wfm, r, SSP, list(row)); wfm.cell(row=r, column=1).font = F_BOLD; r += 1
r += 1; sec(wfm, r, "4. Open points found while building this sheet", 17); r += 1
OSP = [(1, 1), (2, 3), (4, 4), (5, 8), (9, 12)]
_mrow(wfm, r, OSP, ["ID", "Topic", "Status", "Point", "Proposal"], font=F_HDR, fill=FILL_HDR, al=CENTER); r += 1
for oid, topic, point, prop, status in FMD.OPEN:
    for t in (point, prop): _rules_ok(t, oid); _check_refs(t, oid)
    _mrow(wfm, r, OSP, [oid, topic, status, point, prop]); wfm.cell(row=r, column=1).font = F_BOLD; wfm.cell(row=r, column=2).font = F_BOLD; r += 1
wfm.freeze_panes = "E4"; wfm.auto_filter.ref = f"A{FM0 - 1}:Q{FM1}"
setup(wfm, DOC, REV, a3=True, rows=f"{FM0 - 1}:{FM0 - 1}")
N_FM = len(TB.PROT)

# ---------------------------------------------------------------- Parameters
wpa = wb.create_sheet("Parameters")
WPA = [9, 12, 46, 22, 9, 11, 26, 13, 24, 9, 10]
widths(wpa, WPA); title(wpa, "3.F Parameter register: every timer, threshold and limit in one place", DOC, REV)
note(wpa, 4, "Values are those of the cited requirements and tables; a change here needs a change request against them. TBC status is looked up from the TBC sheet (formula).")
hdr(wpa, 5, ["ID", "Group", "Parameter", "Value", "Unit", "Tolerance", "Source", "Set by", "Requirement / table", "TBC", "TBC status"])
LPA = R0 + len(TB.P) - 1
for i, p_ in enumerate(TB.P):
    r = R0 + i
    _check_refs(p_[8], p_[0])
    vals = list(p_) + [f'=IF(J{r}="","",IFERROR(INDEX(TBC!$H${R0}:$H${LTBC},MATCH(J{r},TBC!$A${R0}:$A${LTBC},0)),"NOT FOUND"))']
    vals = [blank(v) if k != 3 else v for k, v in enumerate(vals)]
    for j, v in enumerate(vals, 1): cell(wpa, r, j, v, font=F_BOLD if j == 1 else F_BASE, al=WRAPC if j in (1, 4, 5, 6, 10, 11) else WRAP)
    wpa.row_dimensions[r].height = est_h(zip(vals, WPA))
wpa.conditional_formatting.add(f"K{R0}:K{LPA}", FormulaRule(formula=[f'K{R0}="Open"'], fill=DXF(AMB)))
wpa.conditional_formatting.add(f"K{R0}:K{LPA}", FormulaRule(formula=[f'K{R0}="NOT FOUND"'], fill=DXF(RED)))
wpa.freeze_panes = "D6"; wpa.auto_filter.ref = f"A5:K{LPA}"
setup(wpa, DOC, REV, land=True, rows="5:5")

# ---------------------------------------------------------------- HMI
whm = wb.create_sheet("HMI")
WHM = [20, 12, 38, 16, 26, 36]
widths(whm, WHM); title(whm, "3.G Status light, button and app status (part of SYS-HMI-001, scheme TBC-36)", DOC, REV)
r = 5; sec(whm, r, "Status ring indications", 6); r += 1
r = table(whm, r, ["Indication", "Colour", "Pattern", "Timing", "States", "App status text"], TB.HMI, WHM, bold_first=True) + 2
sec(whm, r, "Button", 6); r += 1
r = table(whm, r, ["Action", "Function", "", "", "", ""], [(a, b, None, None, None, None) for a, b in TB.BUTTON], WHM, bold_first=True)
for k in range(len(TB.BUTTON) + 1): whm.merge_cells(start_row=r - len(TB.BUTTON) + k, start_column=2, end_row=r - len(TB.BUTTON) + k, end_column=6)
note(whm, r + 2, "Fault blink groups follow the first digit of the code (Error_Codes sheet). Every indication must be distinguishable at 3 m in ≥ 500 lx (SYS-HMI-002).")
setup(whm, DOC, REV, land=True)
N_STA, N_TRA, N_PRO, N_PAR, N_ERR = len(TB.STATES), len(TB.TRANS), len(TB.PROT), len(TB.P), len(codes)
