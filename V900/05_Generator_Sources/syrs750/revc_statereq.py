# -*- coding: utf-8 -*-
"""State requirements in single-cell form (sheet State_Requirements of SE-SyRS-V900-001 Rev C).
One requirement per state: the state name in one column; pre-condition, actions, next states and, on the last lines, the faults
and the state each one leads to, all in one cell. Built from the States sheet rows (revc_states.ROWS) so the two cannot drift apart:
every entry condition and action condition of the state is cited once, by its ID in brackets."""
import re
import revc_states as S
import revc_tables as TB
import revc_faults as FMD

FAULT_CLASSES = {"Error fault", "Emergency fault", "Non-recoverable fault"}
# 'stay' rows that are about a fault, a fault block or a fault after-effect: listed under FAULTS, not under ACTION
FAULT_STAY = {"AC-A-04", "AC-B1-02", "AC-B1-03", "AC-B4-11", "AC-PAUSE-08", "AC-E1-04", "AC-E3-03", "AC-SHUTDOWN-02"}
NR_ROW = {"INIT", "A", "D1", "D3", "D4", "E3", "SHUTDOWN"}          # states with their own non-recoverable row
NR_VIA = {"SLEEP": "wakes to Standby first, then SHUTDOWN within 100 ms", "D2": "ramp-down in D4 first, then SHUTDOWN"}

import revc_canmatrix as CANM

# ------------------------------------------------------------------ CAN formatting: official CAN ID, then signal name, then value (and value name)
SIG_ID, SIG_VAL = {}, {}
for _m in CANM.CANSPEC.MESSAGES:
    for _s in _m["signals"]:
        SIG_ID.setdefault(_s["name"], _m["id"])           # first (EV frame for the two shared names; explicit IDs in the text win)
        if _s["values"] and (_s["length"] <= 3 or _s["name"] in ("ev_authentication_status",)): SIG_VAL.setdefault(_s["name"], _s["values"])
_SIGRE = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(sorted(map(re.escape, SIG_ID), key=len, reverse=True)) + r")(?![A-Za-z0-9_])")
_norm = lambda x: re.sub(r"[^a-z]", "", x.lower())

def canfmt(t):
    t = re.sub(r"\b([0-9A-F]{3})[Hh]\b", lambda m: "0x" + m.group(1), t)                         # 503H -> 0x503
    t = re.sub(r"(?<![A-Za-z0-9_])(\w+) back to (\d)", r"\1 = \2", t)
    t = re.sub(r"(?<![A-Za-z0-9_])(\w+) stays (\d)", r"\1 = \2 (kept)", t)
    t = re.sub(r"(?<![A-Za-z0-9_])(\w+) → (\d)\b(?! A/s)", r"\1 = \2", t)
    def add_id(m):
        pre = t[max(0, m.start() - 14):m.start()]
        mid = f"0x{SIG_ID[m.group(1)]:03X}"
        return m.group(1) if re.search(r"0x[0-9A-F]{3} $", pre) or mid in pre else f"{mid} {m.group(1)}"
    t = _SIGRE.sub(add_id, t)
    def add_name(m):
        sig, v, rest = m.group(1), int(m.group(2)), t[m.end():m.end() + 24]
        names = SIG_VAL.get(sig)
        if not names or v not in names: return m.group(0)
        nm = names[v]
        if _norm(rest[:len(nm) + 3]).startswith(_norm(nm)) or rest.lstrip().startswith("("): return m.group(0)
        return f"{m.group(0)} ({nm})"
    t = re.sub(r"(?<=0x[0-9A-F]{3} )(\w+) = (\d+)\b(?![.\d])", add_name, t)
    return t

STATE_NAME = {"A": "Standby"}
def sname(x):
    return ", ".join(STATE_NAME.get(y.strip(), y.strip()) for y in x.split(","))

def words(t):
    """state names in running text: 'in A', 'to A', 'from A', '→ A' -> Standby"""
    return re.sub(r"\b(in|to|from|→) A\b(?! ?/)", r"\1 Standby", t)

TRIVIAL = {"readiness confirmed", "latch confirmed", "close the attempt", "start the d1 tests", "self-test", "reboot", "wait for the latch again"}
_CODE = re.compile(r"^[EWI]\d{3}$")

_REQ = r"(?:FLT|STM|COM|SES|CHG|PRT|DCO|CNX|SAF|INP|SWF|LOG|HMI|INT|MFG|PRD|FUN)-\d{3}"
def _norefs(t):
    t = re.sub(r"\bAs EC-[A-Z0-9]+-01\b", "As above", t)
    t = re.sub(r" \((?:AC|EC)-[A-Z0-9]+-\d{2}(?:\s*/\s*\d{2})*\)", "", t)
    t = t.replace("D1 then follows from AC-B4-01", "D1 then follows once permission is present").replace("the start follows from AC-B4-01 once", "the start follows once")
    t = re.sub(r" \(" + _REQ + r"(?:, " + _REQ + r")*\)", "", t)
    assert not re.search(r"(?:AC|EC)-[A-Z0-9]+-\d{2}", t), t
    return t

def _clean(t):
    t = _norefs(t.strip()).rstrip(".")
    parts = [p.strip() for p in t.split(";")]
    codes = [p for p in parts if _CODE.match(p)]
    parts = [p for p in parts if not _CODE.match(p)]
    t = "; ".join(parts) + (f" ({', '.join(codes)})" if codes else "")
    if t[:1].isupper() and not re.match(r"^(?:[0-9A-Z]{2,}|EV\b|V_|I_|OCPP|VIN|D\d|B\d|PAUSE|Charger_)", t): t = t[:1].lower() + t[1:]
    return words(canfmt(t))

def _tm(t):
    t = (t or "").strip()
    t = _norefs(t).replace(" (", " – ").replace(")", "")
    return "" if t in ("", "—") else f" ({canfmt(t)})"

def _act(t):
    c = _clean(t)
    return "" if c.lower() in TRIVIAL else f": {c}"

# ------------------------------------------------------------------ one requirement per row (split form)
VERBS = {"close", "keep", "start", "set", "hold", "transmit", "clear", "ignore", "restore", "block", "run", "load", "log", "reboot", "roll", "assemble", "notify",
         "wait", "abort", "regulate", "allow", "reduce", "re-check", "resume", "open", "discharge", "show", "stop", "ramp", "check:", "collect", "request"}
AS_OVR = {"EC-D4-02": "ev_supply_equipment_stop_control = 1; available_dc_output_current → 0; ramp ≥ 100 A/s; Charger_CtrlMode = 0x03 at end of charge"}
_ROW = {r[0]: r for r in S.ROWS}

def _expand(rid, a):
    if rid in AS_OVR: return AS_OVR[rid]
    m = re.match(r"As (EC-[A-Z0-9]+-\d{2})\s*;?\s*(.*)$", a.strip())
    if m:
        base = _ROW[m.group(1)][5].strip().rstrip(".")
        return base + ("; " + m.group(2) if m.group(2) else "")
    return a

def _verb(a):
    """the action as a verb phrase that follows 'shall'"""
    a = a.strip().rstrip(".")
    w = a.split(" ")[0].lower()
    if w in VERBS: return a
    if re.match(r"^(?:0x[0-9A-F]{3} |Charger_|[a-z_]+ = )", a): return "set " + a
    if re.match(r"^(?:error|normal|emergency) shutdown", a, re.I): return "perform an " + a if a[0].lower() in "e" else "perform a " + a
    return "apply: " + a

def _cond(c):
    return _clean(c)

def _timing(t):
    t = (t or "").strip()
    return "" if t in ("", "—") else f" Timing: {canfmt(_norefs(t))}."

def _join(xs):
    xs = [x.strip() for x in xs.split(",")]
    xs = [STATE_NAME.get(x, x) for x in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " or " + xs[-1]

def _sentence(head, act, tm):
    act = _verb(_clean(act)) if act and _clean(act).lower() not in TRIVIAL else ""
    s_ = head + (f" and {act}" if act else "") + "."
    return s_[0].upper() + s_[1:] + tm

def rows_for(state):
    rows = [r for r in S.ROWS if r[1] == state]
    st = next(s_ for s_ in TB.STATES if s_["st"] == state)
    nm = STATE_NAME.get(state, state)
    cls = lambda r: S.CLS.get(r[0], "")
    out = []
    def add(typ, frm, nxt, text, r=None, src=None, req=None, tc=None, tm=None):
        out.append(dict(state=state, type=typ, frm=frm, nxt=nxt, text=text, timing=(tm if tm is not None else (canfmt(_norefs(r[6])) if r and r[6] not in ("", "—") else "")),
                        src=src or (r[0] if r else ""), reqs=req if req is not None else (", ".join("SYS-" + x if not x.startswith("SYS-") else x for x in re.findall(r"(?:SYS-)?[A-Z]{3}-\d{3}", r[8])) if r else ""),
                        tc=tc if tc is not None else (", ".join(re.findall(r"TC-[A-Z]{3}-\d{2}", r[9])) if r else "")))
    for r in rows:
        if not r[0].startswith("EC-"): continue
        frm = r[3]
        if frm == "Power OFF": head = f"when {_cond(r[4])} (from power off), the System shall enter {nm}"
        elif frm == "Any state": head = f"when {_cond(r[4])} in any state, the System shall enter {nm}"
        else: head = f"when the System is in {_join(frm)} and {_cond(r[4])}, the System shall enter {nm}"
        add("Entry", sname(frm), nm, _sentence(head, _expand(r[0], r[5]), _timing(r[6])), r)
    for r in rows:
        if not r[0].startswith("AC-") or r[7] != "Stay" or r[0] in FAULT_STAY or cls(r) in FAULT_CLASSES: continue
        c = r[4].strip()
        head = f"while in {nm}, the System shall" if c.lower().startswith(("always in", "every")) else f"while in {nm}, when {_cond(c)}, the System shall"
        add("In state", nm, "Stay", head[0].upper() + head[1:] + " " + _verb(_clean(r[5])) + "." + _timing(r[6]), r)
    for r in rows:
        if not r[0].startswith("AC-") or r[7] == "Stay" or cls(r) in FAULT_CLASSES: continue
        head = f"while in {nm}, when {_cond(r[4])}, the System shall go to {STATE_NAME.get(r[7], r[7])}"
        add("Transition", nm, STATE_NAME.get(r[7], r[7]), _sentence(head, r[5], _timing(r[6])), r)
    for r in rows:
        if not (r[0].startswith("AC-") and (r[0] in FAULT_STAY or cls(r) in FAULT_CLASSES)): continue
        if r[7] == "Stay":
            act = _clean(r[5])
            act = re.sub(r";\s*wait$", "", act)
            tail = "" if r[0] in ("AC-E3-03", "AC-SHUTDOWN-02") else " and wait for the fault to clear as per Fault_Management"
            text = f"While in {nm}, when {_cond(r[4])}, the System shall stay in {nm}, {_verb(act)}{tail}." + _timing(r[6])
        else:
            text = _sentence(f"while in {nm}, when {_cond(r[4])}, the System shall go to {STATE_NAME.get(r[7], r[7])}", r[5], _timing(r[6]))
        add("Fault", nm, "Stay" if r[7] == "Stay" else STATE_NAME.get(r[7], r[7]), text, r)
    if state not in NR_ROW:
        if state == "D2":
            text, tm = f"While in {nm}, when a non-recoverable fault occurs, the System shall ramp down in D4 and then go to SHUTDOWN.", "≤ 100 ms after the output is off"
        elif state == "SLEEP":
            text, tm = f"While in {nm}, when a non-recoverable fault occurs, the System shall wake to Standby and then go to SHUTDOWN.", "≤ 100 ms"
        else:
            text, tm = f"While in {nm}, when a non-recoverable fault occurs, the System shall go to SHUTDOWN.", "≤ 100 ms"
        add("Fault", nm, "SHUTDOWN", text + f" Timing: {tm}.", src="FLT-011", req="SYS-FLT-010, SYS-FLT-011", tc="TC-STM-10", tm=tm)
    used = [x["src"] for x in out if x["src"] != "FLT-011"]
    assert sorted(used) == sorted(r[0] for r in rows), (state, set(r[0] for r in rows) ^ set(used))
    for x in out:
        assert not re.search(r"(?:AC|EC)-[A-Z0-9]+-\d{2}", x["text"]), x["text"]
        x["feature"] = f"System State : {nm}" + ("" if state == "A" else f" ({st['name']})")
    return out

def all_rows():
    res = []
    for s_ in TB.STATES:
        rs = rows_for(s_["st"])
        for k, x in enumerate(rs, 1):
            x["rid"] = f"SYS-STA-{s_['st']}-{k:02d}"
        res += rs
    return res

# ------------------------------------------------------------------ two-column form: System State (Entry / Action) | Summary
# Standby and B1 use the customer's wording (State_Requirements photos of 9 Dec 2026), only CAN-ID formatting and typos changed.
CUSTOMER = {
 "A": dict(
   entry=[("Input supply is present",
           "transmit 0x508, 0x509, 0x510, 0x50A every 100 ms and 0x584–0x587 every 1 s with the standby values (First frame ≤ 2 s after the powered on)"),
          ("from B1, B2, B2A, B3, B4, D4, fault management: no 0x500 received for 1.2 s or 0x500 ev_charging_stop_control = 1 (After_Transition)",
           "standby values in the next cycle; reset the session record and attempt counter (≤ 100 ms)"),
          ("from B1, B2, PAUSE: handshake not complete 6 s after the first 0x500, or 0x508 ev_incompatibility = 1",
           "0x508 charging_system_error = 1 (Error) for 2 s (when a value was incompatible), then the standby values; failed-attempt counter + 1; block the connection after the 3rd failed attempt"),
          ("from B2: authentication failed or 60 s timeout",
           "0x508 ev_authentication_status = 1 Failed for 2 s, then 0; block the connection (≤ 100 ms)"),
          ("from B3: no latch 5 s after Success",
           "0x508 charging_system_error = 1 (Error) for 2 s, then the standby values; failed-attempt counter + 1 (≤ 100 ms)"),
          ("from PAUSE: resume window expired", "close the paused session")],
   action=[("ACTION while in", "when 0x500 received but the connection is blocked (3 failed attempts or failed authentication): keep the standby values; no new attempt. The block is cleared when the EV is silent for 1.2 s or a power reset"),
           ("NEXT STATE", "B1 when valid 0x500 (DLC 8) received and the connection not blocked (≤ 100 ms)"),
           ("FAULTS", "stay in Standby when supply or temperature fault active and set 0x508 ev_supply_equipment_malfunction = 1 (Error) and the matching 0x50A bit; wait for the fault to clear as per Fault_Management")]),
 "B1": dict(
   entry=[("from Standby: first valid 500H", "start the 6 s handshake timer at the first 500H; collect 500H–503H, 505H, 580H–583H, 588H–58AH"),
          ("from B4: permission timeout (60 s), then 503H ev_connector_latch_status = 0", "request_to_unlock_latch back to 0; one more handshake allowed for this connection (≤ 100 ms)")],
   action=[("NEXT STATE", "B2 when no active fault, system temperature below the start threshold (80 °C) and no input supply fault (≤ 100 ms)"),
           ("NEXT STATE", "Standby when 6 s since the first 500H without compatibility (≤ 100 ms): charging_system_error = 1 for 2 s"),
           ("NEXT STATE", "Standby when 500H ev_charging_stop_control = 1, or No 500H received for 1.2 s (≤ 100 ms)"),
           ("FAULTS", "stay in B1 when temperature at or above the start threshold: set over_temperature = 1 and ev_supply_equipment_malfunction = 1; hold the 6 s handshake timer; re-check every 1 s"),
           ("FAULTS", "stay in B1 when supply fault active: keep the fault flags set; hold the 6 s handshake timer; wait for fault to clear as per Fault_Management"),
           ("FAULTS", "go to SHUTDOWN on a non-recoverable fault: within 100 ms")]),
}
_HEAD = {"ACTION while in": "ACTION while in {nm}: the System shall", "NEXT STATE": "NEXT STATE: the System shall go to", "FAULTS": "FAULTS: the System shall"}

def _label_lines(head, bullet):
    lab, rest = head.split(":", 1)
    return [(lab, ":" + rest), (None, "• " + bullet)]

def two_col_rows():
    out = []
    for st_ in TB.STATES:
        state = st_["st"]; nm = STATE_NAME.get(state, state)
        a_lab = f"System State : {nm}" if state == "A" else f"System State : {state} – {st_['name']}"
        if state in CUSTOMER:
            cu = CUSTOMER[state]
            for pre, act in cu["entry"]:
                pre = canfmt(pre); act = canfmt(act)
                pre_txt = pre if pre.startswith("from ") else pre
                out.append((a_lab + " (Entry)", _label_lines(f"PRE-CONDITION: the System shall enter {nm} when", pre_txt) + _label_lines("ACTION on entry: the System shall", act), state))
            for kind, txt in cu["action"]:
                out.append((a_lab + " (Action)", _label_lines(_HEAD[kind].format(nm=nm), canfmt(txt)), state))
            continue
        rows = [r for r in S.ROWS if r[1] == state]
        cls = lambda r: S.CLS.get(r[0], "")
        for r in rows:
            if r[0].startswith("EC-"):
                out.append((a_lab + " (Entry)", _label_lines(f"PRE-CONDITION: the System shall enter {nm} when", f"from {sname(r[3])}: {_clean(r[4])}")
                            + _label_lines("ACTION on entry: the System shall", f"{_clean(_expand(r[0], r[5]))}{_tm(r[6])}"), state))
        for r in rows:
            if r[0].startswith("AC-") and r[7] == "Stay" and r[0] not in FAULT_STAY and cls(r) not in FAULT_CLASSES:
                c = r[4].strip()
                lead = "" if c.lower().startswith(("always in", "every")) else f"when {_clean(c)}: "
                out.append((a_lab + " (Action)", _label_lines(f"ACTION while in {nm}: the System shall", f"{lead}{_clean(r[5])}{_tm(r[6])}"), state))
        for r in rows:
            if r[0].startswith("AC-") and r[7] != "Stay" and cls(r) not in FAULT_CLASSES:
                out.append((a_lab + " (Action)", _label_lines("NEXT STATE: the System shall go to", f"{sname(r[7])} when {_clean(r[4])}{_tm(r[6])}{_act(r[5])}"), state))
        for r in rows:
            if r[0].startswith("AC-") and (r[0] in FAULT_STAY or cls(r) in FAULT_CLASSES):
                tgt = "stay in " + nm if r[7] == "Stay" else "go to " + sname(r[7])
                tail = "; wait for the fault to clear as per Fault_Management" if r[7] == "Stay" and r[0] not in ("AC-E3-03", "AC-SHUTDOWN-02") else ""
                act = re.sub(r";\s*wait$", "", _act(r[5])) if tail else _act(r[5])
                out.append((a_lab + " (Action)", _label_lines("FAULTS: the System shall", f"{tgt} when {_clean(r[4])}{_tm(r[6])}{act}{tail}"), state))
        if state not in NR_ROW:
            out.append((a_lab + " (Action)", _label_lines("FAULTS: the System shall", "go to SHUTDOWN on a non-recoverable fault: " + (words(NR_VIA[state]) if state in NR_VIA else "within 100 ms")), state))
    for a, lines, _ in out:
        t = "".join(x or "" for l in lines for x in l)
        assert not re.search(r"(?:AC|EC)-[A-Z0-9]+-\d{2}", t), t
        assert not re.search(r"\b[0-9A-F]{3}H\b", t), t
    return out
