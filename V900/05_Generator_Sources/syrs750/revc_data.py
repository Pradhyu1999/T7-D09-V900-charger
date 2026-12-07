# -*- coding: utf-8 -*-
"""Apply SE-SyRS-V900-001 Rev C (750 W) to the Rev B data modules in place.
Import this module before reqs / analysis / shared / tests are used: it imports them and edits their lists and dicts."""
import sys, re, copy
HERE = "/home/claude/t7d/v900/syrs750"
for p in ("/home/claude/t7d/v900/src/vv", "/home/claude/t7d/v900/src/sor", "/home/claude/t7d/v900", HERE):
    if p in sys.path: sys.path.remove(p)
    sys.path.insert(0, p)
sys.path.remove(HERE); sys.path.insert(0, HERE)      # our common.py (Public marking, 750 W subtitle) wins
import reqs, analysis as A, shared, tests
import revc_reqs as RQ, revc_tables as TB

KEYS = ("stmt", "param", "cond", "rat", "src", "pf", "unit")
def gsub(v):
    if not isinstance(v, str): return v
    for a, b in RQ.GSUBS: v = v.replace(a, b)
    return v

# ------------------------------------------------------------------ SYS: substitutions, edits, deletions, new
REVB = {q["id"]: copy.deepcopy(q) for q in reqs.SYS}
MOD2 = {
    "SYS-SAF-009": dict(pf="Standard Type 7 EV: never energised (it sees only the standby frames, or fails compatibility / authentication)."),
    "SYS-CHG-010": dict(rat="Draft V2 EE.3.2: 6 s handshake timeout frees the charger if the EV does not complete the compatibility check."),
    "SYS-CHG-011": dict(rat="The short-circuit test must not run until the scooter has latched and given permission (Draft V2 EE.3.3 a)."),
    "SYS-INP-002": dict(rat="Your charging flow derates below 205 V; the Idle state accepts up to < 265 V. 750 W needs about 4.0 A at 205 V, inside the 5 A socket limit."),
}
STATE_OF = {"SYS-COM-002": "All except INIT", "SYS-COM-006": "D1 – D4", "SYS-CHG-004": "B1 – B4", "SYS-CHG-005": "B4, D1", "SYS-CHG-010": "B1, B2",
            "SYS-CHG-011": "D1", "SYS-CHG-012": "D2", "SYS-CHG-013": "B2", "SYS-CNX-008": "B2A", "SYS-PRT-007": "D1", "SYS-PRT-009": "D1, D2",
            "SYS-PRT-012": "B3 – D3", "SYS-PRT-013": "D2 – D4", "SYS-CHG-018": "D2 – E1", "SYS-CHG-020": "E3", "SYS-CHG-022": "B1 – B4, E1, E3",
            "SYS-ISO-007": "D1", "SYS-ISO-008": "D3", "SYS-PRT-018": "D3", "SYS-CHG-014": "D3, D4", "SYS-CHG-015": "D3, D4", "SYS-CHG-016": "D3, D4",
            "SYS-CHG-017": "D4", "SYS-HMI-004": "D3", "SYS-DCO-021": "D3", "SYS-CHG-007": "D3", "SYS-FUN-004": "B2", "SYS-PRT-011": "D4, SHUTDOWN",
            "SYS-COM-004": "All except INIT", "SYS-COM-005": "All except INIT", "SYS-CHG-008": "All"}
for q in reqs.SYS:
    for k in KEYS: q[k] = gsub(q[k])
    m = dict(RQ.MOD.get(q["id"], {})); m.update(MOD2.get(q["id"], {}))
    tb = m.pop("tbc", None)
    q.update(m)
    q["tbc_ref"] = [x.strip() for x in tb.split(",") if x.strip()] if tb else []
    q["state"] = STATE_OF.get(q["id"], "")
for k in ("SYS-INP-003", "SYS-INP-004", "SYS-INP-005"):
    shared.PF_OVR.pop(k, None)
reqs.SYS[:] = [q for q in reqs.SYS if q["id"] not in RQ.DEL]
for q in RQ.NEW:
    q["tbc_ref"] = [x.strip() for x in q.pop("tbc").split(",") if x.strip()]
ORDER = ["FUN", "INP", "DCO", "ISO", "PRT", "FLT", "CHG", "STM", "SES", "COM", "INT", "CNX", "HMI", "MTR", "LOG", "MEC", "ENV", "EMC", "THM", "CBL",
         "SAF", "CYB", "SWF", "RAM", "MFG", "CER", "INS", "DOC", "PRD"]
allq = reqs.SYS + RQ.NEW
assert len({q["id"] for q in allq}) == len(allq), "duplicate requirement ID"
reqs.SYS[:] = sorted(allq, key=lambda q: (ORDER.index(q["id"][4:7]), q["id"]))
import revc_fix as FX
for q in reqs.SYS:
    if q["id"] in FX.STMT: q["stmt"] = FX.STMT[q["id"]]
    if not q["rat"] and q["id"] in FX.RAT: q["rat"] = FX.RAT[q["id"]]
for q in reqs.SYS:
    q.update(FX.FIELDS.get(q["id"], {}))
assert not [q["id"] for q in reqs.SYS if not q["rat"]], [q["id"] for q in reqs.SYS if not q["rat"]]
shared.CAT.update({"FLT": "Fault management", "STM": "States & transitions", "SES": "Session behaviour (pause / resume)", "INT": "Internal interface (power module)",
                   "LOG": "Logging & diagnostics", "MFG": "Manufacturing & traceability", "PRD": "Product level"})
NEW_IDS = {q["id"] for q in RQ.NEW}
def changed(q):
    if q["id"] in NEW_IDS: return "New"
    b = REVB[q["id"]]
    return "Modified" if any(str(b.get(k)) != str(q.get(k)) for k in ("stmt", "param", "mn", "nom", "mx", "unit", "cond", "rat", "src", "pf", "status", "method", "alloc", "tc")) else "Unchanged"
for q in reqs.SYS: q["chg"] = changed(q)

# ------------------------------------------------------------------ needs
reqs.NEEDS[:] = [(n[0], n[1], TB.NEEDS_MOD.get(n[0], n[2]), n[3]) for n in reqs.NEEDS] + [tuple(x) for x in TB.NEEDS_NEW]

# ------------------------------------------------------------------ SSR
for s in reqs.SSR:
    for k in ("stmt", "param", "cond", "rat", "unit"): s[k] = gsub(s.get(k))
    s.update(TB.SSR_MOD.get(s["id"], {}))
reqs.SSR.extend(TB.SSR_NEW)

# ------------------------------------------------------------------ tests (DV) and test cases
for t in tests.T:
    t["reqs"] = [r for r in t["reqs"] if r[4:] not in TB.DV_DROP.get(t["id"], [])]
    t["reqs"] += ["SYS-" + r for r in TB.DV_ADD.get(t["id"], []) if "SYS-" + r not in t["reqs"]]
    if t["id"] in TB.DV_ACC: t["acc"] = TB.DV_ACC[t["id"]]
    t["acc"] = gsub(t["acc"]); t["std"] = gsub(t["std"])
ph_q = {"E": 1, "D": 1, "P": 1}
for (i, name, ph, tc, std, acc, owner, rs) in TB.DV_NEW:
    tests.T.append(dict(id=i, name=name, ph=ph, tc=tc, std=std, acc=acc, q=tuple(ph_q[p] if p in ph else 0 for p in "EDP"), lab="Internal", days=(1, 1, 0),
                        reqs=["SYS-" + r for r in rs], owner=owner, sched=[]))
tc_fix = {"TC-INT-01": (6, "100 % sessions with listed scooters; IR-01 met; standard EV never energised (standby frames only)"),
          "TC-CHG-02": (5, "All transitions and timeouts in the SyRS States and Transitions sheets")}
for k, t in enumerate(A.TCS):
    t = [gsub(v) for v in t]
    if t[0] in tc_fix: t[tc_fix[t[0]][0]] = tc_fix[t[0]][1]
    A.TCS[k] = tuple(t) if isinstance(A.TCS[k], tuple) else t
A.TCS.extend(TB.TCS_NEW)

# ------------------------------------------------------------------ TBC register: rebuild "Affects" from the requirement TBC refs
SYS_IDS = {q["id"] for q in reqs.SYS}; SSR_IDS = {"SSR-" + s["id"] for s in reqs.SSR}
def refs(text):
    out = []
    for part in re.split(r"[;,]", text or ""):
        m = re.match(r"\s*(SSR-)?([A-Z]{3,4})-(\d{3})(?:\s*(?:…|\.\.\.)\s*(\d{3})|((?:/\d{3})*))", part)
        if not m: continue
        pre = "SSR-" if m.group(1) else "SYS-"
        nums = [f"{n:03d}" for n in range(int(m.group(3)), int(m.group(4)) + 1)] if m.group(4) else [m.group(3)] + [n for n in (m.group(5) or "").split("/") if n]
        out += [f"{pre}{m.group(2)}-{n}" for n in nums]
    return out
TBC_EXTRA = {"SYS-SES-001": ["TBC-25", "TBC-40"], "SYS-FUN-009": ["TBC-25"], "SYS-STM-028": ["TBC-48"], "SYS-FLT-003": ["TBC-39"],
             "SYS-FLT-007": ["TBC-39"], "SYS-STM-013": ["TBC-42"], "SYS-CNX-008": ["TBC-42"], "SYS-STM-009": ["TBC-20"], "SYS-SES-004": ["TBC-25"],
             "SYS-CHG-014": ["TBC-49"], "SYS-CHG-016": ["TBC-49"], "SYS-CHG-017": ["TBC-49"]}
for q in reqs.SYS:
    q["tbc_ref"] += [x for x in TBC_EXTRA.get(q["id"], []) if x not in q["tbc_ref"]]
want = {}
for q in reqs.SYS:
    for t in q["tbc_ref"]: want.setdefault(t, []).append(q["id"])
for sid, t in TB.SSR_TBC.items(): want.setdefault(t, []).append("SSR-" + sid)
rows = []
for x in A.TBC:
    x = list(x)
    if x[0] in TB.TBC_MOD:
        item, val, aff, imp, own = TB.TBC_MOD[x[0]]
        x[1], x[2], x[4], x[5] = item, val, imp, own
    old = [r for r in refs(x[3]) if r in SYS_IDS or r in SSR_IDS]
    kept = ", ".join(r[4:] if r.startswith("SYS-") else r for r in old)
    other = "; ".join(p.strip() for p in re.split(r"[;,]", x[3]) if p.strip() and not re.match(r"\s*(SSR-)?[A-Z]{3,4}-\d{3}", p))
    add = [r for r in want.get(x[0], []) if r not in old]
    x[3] = ", ".join(filter(None, [kept] + [r[4:] if r.startswith("SYS-") else r for r in add] + [other]))
    rows.append(tuple(x))
for (i, item, val, imp, own) in TB.TBC_NEW:
    aff = ", ".join(r[4:] if r.startswith("SYS-") else r for r in want.get(i, []))
    rows.append((i, item, val, aff or "—", imp, own))
A.TBC[:] = rows
TBC_IDS = {x[0] for x in A.TBC}
for q in reqs.SYS:
    assert all(t in TBC_IDS for t in q["tbc_ref"]), (q["id"], q["tbc_ref"])

# ------------------------------------------------------------------ interfaces, safety, standards, glossary
A.EXT_IF[:] = [TB.EXT_IF_MOD.get(x[0], x) for x in A.EXT_IF]
A.INT_IF[:] = [TB.INT_IF_MOD.get(x[0], x) for x in A.INT_IF]
A.SAFETY_FUNCS.extend(TB.SAFETY_ADD)
A.HARA.extend(TB.HARA_ADD)
A.STANDARDS.extend(TB.STANDARDS_ADD)
A.ABBR.extend(TB.ABBR_ADD)
A.COMPL[:] = [tuple(gsub(v) for v in c) for c in A.COMPL]

# ------------------------------------------------------------------ consistency checks
TC_IDS = {t[0] for t in A.TCS}
DV_REQ = {r for t in tests.T for r in t["reqs"]}
miss_tc = [q["id"] for q in reqs.SYS if q["tc"] not in TC_IDS]
miss_dv = [q["id"] for q in reqs.SYS if q["id"] not in DV_REQ]
bad_dv = sorted({r for r in DV_REQ if r not in SYS_IDS})
tbc_no = [q["id"] for q in reqs.SYS if q["status"] == "TBC" and not q["tbc_ref"] and not any(q["id"][4:] in x[3] for x in A.TBC)]
assert not miss_tc, ("no test case", miss_tc)
assert not miss_dv, ("no DV test", miss_dv)
assert not bad_dv, ("DV test names unknown requirement", bad_dv)
assert not tbc_no, ("TBC requirement without TBC item", tbc_no)
for q in reqs.SYS:
    assert q["parent"] in {n[0] for n in reqs.NEEDS}, q["id"]
    assert q["stmt"].count(" shall ") + q["stmt"].count(" should ") >= 1, q["id"]
