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

def build(state):
    rows = [r for r in S.ROWS if r[1] == state]
    st = next(s for s in TB.STATES if s["st"] == state)
    ec = [r for r in rows if r[0].startswith("EC-")]
    ac = [r for r in rows if r[0].startswith("AC-")]
    cls = lambda r: S.CLS.get(r[0], "")
    used, L = [], []                      # L: list of (bold label or None, text)
    L.append(("PRE-CONDITION", f": the EVSE shall enter {state} when"))
    for r in ec:
        L.append((None, f"• from {sname(r[3])}: {_clean(r[4])}")); used.append(r[0])
    L.append(("ACTION on entry", ": the EVSE shall"))
    for k, r in enumerate(ec):
        L.append((None, f"• {_clean(r[5])}{_tm(r[6])}" + (f" (when entered from {sname(r[3])})" if k > 0 else "")))
    stay = [r for r in ac if r[7] == "Stay" and r[0] not in FAULT_STAY and cls(r) not in FAULT_CLASSES]
    if stay:
        L.append((f"ACTION while in {state}", ": the EVSE shall"))
        for r in stay:
            c = r[4].strip()
            lead = "" if c.lower().startswith(("always in", "every")) else f"when {_clean(c)}: "
            L.append((None, f"• {lead}{_clean(r[5])}{_tm(r[6])}")); used.append(r[0])
    nxt = [r for r in ac if r[7] != "Stay" and cls(r) not in FAULT_CLASSES]
    if nxt:
        L.append(("NEXT STATE", ": the EVSE shall go to"))
        for r in nxt:
            L.append((None, f"• {sname(r[7])} when {_clean(r[4])}{_tm(r[6])}{_act(r[5])}")); used.append(r[0])
    flt = [r for r in ac if r[0] in FAULT_STAY or cls(r) in FAULT_CLASSES]
    L.append(("FAULTS", ": the EVSE shall"))
    for r in flt:
        tgt = "stay in " + state if r[7] == "Stay" else "go to " + sname(r[7])
        tail = "; wait for the fault to clear as per Fault_Management" if r[7] == "Stay" and r[0] not in ("AC-E3-03", "AC-SHUTDOWN-02") else ""
        act = re.sub(r";\s*wait$", "", _act(r[5])) if tail else _act(r[5])
        L.append((None, f"• {tgt} when {_clean(r[4])}{_tm(r[6])}{act}{tail}")); used.append(r[0])
    if state not in NR_ROW:
        L.append((None, "• go to SHUTDOWN on a non-recoverable fault: " + (words(NR_VIA[state]) if state in NR_VIA else "within 100 ms")))
    assert sorted(used) == sorted(r[0] for r in rows), (state, set(r[0] for r in rows) ^ set(used))
    text = "\n".join((a or "") + b for a, b in L)
    assert not re.search(r"(?:AC|EC)-[A-Z0-9]+-\d{2}", text), (state, text)
    reqs = sorted({x for r in rows for x in re.findall(r"(?:SYS-)?[A-Z]{3}-\d{3}", r[8])}, key=lambda x: (x[:3], x))
    reqs = ["SYS-" + x if not x.startswith("SYS-") else x for x in reqs]
    if state not in NR_ROW and state not in NR_VIA: reqs.append("SYS-FLT-011")
    tcs = sorted({x for r in rows for x in re.findall(r"TC-[A-Z]{3}-\d{2}", r[9])})
    nm = "Standby (idle, charger transmits first)" if state == "A" else st["name"]
    return dict(state=state, name=f"{state}\n{nm}", text=text, lines=L, rules=", ".join(r[0] for r in rows), reqs=", ".join(dict.fromkeys(reqs)), tcs=", ".join(tcs),
                n=len(rows), hmi=st.get("hmi", ""), ocpp=st.get("ocpp", ""))

def all_states():
    return [build(s["st"]) for s in TB.STATES]
