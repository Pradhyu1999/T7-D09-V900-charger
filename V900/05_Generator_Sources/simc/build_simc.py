# -*- coding: utf-8 -*-
"""Build the V900 Rev C reference simulator.
   engine.js  = engine_c.js + DBC signal table (cantools) + SyRS Rev C state table (JSON) + Protection / error-code texts
   index.html = page_c.html with engine.js inlined (one self-contained page)
Usage: python3 build_simc.py [DBC] [state-table JSON]"""
import json, sys, os, datetime
import cantools
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
def first(*paths):
    for p in paths:
        if os.path.exists(p): return p
    return paths[-1]
# repository layout (V900/05_Generator_Sources/simc) first, then the working tree it was built in
sys.path.insert(0, first(os.path.join(HERE, "..", "syrs750"), "/home/claude/t7d/v900/syrs750"))
DBC = sys.argv[1] if len(sys.argv) > 1 else first(os.path.join(HERE, "..", "..", "04_CAN", "LECCS_IS17017-31_V2_V900.dbc"),
                                                  "/home/claude/t7d/v900/can/dist/V900_LECCS_CANoe/dbc/LECCS_IS17017-31_V2_V900.dbc")
TAB = sys.argv[2] if len(sys.argv) > 2 else first(os.path.join(HERE, "..", "..", "01_Requirements", "V900_State_Table_SE-SyRS-V900-001_RevC.json"),
                                                  "/home/claude/t7d/v900/syrs750/out/V900_State_Table_SE-SyRS-V900-001_RevC.json")
import revc_tables as TB

db = cantools.database.load_file(DBC, strict=False)
TX = [0x500, 0x501, 0x502, 0x503, 0x505, 0x508, 0x509, 0x510, 0x50A] + list(range(0x580, 0x58B))
spec = {}
for fid in TX:
    m = db.get_message_by_frame_id(fid)
    d = "EVSE" if any("EVSE" in s for s in m.senders) else "EV"
    sig = sorted(m.signals, key=lambda s: s.start)
    if fid >= 0x580:
        assert len(sig) == 1 and sig[0].start == 0 and sig[0].length % 8 == 0
        f = [[sig[0].name, 0, 0, sig[0].length, "ascii", "", None]]
    else:
        f = []
        for s in sig:
            assert s.byte_order == "little_endian" and not s.is_signed and s.offset == 0, s.name
            ch = {int(k): str(v) for k, v in s.choices.items()} if s.choices else None
            sc = s.scale if s.scale != int(s.scale) else int(s.scale)
            f.append([s.name, s.start // 8, s.start % 8, s.length, sc, s.unit or "", ch])
    spec[fid] = {"n": m.name, "d": d, "f": f}
table = json.load(open(TAB, encoding="utf-8"))
prot = {p[17]: {"p": p[0], "f": p[1], "fault": p[2], "reaction": p[10], "recovery": p[12], "f508": p[14], "f50a": p[15], "ocpp": p[16], "req": p[18]} for p in TB.PROT if p[17] != "—"}
errt = {k: list(v) for k, v in TB.ERRTXT.items()}
ver = "SyRS Rev C · build " + datetime.date.today().isoformat()
eng = open("engine_c.js", encoding="utf-8").read()
for k, v in (("/*SPEC*/{}", json.dumps({str(k): v for k, v in spec.items()}, ensure_ascii=False).replace('"' , '"')), ("/*TABLE*/{}", json.dumps(table, ensure_ascii=False)),
             ("/*PROT*/{}", json.dumps(prot, ensure_ascii=False)), ("/*ERRT*/{}", json.dumps(errt, ensure_ascii=False)), ("/*VER*/", ver)):
    assert eng.count(k) == 1, k
    eng = eng.replace(k, v)
open("engine.js", "w", encoding="utf-8").write(eng)
if os.path.exists("page_c.html"):
    page = open("page_c.html", encoding="utf-8").read()
    assert page.count("/*ENGINE*/") == 1
    open("index.html", "w", encoding="utf-8").write(page.replace("/*ENGINE*/", eng.replace("</script", "<\\/script")))
print("ok:", len(spec), "frames,", len(table["conditions"]), "state-table rows,", len(prot), "protection codes")
