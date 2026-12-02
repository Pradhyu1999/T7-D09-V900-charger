# -*- coding: utf-8 -*-
"""V900 charging flow (750 W, CAN-only detection, key-ON resume), redrawn from the team's 'charging Flow.png'.
One node / edge list -> Graphviz PNG + editable draw.io file (positions taken from the Graphviz layout).
Usage: flow_v900.py OUTDIR"""
import json, os, subprocess, sys
from xml.sax.saxutils import escape
def attr(s): return escape(s, {'"': "&quot;"})

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
# actor colours follow the original swimlane legend
COL = {"EVSE": ("#FFF2CC", "#D6B656"), "EV": ("#DAE8FC", "#6C8EBF"), "IOT": ("#D5E8D4", "#82B366"), "USER": ("#E1D5E7", "#9673A6"),
       "DEC": ("#F5F5F5", "#666666"), "ERR": ("#F8CECC", "#B85450"), "END": ("#E1D5E7", "#9673A6"), "LOOP": ("#D5E8D4", "#82B366"), "CON": ("#FFFFFF", "#2E8B2E")}
N = []   # (id, kind, actor, text, changed-tag)
E = []   # (src, dst, label, style)

def n(i, kind, actor, text, tag=""): N.append((i, kind, actor, text, tag))
def e(a, b, lab="", st="n"): E.append((a, b, lab, st))

# ------------------------------------------------------------------ 1. power-up, detection, compatibility, authentication
n("S0", "dec", "DEC", "AC power available\nand self-test OK?")
n("UNAV", "box", "ERR", "UNAV: ring amber\nretry self-test every 1 s")
n("P11", "box", "EVSE", "1.1 Standby (state A) - charger CAN SILENT\n(no CP, no PP sense: nothing to detect but CAN)\n"
  "Preset 508: Err=0, Incomp=1, WaitAuth=1, Auth=000, Stat=0, Rdy=0, Dis=1, Unlatch=1\n"
  "509: Protocol=1, Power=750 W (15 x 50 W)  ·  510/50A: Vctrl=0, DC=1, AC=0  ·  all faults = 0", "Δ1 Δ2")
n("DDET", "dec", "DEC", "Valid EV frame\nreceived?\n(500H-503H)", "Δ1")
n("P12", "box", "EV", "1.2 EV detected (B1 / B2)\nScooter starts CAN on its own PP-Detect\n"
  "Charger starts 508 / 509 / 510 / 50A (100 ms) and 584-587 (1 s)\nEV 500-503: Prot=1, ReqMode=1 (DC), Latch=0  ·  EV 588-58A: VIN", "Δ1")
n("DTEMP", "dec", "DEC", "Charger temp\n< threshold?")
n("ETEMP", "box", "ERR", "Error: high temp (E401)\n508 ChargingSysError = 1\nwait 1 s, re-check")
n("DCOMP", "dec", "DEC", "Compatible\nwithin 6 s?")
n("ECOMP", "box", "ERR", "Incompatible = 1 (E306)\nor no handshake (E305)\nAuth stays 000\npermission reset: auto-retry <= 3", "Δ8")
n("DVIN", "dec", "DEC", "Same VIN as a\npaused session?\n(resume window)", "Δ4")
n("P13", "box", "IOT", "1.3 Authentication\n508: Incomp = 0, Auth = 011 (in progress)\npaired VIN <= 300 ms, or owner approves in app", "Δ8")
n("DAUTH", "dec", "DEC", "Auth success\nwithin 60 s?")
n("EAUTH", "box", "ERR", "Auth = 001 (failed), I603\nowner can still approve\nfrom the app")
# ------------------------------------------------------------------ 2. latching, safety checks, start
n("P21", "box", "EV", "2.1 Latching\n508: Auth = 010 (success)\nScooter drives the latch -> 503: Latch = 1\n500: Charging enabled = 1")
n("DLATCH", "dec", "DEC", "Latch reported\nwithin 5 s?")
n("ELATCH", "box", "ERR", "Charging system error = 1\n(E303), permission reset")
n("P22", "box", "EVSE", "2.2 Safety checks (state D1) - EV contactor open\nshort-circuit test via R3 1000 Ohm (3-15 V) · polarity\n"
  "insulation R_iso > 100 Ohm/V · at least 2 s\n(no fixed 58.4 V: V900 covers 36-96 V packs)", "Δ5")
n("DSAFE", "dec", "DEC", "Safety checks\npass?")
n("ESAFE", "box", "ERR", "50A: SCD fail = 1 · 508: Err = 1\n(E207 / E208 / E211)\noutput off, discharge <= 60 V\nno energising (no D1 retry)", "Δ6")
n("P23", "box", "EVSE", "2.3 Start (state D2)\nEV 500: Req current = 0 A, EV closes its contactor\n"
  "match output to 505 battery voltage, close K1 / K2, feedback <= 100 ms (E212)\n508: Dis = 0, Ready = 1 -> Status = 1 (charging)", "Δ5")
# ------------------------------------------------------------------ 3. charging loop
n("P31", "box", "EVSE", "3.1 Power flow (state D3)\nEV 500: current request and voltage target; 509 reports actual V / I\n"
  "<= 750 W, <= 20 A · available current changes <= once per 20 s\nCC -> CV: charger follows 500 V_target / I_req (no separate CV flag)", "Δ2 Δ9")
n("P32", "box", "IOT", "3.2 Session record (VIN, kWh, time) kept until the session ends\nIoT and EV monitor for stops, faults and completion")
n("LOOP", "ell", "LOOP", "while (active session)\nevent polling every 50 ms")
n("C1", "dec", "DEC", "Emergency?\ncurrent collapse,\n> 150 V, insulation", "Δ7")
n("A1", "box", "ERR", "Hardware path opens relays <= 30 ms\n508 ChargingSysError = 1\nE308 / E205 / insulation trip -> E3", "Δ7")
n("C2", "dec", "DEC", "CAN lost 1 s, EV error\nor over-temp?", "Δ7")
n("A2", "box", "ERR", "Error ramp-down >= 200 A/s\nopen relays at I < 1 A\nE304 / E307 / E401 -> E3", "Δ7")
n("C3", "dec", "DEC", "AC < 207 V?", "Δ7")
n("C3B", "dec", "DEC", "AC < 176 V for 1 s\nor > 276 V?", "Δ7")
n("A3", "box", "EVSE", "Derate output\n(input current limit, Calcs B)")
n("A3B", "box", "ERR", "Stop: error ramp\nE103 / E101 -> E3", "Δ7")
n("C4", "dec", "DEC", "Key ON?\n(500 stop = 1)")
n("K1", "box", "EVSE", "Normal ramp-down >= 100 A/s (200 A/s OK)\nopen relays at I < 1 A, discharge <= 60 V\n"
  "state PAUSED: Status = 0, Ready = 0\nsession (VIN, kWh) kept · latch stays", "Δ4")
n("K3", "dec", "DEC", "EV CAN still\non the bus?", "Δ4")
n("K4", "dec", "DEC", "Key OFF?\n(500 enabled = 1,\nstop = 0)", "Δ4")
n("K5", "box", "IOT", "No EV frame for 1.2 s: charger to state A (silent)\nkeep paused session for the resume window (TBC, e.g. 15 min)\n"
  "same VIN back in time -> resume without re-auth\nwindow expires -> session record closed", "Δ4")
n("C5", "dec", "DEC", "End of charge?\nEV stop / I_req = 0,\nI < 1 A for 60 s,\nor app stop (I601)", "Δ9")
n("A5", "box", "EVSE", "Normal ramp-down >= 100 A/s\nopen relays at I < 1 A · discharge <= 60 V (D4)")
n("A5B", "box", "EVSE", "THEN unlatch (E1): 50A safe-to-unlatch = 1\n508: Status = 0, Dis = 1, Unlock request = 1\nstore session record", "Δ3")
n("ENDN", "ell", "END", "Session ends\ncharger to state A after 1.2 s\nwithout an EV frame")
n("ENDE", "ell", "ERR", "Error stop (E3)\nrecord · red blink code\nsafe to unlatch when I < 1 A, V <= 60 V")
n("WAIT", "box", "DEC", "Wait 50 ms (yield)")

# edges: n normal, y success/true, f fail, b back/loop, t true branch
GO = {"P11": "go to 1.1\nStandby", "LOOP": "go to\nloop", "P22": "go to 2.2\nSafety checks"}
_k = [0]
def go(a, target, l=""):
    _k[0] += 1; i = f"G{_k[0]}"
    n(i, "con", "CON", GO[target]); e(a, i, l, "b2")
e("S0", "P11", "yes", "y"); e("S0", "UNAV", "no", "f"); e("UNAV", "S0", "", "b")
e("P11", "DDET"); e("DDET", "P12", "yes", "y"); e("DDET", "P11", "no: stay silent", "b")
e("P12", "DTEMP"); e("DTEMP", "DCOMP", "yes", "y"); e("DTEMP", "ETEMP", "no", "f"); e("ETEMP", "DTEMP", "", "b")
e("DCOMP", "DVIN", "yes", "y"); e("DCOMP", "ECOMP", "FAIL", "f"); go("ECOMP", "P11")
e("DVIN", "P13", "no", "n"); e("DVIN", "P21", "yes: skip auth", "y")
e("P13", "DAUTH"); e("DAUTH", "P21", "SUCCESS", "y"); e("DAUTH", "EAUTH", "FAIL", "f"); e("EAUTH", "P13", "owner approval", "b")
e("P21", "DLATCH"); e("DLATCH", "P22", "yes", "y"); e("DLATCH", "ELATCH", "fail", "f"); go("ELATCH", "P11")
e("P22", "DSAFE"); e("DSAFE", "P23", "SUCCESS", "y"); e("DSAFE", "ESAFE", "FAILURE", "f"); go("ESAFE", "P11", "after unplug")
e("P23", "P31"); e("P31", "P32"); e("P32", "LOOP")
e("LOOP", "C1"); e("C1", "A1", "TRUE", "t"); e("C1", "C2", "FALSE", "n"); e("A1", "ENDE")
e("C2", "A2", "TRUE", "t"); e("C2", "C3", "FALSE", "n"); e("A2", "ENDE")
e("C3", "C3B", "TRUE", "t"); e("C3", "C4", "FALSE", "n"); e("C3B", "A3B", "yes", "f"); e("C3B", "A3", "no", "n"); e("A3B", "ENDE"); go("A3", "LOOP", "continue")
e("C4", "K1", "TRUE", "t"); e("C4", "C5", "FALSE", "n")
e("K1", "K3"); e("K3", "K4", "YES", "y"); e("K4", "K3", "no: wait", "b"); go("K4", "P22", "YES: resume,\nno re-auth")
e("K3", "K5", "NO", "f"); go("K5", "P11", "resume window kept")
e("C5", "A5", "TRUE", "t"); e("C5", "WAIT", "FALSE", "n"); e("A5", "A5B"); e("A5B", "ENDN"); go("ENDN", "P11")
go("WAIT", "LOOP", "continue"); go("ENDE", "P11", "after unplug")

SAME = [("S0", "UNAV"), ("DTEMP", "ETEMP"), ("DCOMP", "ECOMP"), ("DAUTH", "EAUTH"), ("DLATCH", "ELATCH"), ("DSAFE", "ESAFE"),
        ("C1", "A1"), ("C2", "A2"), ("C3", "C3B"), ("C4", "K1")]
EST = {"n": ("#404040", "solid", 1.2), "y": ("#2E8B2E", "solid", 1.6), "f": ("#C00000", "solid", 1.6),
       "b": ("#2E8B2E", "dashed", 1.3), "b2": ("#2E8B2E", "dashed", 1.3), "t": ("#1F4FD8", "solid", 1.6)}

CHANGES = [
    ("Δ1", "No CP: detection = first valid EV frame; the charger stays silent in standby (state A)."),
    ("Δ2", "Power 750 W: 509 available power = 15 x 50 W; output <= 750 W, <= 20 A."),
    ("Δ3", "Unlatch only after the ramp-down: I < 1 A and V <= 60 V (was: unlatch request set before the ramp)."),
    ("Δ4", "Key-ON resume: pause with relays open, latch kept; on key OFF re-run D1, no re-auth. CAN silent > 1.2 s:"
           " charger goes to A but keeps the session; same VIN back within the window resumes."),
    ("Δ5", "D1 = R3 short-circuit, polarity and insulation test (not 58.4 V); D2 matches 505 voltage, closes K1/K2, checks feedback."),
    ("Δ6", "D1 failure stops (no 3x retry after D1); auto-retry only for faults before energising."),
    ("Δ7", "Loop adds: current collapse E308, > 150 V, insulation, CAN timeout E304, EV error E307, over-temp;"
           " mains 207 / 176 V (1 s) / 276 V."),
    ("Δ8", "Incompatible starts at 1 and clears on a good handshake; compatibility fail does not set Auth = 001."),
    ("Δ9", "'EV request for CV' replaced: the charger follows 500 V_target / I_req; end of charge = EV stop, backup I < 1 A for 60 s."),
]
OPEN = ["Resume window length (15 min proposed, TBC)", "D1 retry after a failure: V900 says no; your flow had 3", "Scooter keeps CAN alive during key ON? (decides which resume path is used)"]


def lab(t):  # graphviz HTML-safe label with line breaks
    return "<" + "<br/>".join(escape(x) for x in t.split("\n")) + ">"


def dot_src():
    L = ['digraph F {',
         ' graph [fontname="Liberation Sans", rankdir=TB, newrank=true, nodesep=0.45, ranksep=0.42, pad=0.4, bgcolor="white", splines=spline, '
         'labelloc=t, labeljust=l, label=<<font point-size="22" color="#1F3864"><b>V900 charging flow - 750 W, CAN-only detection, key-ON resume</b></font>'
         '<br align="left"/><font point-size="11" color="#595959">Redrawn from charging Flow.png for V900 Rev B hardware (no CP, no PP sense) · '
         'Δ = changed against the original flow (see list) · Draft IS 17017-31 V2 Annex EE / FF</font><br align="left"/> >];',
         ' node [fontname="Liberation Sans", fontsize=10, penwidth=1.3];',
         ' edge [fontname="Liberation Sans", fontsize=9, arrowsize=0.7];']
    for i, kind, actor, text, tag in N:
        fc, ec = COL[actor]
        shape = {"box": "box", "dec": "diamond", "ell": "ellipse", "con": "ellipse"}[kind]
        t = text + (("\n[" + tag + "]") if tag else "")
        extra = ', style="filled", fixedsize=false, margin="0.02,0.02", fontsize=9' if kind == "dec" else (', style="filled,dashed", margin="0.04,0.02", fontsize=8.5, fontcolor="#2E8B2E"' if kind == "con" else ', style="filled", margin="0.18,0.08"')
        pen = ', color="#C00000", penwidth=2.2' if tag else f', color="{ec}"'
        L.append(f' {i} [shape={shape}, fillcolor="{fc}"{pen}{extra}, label={lab(t)}];')
    for a, b, l, st in E:
        c, s, w = EST[st]
        cons = ", constraint=false" if st == "b" else ""
        L.append(f' {a} -> {b} [color="{c}", fontcolor="{c}", style={s}, penwidth={w}{cons}' + (f', label={lab(" " + l + " ")}' if l else "") + '];')
    for a, b in SAME:
        L.append(f' {{rank=same; {a}; {b}}}')
    leg = "".join(f'<tr><td align="left" valign="top"><font color="#C00000"><b>{k}</b></font></td><td align="left">{escape(v)}</td></tr>' for k, v in CHANGES)
    opn = "".join(f'<tr><td align="left" colspan="2">• {escape(x)}</td></tr>' for x in OPEN)
    sw = "".join(f'<td bgcolor="{COL[k][0]}" border="1" color="{COL[k][1]}">&nbsp;{t}&nbsp;</td>' for k, t in
                 (("USER", "User / physical"), ("EV", "2W EV (vehicle / BMS)"), ("IOT", "IoT controller"), ("EVSE", "EVSE (750 W charger)"), ("ERR", "Error / stop")))
    L.append(' LEG [shape=plaintext, fontsize=9.5, label=<<table border="1" color="#999999" cellborder="0" cellspacing="3" cellpadding="3">'
             f'<tr><td colspan="2" align="left"><b>Swimlanes / entities</b></td></tr><tr><td colspan="2"><table border="0" cellspacing="3"><tr>{sw}</tr></table></td></tr>'
             f'<tr><td colspan="2" align="left"><b>Changes against the original flow</b> (red border = changed box)</td></tr>{leg}'
             f'<tr><td colspan="2" align="left"><b>Open decisions</b></td></tr>{opn}</table>>];')
    L.append(' S0 -> LEG [style=invis]; {rank=same; S0; LEG}')
    L.append('}')
    return "\n".join(L)


src = dot_src()
open(os.path.join(OUT, "V900_Charging_Flow.dot"), "w", encoding="utf-8").write(src)
subprocess.run(["dot", "-Tpng", "-Gdpi=110", "-o", os.path.join(OUT, "V900_Charging_Flow.png")], input=src.encode(), check=True)
js = json.loads(subprocess.run(["dot", "-Tjson"], input=src.encode(), capture_output=True, check=True).stdout)

# ------------------------------------------------------------------ draw.io export
H = float(js["bb"].split(",")[3])
gid = {}
cells = []
STY = {"box": "rounded=0;whiteSpace=wrap;html=1;", "dec": "rhombus;whiteSpace=wrap;html=1;", "ell": "ellipse;whiteSpace=wrap;html=1;", "con": "ellipse;whiteSpace=wrap;html=1;dashed=1;fontColor=#2E8B2E;fontStyle=1;"}
meta = {i: (kind, actor, text, tag) for i, kind, actor, text, tag in N}
for o in js["objects"]:
    nm = o["name"]; gid[o["_gvid"]] = nm
    if nm not in meta: continue
    kind, actor, text, tag = meta[nm]
    x, y = map(float, o["pos"].split(",")); w = float(o["width"]) * 72; h = float(o["height"]) * 72
    fc, ec = COL[actor]
    stroke = "strokeColor=#C00000;strokeWidth=2;" if tag else f"strokeColor={ec};"
    val = escape(text).replace("\n", "<br>") + (f'<br><font color="#C00000"><b>[{escape(tag)}]</b></font>' if tag else "")
    fs = 9 if kind == "dec" else 10
    cells.append(f'<mxCell id="{nm}" value="{attr(val)}" style="{STY[kind]}fillColor={fc};{stroke}fontSize={fs};fontFamily=Helvetica;" vertex="1" parent="1">'
                 f'<mxGeometry x="{x - w / 2:.0f}" y="{H - y - h / 2:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
# legend as a text block
leg_html = "<b>Changes against the original flow</b> (red border = changed box)<br>" + "<br>".join(f'<font color="#C00000"><b>{k}</b></font> {escape(v)}' for k, v in CHANGES) \
           + "<br><br><b>Open decisions</b><br>" + "<br>".join("• " + escape(x) for x in OPEN)
lo = next(o for o in js["objects"] if o["name"] == "LEG"); lx, ly = map(float, lo["pos"].split(",")); lw = float(lo["width"]) * 72; lh = float(lo["height"]) * 72
cells.append(f'<mxCell id="LEG" value="{attr(leg_html)}" style="text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=10;strokeColor=#999999;fillColor=#FFFFFF;spacing=6;" vertex="1" parent="1">'
             f'<mxGeometry x="{lx - lw / 2:.0f}" y="{H - ly - lh / 2:.0f}" width="{lw:.0f}" height="{lh:.0f}" as="geometry"/></mxCell>')
cells.append('<mxCell id="TITLE" value="&lt;b&gt;V900 charging flow - 750 W, CAN-only detection, key-ON resume&lt;/b&gt;" style="text;html=1;fontSize=20;fontColor=#1F3864;" vertex="1" parent="1">'
             '<mxGeometry x="20" y="-60" width="900" height="34" as="geometry"/></mxCell>')
for k, ed in enumerate(js.get("edges", [])):
    a, b = gid[ed["tail"]], gid[ed["head"]]
    if "LEG" in (a, b): continue
    l = next((x[2] for x in E if x[0] == a and x[1] == b), "")
    st = next((x[3] for x in E if x[0] == a and x[1] == b), "n")
    c, s, w = EST[st]
    pts = []
    for op in ed.get("_draw_", []):
        if op["op"] == "b": pts = op["points"]
    way = "".join(f'<mxPoint x="{p[0]:.0f}" y="{H - p[1]:.0f}"/>' for p in pts[3:-3:3]) if len(pts) > 6 else ""
    style = f"endArrow=block;endFill=1;html=1;curved=1;strokeColor={c};fontColor={c};strokeWidth={w};" + ("dashed=1;" if s == "dashed" else "") + "fontSize=9;labelBackgroundColor=#FFFFFF;"
    cells.append(f'<mxCell id="e{k}" value="{attr(l)}" style="{style}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry">'
                 + (f'<Array as="points">{way}</Array>' if way else "") + '</mxGeometry></mxCell>')
doc = ('<mxfile host="app.diagrams.net"><diagram name="V900 charging flow" id="v900flow"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')
open(os.path.join(OUT, "V900_Charging_Flow.drawio"), "w", encoding="utf-8").write(doc)
print("ok", len(N), "nodes", len(E), "edges")
