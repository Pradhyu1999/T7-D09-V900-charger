# -*- coding: utf-8 -*-
"""Dump the requirement / analysis / test / DFMEA data of the baseline ('base') or of V900 ('v900') to JSON."""
import sys, json
mode, out = sys.argv[1], sys.argv[2]
BASE = "/home/claude/t7d"
if mode == "base":
    sys.path[:0] = [f"{BASE}/sor", f"{BASE}/vv"]
else:
    sys.path[:0] = [f"{BASE}/v900", f"{BASE}/v900/src/sor", f"{BASE}/v900/src/vv"]
import reqs, analysis as A, tests, dfmea_data
d = dict(SYS=reqs.SYS, SSR=reqs.SSR, NEEDS=reqs.NEEDS, SUBSYS=reqs.SUBSYS,
         T=[{k: x[k] for k in ("id", "name", "ph", "tc", "std", "acc", "reqs")} for x in tests.T],
         L=[{k: x[k] for k in ("id", "ss", "el", "fn", "req", "fe", "S", "fm", "O", "D", "cls")} for x in dfmea_data.L])
for k in ("PINS", "STATES", "PROT", "SAFETY_FUNCS", "HARA", "COMPL", "TCS", "INT_IF", "TBC", "RISKS", "STANDARDS"):
    d[k] = getattr(A, k)
json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0, default=str)
print(mode, len(d["SYS"]), len(d["SSR"]), len(d["T"]), len(d["L"]))
