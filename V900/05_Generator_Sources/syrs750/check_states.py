# -*- coding: utf-8 -*-
"""Structural checks of the V900 state requirements (States sheet) against the Transitions sheet.
Run alone (python3 check_states.py) for a report, or import run() from the SyRS builder.
Also writes the machine-readable state table (JSON) for tooling (CANoe tests, simulator)."""
import re, json, sys
sys.path.insert(0, "/home/claude/t7d/v900/syrs750")
import revc_states as S, revc_tables as TB

ST = S.STATES_ALL
REQ_LOSS = ["B1", "B2", "B2A", "B3", "B4", "D1", "D2", "D3", "D4", "E1", "E3", "PAUSE"]
ENERGISED = ["D1", "D2", "D3"]

def _states(txt):
    """'B1 – B4, D1' / 'D1 / D2' / 'Any' / 'Any energised' → list of state names."""
    txt = (txt or "").strip()
    if txt in ("Any", "Any state"): return list(ST)
    if txt == "Any energised": return ["D2", "D3"]
    out = []
    for part in re.split(r"[,/]", txt):
        part = part.strip()
        m = re.match(r"^(\w+)\s*–\s*(\w+)$", part)
        if m and m.group(1) in ST and m.group(2) in ST:
            out += ST[ST.index(m.group(1)): ST.index(m.group(2)) + 1]
        elif part in ST:
            out.append(part)
    return out

def run():
    ec = [r for r in S.ROWS if r[2] == "Entry condition"]
    ac = [r for r in S.ROWS if r[2] == "Action condition"]
    exits = {(r[1], r[7]) for r in ac if r[7] != "Stay"}
    entries = {}
    for r in ec:
        for f in (["*"] if r[3] == "Any state" else _states(r[3])):
            entries.setdefault((f, r[1]), []).append(r[0])
    any_to = {r[1] for r in ec if r[3] == "Any state"}
    trans = set()
    for t in TB.TRANS:
        for f in _states(t[1]):
            for to in _states(t[2]): trans.add((f, to))
    res = []
    def add(i, txt, bad, ok_txt="—"):
        res.append((i, txt, "PASS" if not bad else "FAIL", ok_txt if not bad else "; ".join(bad)))

    add("SC-01", "Every state has at least one entry condition", [s for s in ST if not any(r[1] == s for r in ec)])
    graph = {}
    for (f, t) in exits: graph.setdefault(f, set()).add(t)
    seen, todo = {"INIT"}, ["INIT"]
    while todo:
        for n in graph.get(todo.pop(), ()):
            if n not in seen: seen.add(n); todo.append(n)
    add("SC-02", "Every state is reachable from INIT through action conditions", [s for s in ST if s not in seen])
    add("SC-03", "Every state has at least one exit (an action condition leaving the state)", [s for s in ST if not any(f == s for f, _ in exits)])
    add("SC-04", "Every exit S → X has an entry condition in X from S (or from any state)",
        [f"{f} → {t}" for f, t in sorted(exits) if (f, t) not in entries and t not in any_to])
    add("SC-05", "Every entry condition in X from S has an exit S → X",
        [f"{f} → {t} ({', '.join(ids)})" for (f, t), ids in sorted(entries.items()) if f in ST and (f, t) not in exits])
    pairs = exits | {k for k in entries if k[0] in ST}
    add("SC-06", "Every state change in the States sheet is in the Transitions sheet",
        [f"{f} → {t}" for f, t in sorted(pairs) if (f, t) not in trans and not (t in any_to and (f, t) not in exits)])
    used = exits | {(f, t) for f in ST for t in any_to}
    add("SC-07", "Every transition of the Transitions sheet is used in the States sheet",
        [f"{x[0]} {x[1]} → {x[2]}" for x in TB.TRANS if _states(x[1]) and _states(x[2]) and not any((f, t) in used for f in _states(x[1]) for t in _states(x[2]))])
    bad = []
    for r in ec:
        for m in re.finditer(r"start the (\d+(?:\.\d+)? (?:s|ms|min)) ([\w-]+(?: [\w-]+)?) (timer|window)", r[5]):
            dur, name = m.group(1), m.group(2).split()[-1]
            if not any(x[1] == r[1] and (dur in x[4] or name.lower() in x[4].lower()) and x[7] != "Stay" or
                       (x[1] == r[1] and dur in x[4]) for x in ac):
                bad.append(f"{r[0]}: {dur} {name}")
    add("SC-08", "Every timer started on entry has an action condition for its expiry", bad)
    bad = []
    for s in ST:
        rk = [S.RANK[r[0]] for r in ac if r[1] == s and r[0] in S.RANK]
        if len(rk) != len(set(rk)) or sorted(rk) != list(range(1, len(rk) + 1)): bad.append(s)
        ranked = sorted([r for r in ac if r[1] == s and r[0] in S.RANK], key=lambda r: S.RANK[r[0]])
        cls = [S.CLASSES.index(S.CLS[r[0]]) for r in ranked]
        if cls != sorted(cls): bad.append(s + " (class order)")
    add("SC-09", "Ranks are unique, gap-free and follow the class order in every state", bad)
    loss = lambda s: any(x[1] == s and re.search(r"no 500h received for 1\.2 s|missing for 1000 ms", x[4], re.I) for x in ac)
    add("SC-10", "Every state with a scooter on the bus handles the scooter going silent", [s for s in REQ_LOSS if not loss(s)])
    bad = []
    for s in ENERGISED:
        cl = {S.CLS[r[0]] for r in ac if r[1] == s}
        if "Error fault" not in cl: bad.append(s + ": no error-fault row")
        if not any(x[1] == s and "missing for 1000 ms" in x[4] for x in ac): bad.append(s + ": no CAN-timeout row")
    add("SC-11", "Every energised state handles faults and the 1 s CAN timeout", bad)
    add("SC-12", "Every next state and every 'from' state is a known state",
        [r[0] for r in S.ROWS if r[7] not in ST + ["Stay", "—"]] + [r[0] for r in ec if r[3] not in ("Any state", "Power OFF") and not _states(r[3])])
    add("SC-13", "A non-recoverable fault leads to SHUTDOWN from every state", [] if "SHUTDOWN" in any_to else ["no 'Any state' entry condition in SHUTDOWN"])
    bad = [s for s in ST if sum(1 for r in ac if r[1] == s and S.CLS[r[0]] == "Continuous") > 2]
    add("SC-14", "At most two 'continuous' rows per state (keeps conditions explicit)", bad)
    ecs = {r[0]: r for r in ec}
    bad = []
    for r in ac:
        if r[7] == "Stay": continue
        via = [v.strip() for v in S.VIA.get(r[0], "").split("/") if v.strip()]
        if not via: bad.append(f"{r[0]}: no entry condition named"); continue
        for v in via:
            e = ecs.get(v)
            if not e: bad.append(f"{r[0]}: {v} unknown"); continue
            if e[1] != r[7]: bad.append(f"{r[0]}: {v} is not in {r[7]}")
            elif e[3] not in ("Any state", "Power OFF") and r[1] not in _states(e[3]): bad.append(f"{r[0]}: {v} is not entered from {r[1]}")
    add("SC-15", "Every action condition that leaves its state names an entry condition of the next state that is entered from its state", bad)
    used = {v.strip() for x in S.VIA.values() for v in x.split("/")}
    add("SC-16", "Every entry condition is used by at least one action condition (power-up excepted)", [r[0] for r in ec if r[0] not in used and r[3] != "Power OFF"])
    return res

def export(path):
    data = {"document": "SE-SyRS-V900-001 Rev C", "signal_names": "LECCS repo DBC (LECCS_IS17017-31_V2_V900.dbc)",
            "evaluation_rule": "Every cycle, evaluate the ranked action conditions of the current state in rank order; the first true condition that leaves the state, or the first true Block (guard) condition, ends the evaluation; every true condition ranked before it that stays is also executed; continuous conditions always run.",
            "classes": S.CLASSES, "states": [{k: s[k] for k in ("st", "name", "alias", "entry", "out", "s508", "s509", "hmi", "ocpp")} for s in TB.STATES],
            "conditions": [dict(id=r[0], state=r[1], kind=r[2], priority_class=S.CLS[r[0]], rank=S.RANK.get(r[0]), from_state=r[3], condition=r[4], action=r[5],
                                timing=r[6], next_state=r[7], enters_via=S.VIA.get(r[0], ""), requirements=r[8], test_case=r[9]) for r in S.ROWS],
            "transitions": [dict(id=t[0], from_state=t[1], to_state=t[2], trigger=t[3], action=t[4], latency=t[5], requirements=t[6]) for t in TB.TRANS]}
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    for r in run(): print(f"{r[0]}  {r[2]:4}  {r[1]}  | {r[3]}")
