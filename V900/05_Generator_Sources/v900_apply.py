# -*- coding: utf-8 -*-
"""Applies the data changes of v900_delta.py to the baseline modules while they load (called from the generated V900 sources)."""
import v900_delta as D

SYS_DEFAULTS = dict(parent="", stmt="", param="", mn=None, nom=None, mx=None, unit="", cond="", rat="", src="", type="Derived", prio="M",
                    method="T", tc="", alloc="", risk="M", status="Draft", pf="")
SSR_DEFAULTS = dict(parent="", stmt="", param="", mn=None, nom=None, mx=None, unit="", cond="", rat="", method="T", status="Draft")


def _idx(lst, key, k=0):
    for i, x in enumerate(lst):
        if (x[k] if not isinstance(x, dict) else x[key[0]]) == (key if not isinstance(x, dict) else key[1]):
            return i
    raise KeyError(key)


def _find(lst, pred):
    hits = [i for i, x in enumerate(lst) if pred(x)]
    assert len(hits) == 1, hits
    return hits[0]


def apply_reqs(g):
    SYS, SSR, NEEDS, SUBSYS = g["SYS"], g["SSR"], g["NEEDS"], g["SUBSYS"]
    for c in D.SYS_CHANGES:
        if c["action"] == "Delete":
            del SYS[_find(SYS, lambda q: q["id"] == c["id"])]
        elif c["action"] == "Modify":
            SYS[_find(SYS, lambda q: q["id"] == c["id"])].update(c["f"])
        else:
            q = dict(SYS_DEFAULTS, id=c["id"]); q.update(c["f"])
            SYS.insert(_find(SYS, lambda x: x["id"] == c["after"]) + 1, q)
    for c in D.SSR_CHANGES:
        if c["action"] == "Delete":
            del SSR[_find(SSR, lambda q: q["id"] == c["id"])]
        elif c["action"] == "Modify":
            SSR[_find(SSR, lambda q: q["id"] == c["id"])].update(c["f"])
        else:
            q = dict(SSR_DEFAULTS, id=c["id"]); q.update(c["f"])
            SSR.insert(_find(SSR, lambda x: x["id"] == "CTL-005") + 1, q)
    for c in D.NEED_CHANGES:
        NEEDS[_find(NEEDS, lambda n: n[0] == c["id"])] = c["new"]
    for c in D.SUBSYS_CHANGES:
        SUBSYS[_find(SUBSYS, lambda n: n[0] == c["id"])] = c["new"]
    assert all(q["rat"] for q in SYS)


def _tab(tab, changes, k=0):
    for c in changes:
        if c.get("delete"):
            del tab[_find(tab, lambda r: r[k] == c["key"])]
        elif c.get("add"):
            assert not any(r[k] == c["key"] for r in tab), c["key"]
            tab.append(c["new"])
        else:
            i = _find(tab, lambda r: r[k] == c["key"])
            assert len(tab[i]) == len(c["new"]), c["key"]
            tab[i] = c["new"]


def apply_analysis(g):
    _tab(g["PINS"], D.PIN_CHANGES)
    _tab(g["PROT"], D.PROT_CHANGES)
    _tab(g["SAFETY_FUNCS"], D.SF_CHANGES)
    _tab(g["HARA"], D.HARA_CHANGES)
    _tab(g["COMPL"], D.COMPL_CHANGES, k=1)
    _tab(g["TCS"], D.TC_CHANGES)
    _tab(g["INT_IF"], D.INTIF_CHANGES)
    for c in D.TBC_ADD: g["TBC"].append(c["new"])
    for c in D.RISK_ADD: g["RISKS"].append(c["new"])
    ST = g["STATES"]
    for i, s in enumerate(ST):
        s = list(s)
        if s[0] in D.STATE_PP: s[4] = D.STATE_PP[s[0]]
        for st, fi, old, new in D.STATE_EDITS:
            if st == s[0]:
                assert old in s[fi], (st, fi, old)
                s[fi] = s[fi].replace(old, new)
        ST[i] = tuple(s)


def apply_tests(g):
    T = g["T"]
    for c in D.TEST_CHANGES:
        x = T[_find(T, lambda t: t["id"] == c["id"])]
        for k in ("name", "std", "acc"):
            if k in c: x[k] = c[k]


def apply_dfmea(g):
    L = g["L"]
    for c in D.DFMEA_CHANGES:
        n = dict(c["new"]); n.pop("id", None); n.pop("cls", None)
        n.setdefault("pa", ""); n.setdefault("da", ""); n.setdefault("own", ""); n.setdefault("due", "")
        n.setdefault("O2", n["O"]); n.setdefault("D2", n["D"])
        if c.get("add"):
            L.append(n)
        else:
            i = _find(L, lambda x: x["el"] == c["key"])
            L[i] = n
