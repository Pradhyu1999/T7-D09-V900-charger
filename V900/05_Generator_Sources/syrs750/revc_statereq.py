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
NR_VIA = {"SLEEP": "wakes to A first (AC-SLEEP-02), then SHUTDOWN (AC-A-07)", "D2": "D4, then SHUTDOWN (AC-D2-06, AC-D4-08)"}

def _clean(t):
    t = t.strip().rstrip(".")
    return t[:1].lower() + t[1:] if t[:2] not in ("EV", "VI", "V_", "I_", "OC") and not re.match(r"^[0-9A-Z]{2,}", t[:3]) else t

def _tm(t):
    t = (t or "").strip()
    return "" if t in ("", "—") else f" ({t})"

def build(state):
    rows = [r for r in S.ROWS if r[1] == state]
    st = next(s for s in TB.STATES if s["st"] == state)
    ec = [r for r in rows if r[0].startswith("EC-")]
    ac = [r for r in rows if r[0].startswith("AC-")]
    cls = lambda r: S.CLS.get(r[0], "")
    used = []
    out = [f"PRE-CONDITION: the EVSE shall enter {state} when"]
    for r in ec:
        out.append(f"• from {r[3]}: {_clean(r[4])} [{r[0]}]"); used.append(r[0])
    out.append(f"ACTION on entry: the EVSE shall")
    for r in ec:
        out.append(f"• {_clean(r[5])}{_tm(r[6])}" + (f" (when entered from {r[3]})" if len(ec) > 1 else ""))
    stay = [r for r in ac if r[7] == "Stay" and r[0] not in FAULT_STAY and cls(r) not in FAULT_CLASSES]
    if stay:
        out.append(f"ACTION while in {state}: the EVSE shall")
        for r in stay:
            c = r[4].strip()
            lead = "" if c.lower().startswith(("always in", "every")) else f"when {_clean(c)}: "
            out.append(f"• {lead}{_clean(r[5])}{_tm(r[6])} [{r[0]}]"); used.append(r[0])
    nxt = [r for r in ac if r[7] != "Stay" and cls(r) not in FAULT_CLASSES]
    if nxt:
        out.append("NEXT STATE: the EVSE shall go to")
        for r in nxt:
            out.append(f"• {r[7]} when {_clean(r[4])}{_tm(r[6])}: {_clean(r[5])} [{r[0]}]"); used.append(r[0])
    flt = [r for r in ac if r[0] in FAULT_STAY or cls(r) in FAULT_CLASSES]
    out.append("FAULTS: the EVSE shall")
    for r in flt:
        tgt = "stay in " + state if r[7] == "Stay" else "go to " + r[7]
        out.append(f"• {tgt} when {_clean(r[4])}{_tm(r[6])}: {_clean(r[5])} [{r[0]}]"); used.append(r[0])
    if state not in NR_ROW:
        out.append("• go to SHUTDOWN on a non-recoverable fault: " + (NR_VIA[state] if state in NR_VIA else "within 100 ms (FLT-011, EC-SHUTDOWN-01 'any state')"))
    assert sorted(used) == sorted(r[0] for r in rows), (state, set(r[0] for r in rows) ^ set(used))
    reqs = sorted({x for r in rows for x in re.findall(r"(?:SYS-)?[A-Z]{3}-\d{3}", r[8])}, key=lambda x: (x[:3], x))
    reqs = ["SYS-" + x if not x.startswith("SYS-") else x for x in reqs]
    tcs = sorted({x for r in rows for x in re.findall(r"TC-[A-Z]{3}-\d{2}", r[9])})
    return dict(state=state, name=f"{state}\n{st['name']}", text="\n".join(out), reqs=", ".join(dict.fromkeys(reqs)), tcs=", ".join(tcs),
                n=len(rows), hmi=st.get("hmi", ""), ocpp=st.get("ocpp", ""))

def all_states():
    return [build(s["st"]) for s in TB.STATES]
