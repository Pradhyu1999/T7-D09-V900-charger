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
wst = wb.create_sheet("States")
STC = [("st", "State", 9), ("name", "Name", 16), ("alias", "Name in V900 drawing / CAN matrix", 17), ("entry", "Entry condition", 26), ("act", "EVSE actions", 42),
       ("out", "Output / power module", 22), ("s508", "508H se_param_1 values", 40), ("s509", "509H, 510H, 50AH values", 34), ("evfr", "Scooter frames", 18),
       ("hmi", "Status light (HMI sheet)", 13), ("exit", "Exit → next state", 34), ("tmo", "Time limit → action", 28), ("flt", "Faults", 28), ("ocpp", "OCPP status", 12),
       ("req", "Requirements", 16)]
widths(wst, [c[2] for c in STC]); title(wst, "3.A State requirements: one row per state (Draft V2 Annex EE states and V900 states)", DOC, REV)
note(wst, 4, "Each cell is part of the requirement SYS-CHG-008 (and the STM / SES requirements listed): the EVSE shall enter, act, transmit and leave each state exactly as stated. Signal names: LECCS repo DBC.")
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

# ---------------------------------------------------------------- Transitions
wtr = wb.create_sheet("Transitions")
WTR = [7, 12, 12, 46, 46, 13, 20, 10]
widths(wtr, WTR); title(wtr, "3.B State transitions: trigger, guard, action and maximum latency", DOC, REV)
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
widths(wec, WEC); title(wec, "3.D Error, warning and information codes shown to the user (app, status light, OCPP)", DOC, REV)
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
widths(wpr, WPR); title(wpr, "3.C Protection and fault table: thresholds, timing, reaction, recovery and CAN flags (part of SYS-FLT-002)", DOC, REV)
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

# ---------------------------------------------------------------- Parameters
wpa = wb.create_sheet("Parameters")
WPA = [9, 12, 46, 22, 9, 11, 26, 13, 24, 9, 10]
widths(wpa, WPA); title(wpa, "3.E Parameter register: every timer, threshold and limit in one place", DOC, REV)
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
widths(whm, WHM); title(whm, "3.F Status light, button and app status (part of SYS-HMI-001, scheme TBC-36)", DOC, REV)
r = 5; sec(whm, r, "Status ring indications", 6); r += 1
r = table(whm, r, ["Indication", "Colour", "Pattern", "Timing", "States", "App status text"], TB.HMI, WHM, bold_first=True) + 2
sec(whm, r, "Button", 6); r += 1
r = table(whm, r, ["Action", "Function", "", "", "", ""], [(a, b, None, None, None, None) for a, b in TB.BUTTON], WHM, bold_first=True)
for k in range(len(TB.BUTTON) + 1): whm.merge_cells(start_row=r - len(TB.BUTTON) + k, start_column=2, end_row=r - len(TB.BUTTON) + k, end_column=6)
note(whm, r + 2, "Fault blink groups follow the first digit of the code (Error_Codes sheet). Every indication must be distinguishable at 3 m in ≥ 500 lx (SYS-HMI-002).")
setup(whm, DOC, REV, land=True)
N_STA, N_TRA, N_PRO, N_PAR, N_ERR = len(TB.STATES), len(TB.TRANS), len(TB.PROT), len(TB.P), len(codes)
