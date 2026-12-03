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

# ------------------------------------------------------------------ follows the team's flow box by box; Δ = changed, ? = to confirm
n("S0", "dec", "DEC", "AC power\nis available?")
n("P11", "box", "EVSE", "1.1 Standby (before EV detection) / power ON\n"
  "508: Err=0, Incomp=0, WaitAuth=1, Auth=000, Stat=0, Rdy=0, Dis=1, Unlatch=1\n"
  "509: Protocol=1, Power=750 W  ·  510/50A: Vctrl=0, Cap=1, Mode=0 (DC)  ·  all faults = 0\n"
  "EVSE transmits these from power ON (standby heartbeat, 100 ms)", "Δ2 ?a ?g")
n("P12", "box", "EV", "1.2 EV detected\nCAN ID 500 detection (no CP in V900)\nEV 501-503: Prot=1, ReqMode=1 (DC), Latch=0\nEV 588-58A: broadcast VIN", "Δ1")
n("DTEMP", "dec", "DEC", "Charger temp\n< threshold?")
n("ETEMP", "box", "ERR", "Error - high temp")
n("WTEMP", "box", "DEC", "Wait 1 s")
n("P13", "box", "EVSE", "1.3 Compatibility and authentication logic\n508: Auth = 011 (in progress)")
n("DCOMP", "dec", "DEC", "Compatibility\nin 6 s?")
n("ECOMP", "box", "ERR", "Auth = 001\nIncompatible = 1", "?b")
n("DAUTH", "dec", "DEC", "Auth success\nin 60 s?")
n("EAUTH", "box", "ERR", "Auth = 001")
n("P21", "box", "EV", "2.1 Latching\nAuth updates to 010 (success)\nEV 503: Latch status = 1 (latched)\nEV 500: Charging enabled = 1")
n("DLATCH", "dec", "DEC", "Latch successful\nin 5 s?")
n("ELATCH", "box", "ERR", "Charging system\nerror = 1")
n("P22", "box", "EVSE", "2.2 Safety checks (state D1)\nTurn on voltage 58.4 V (no-load voltage)\nStart safety checks", "?c")
n("DSAFE", "dec", "DEC", "Safety checks\npass?")
n("ESAFE", "box", "ERR", "FAILURE:\nSCD fail = 1 (ID 50A) and Err = 1 (ID 508)\nturn off voltage\ntime-out to battery voltage 2 s")
n("DRETRY", "dec", "DEC", "Retries < 3?")
n("EFAIL", "box", "ERR", "Charging failed")
n("P23", "box", "IOT", "EV 500: Req DC current = 0 A\nEVSE 508: Disable = 0, Ready = 1\n-> EVSE status = 1 (charging)")
n("P31", "box", "EVSE", "3.1 Power flow (high voltage active)\nEV 500: requests current (> 0 A) and voltage target\nEVSE 509: supplies and reports actuals (<= 750 W)", "Δ2")
n("P32", "box", "IOT", "3.2 Charging starts\nIoT and EV continuously monitor for interrupts, faults or completion\nThis charging session to be remembered")
n("LOOP", "ell", "LOOP", "while (Active_Charging_Session)\nstart event polling cycle")
n("CF", "dec", "DEC", "if (fault while\ncharging)", "Δ5")
n("AF", "box", "ERR", "Output off at once (<= 30 ms)\n508: ChargingSysError = 1\ncurrent collapse E308 · CAN lost 1 s E304\nEV error E307 · over-temp E401 · > 150 V E205", "Δ5")
n("CAC", "dec", "DEC", "if (AC voltage\ndropped)")
n("C205", "dec", "DEC", "AC dropped\nbelow 205 V?", "?e")
n("ADER", "box", "IOT", "Derate the charger\nDC output")
n("C180", "dec", "DEC", "AC dropped\nbelow 180 V?", "?e")
n("ACUT", "box", "IOT", "Cut off charging")
n("CCV", "dec", "DEC", "if (EV request\nfor CV)", "?d")
n("ACV", "box", "IOT", "Enable charger CV mode\nEV charging stop = 0")
n("CKEY", "dec", "DEC", "if (Key ON /\nEV stop)")
n("K1", "box", "EV", "Target user turns key ON\nEV sets Stop Control = 1 (ID 500)\nEV charge ramp-down 200 A/s")
n("K2", "dec", "DEC", "if (user action\n== Key OFF)")
n("K3", "box", "EV", "Key OFF\nresume POST-AUTH (state B1)\nsession kept, no re-authentication", "?f")
n("K4", "dec", "DEC", "if (EV CAN back\nin bus?)")
n("K5", "dec", "DEC", "Same VIN as the\npaused session?", "Δ4")
n("KEND", "ell", "END", "Resume window expired (TBC):\nsession closed, record saved\n-> idle", "Δ4")
n("CEND", "dec", "DEC", "if (End charge triggered)\n< 1 A at 60 V for 1 min")
n("E1A", "box", "EVSE", "Charge ramps down current\n(min rate 100 A/s)", "Δ3")
n("E1B", "box", "EVSE", "END CHARGING SESSION\nopen element (state D4), EVSE status = 0", "Δ3")
n("E1C", "box", "EVSE", "THEN: EVSE charging disable = 1\nrequest to unlatch EV = 1\n(only when I < 1 A and V <= 60 V)", "Δ3")
n("ENDN", "ell", "END", "System returns to\nLOCKED CHARGER STATE (IDLE)\n(break loop; standby frames continue)")
n("WAIT", "box", "DEC", "Wait 50 ms (yield)")

# edges: n normal, y success/true, f fail, b back/loop, t true branch
GO = {"S0": "go to\nAC power", "P11": "go to 1.1\nStandby", "LOOP": "go to\nloop"}
_k = [0]
def go(a, target, l="", st="b2"):
    _k[0] += 1; i = f"G{_k[0]}"
    n(i, "con", "CON", GO[target]); e(a, i, l, st)
e("S0", "P11", "yes", "y"); e("S0", "S0", "no: wait", "b")
e("P11", "P12", "EV connected:\nEV starts sending 500-503", "n")
e("P12", "DTEMP"); e("DTEMP", "P13", "yes", "y"); e("DTEMP", "ETEMP", "no", "f"); e("ETEMP", "WTEMP", "", "f"); go("WTEMP", "P11")
e("P13", "DCOMP"); e("DCOMP", "DAUTH", "yes", "y"); e("DCOMP", "ECOMP", "FAIL", "f"); go("ECOMP", "P11")
e("DAUTH", "P21", "SUCCESS", "y"); e("DAUTH", "EAUTH", "FAIL", "f"); go("EAUTH", "P11")
e("P21", "DLATCH"); e("DLATCH", "P22", "yes", "y"); e("DLATCH", "ELATCH", "fail", "f"); go("ELATCH", "P11")
e("P22", "DSAFE"); e("DSAFE", "P23", "SUCCESS", "y"); e("DSAFE", "ESAFE", "FAILURE", "f")
e("ESAFE", "DRETRY", "", "f"); e("DRETRY", "P22", "yes: retry", "b"); e("DRETRY", "EFAIL", "no", "f"); go("EFAIL", "S0", "charging failed")
e("P23", "P31"); e("P31", "P32"); e("P32", "LOOP")
e("LOOP", "CF"); e("CF", "AF", "TRUE", "t"); e("CF", "CAC", "FALSE", "n"); go("AF", "P11", "after unplug")
e("CAC", "C205", "TRUE", "t"); e("CAC", "CCV", "FALSE", "n")
e("C205", "ADER", "yes", "n"); e("C205", "C180", "", "n"); e("C180", "ACUT", "yes", "n"); go("ADER", "LOOP", "continue"); go("ACUT", "LOOP", "continue")
e("CCV", "ACV", "TRUE", "t"); e("CCV", "CKEY", "FALSE", "n"); go("ACV", "LOOP", "continue")
e("CKEY", "K1", "TRUE", "t"); e("CKEY", "CEND", "FALSE", "n")
e("K1", "K2"); e("K2", "K3", "YES", "y"); e("K2", "K2", "no: wait", "b")
e("K3", "K4"); e("K4", "K5", "YES", "y"); e("K4", "K4", "NO: wait", "b"); e("K4", "KEND", "window expired", "f")
go("K5", "LOOP", "YES (continue)", "b2"); go("K5", "P11", "NO: new session", "b2")
e("CEND", "E1A", "TRUE", "t"); e("CEND", "WAIT", "FALSE", "n"); e("E1A", "E1B"); e("E1B", "E1C"); e("E1C", "ENDN")
go("WAIT", "LOOP", "continue")

SAME = [("DTEMP", "ETEMP"), ("DCOMP", "ECOMP"), ("DAUTH", "EAUTH"), ("DLATCH", "ELATCH"), ("DSAFE", "ESAFE"), ("ESAFE", "DRETRY"),
        ("CF", "AF"), ("CAC", "C205"), ("CCV", "ACV"), ("CKEY", "K1")]
EST = {"n": ("#404040", "solid", 1.2), "y": ("#2E8B2E", "solid", 1.6), "f": ("#C00000", "solid", 1.6),
       "b": ("#2E8B2E", "dashed", 1.3), "b2": ("#2E8B2E", "dashed", 1.3), "t": ("#1F4FD8", "solid", 1.6)}

CHANGES = [
    ("Δ1", "No CP: the EV is detected by CAN ID 500 only. The EVSE transmits its standby frames from power ON, as in your flow."),
    ("Δ2", "Power 750 W: 509 Power = 750 W (was 3000 W)."),
    ("Δ3", "End of charge: ramp down and open the output first; set disable and the unlatch request only when I < 1 A and V <= 60 V "
           "(was: unlatch request before the ramp)."),
    ("Δ4", "Key-ON resume without PP sense: when CAN comes back, check it is the same VIN (a different scooter starts a new session); "
           "the pause ends after a resume window (TBC)."),
    ("Δ5", "Added fault check in the loop: without CP or PP sense a connector pull is only seen as a current collapse. "
           "CAN loss counts only while charging, so the key-ON pause is not an error."),
]
CHECKS = [
    ("?a", "Standby values: the public LECCS V2 reference trace starts with Incompatible = 1 (cleared when the handshake passes) "
           "and Charging disable = 0 (set only after the stop). Your flow has Incomp = 0, Dis = 1."),
    ("?b", "Compatibility fail sets Auth = 001; in V2, 001 means authentication failed. Incompatible = 1 alone may be enough."),
    ("?c", "58.4 V no-load suits a 16-cell LFP pack only; the V900 Rev B documents assume a short-circuit (R3) and insulation test. "
           "Which does the 750 W hardware do?"),
    ("?d", "'EV request for CV': there is no such signal in the V2 CAN database. Which signal?"),
    ("?e", "AC limits 205 / 180 V; the V900 documents use 207 / 176 V (1 s) and 276 V over-voltage."),
    ("?f", "Resume goes straight back to charging (as in your flow). Run the 2.2 safety check again first?"),
    ("?g", "EVSE transmitting with nothing plugged in: no other node ACKs its frames, so the CAN controller goes error-passive and "
           "keeps retransmitting. Use one-shot mode (no auto-retransmit) in standby, or accept error-passive; it recovers when the scooter connects."),
]
OPEN = []


def lab(t):  # graphviz HTML-safe label with line breaks
    return "<" + "<br/>".join(escape(x) for x in t.split("\n")) + ">"


def dot_src():
    L = ['digraph F {',
         ' graph [fontname="Liberation Sans", rankdir=TB, newrank=true, nodesep=0.45, ranksep=0.42, pad=0.4, bgcolor="white", splines=spline, '
         'labelloc=t, labeljust=l, label=<<font point-size="22" color="#1F3864"><b>V900 charging flow - 750 W, CAN-only detection, key-ON resume</b></font>'
         '<br align="left"/><font point-size="11" color="#595959">Your charging Flow.png, box by box, for V900 (no CP, no PP sense) · '
         'Δ = changed, ? = to confirm (see list) · Draft IS 17017-31 V2 Annex EE / FF</font><br align="left"/> >];',
         ' node [fontname="Liberation Sans", fontsize=10, penwidth=1.3];',
         ' edge [fontname="Liberation Sans", fontsize=9, arrowsize=0.7];']
    for i, kind, actor, text, tag in N:
        fc, ec = COL[actor]
        shape = {"box": "box", "dec": "diamond", "ell": "ellipse", "con": "ellipse"}[kind]
        t = text + (("\n[" + tag + "]") if tag else "")
        extra = ', style="filled", fixedsize=false, margin="0.02,0.02", fontsize=9' if kind == "dec" else (', style="filled,dashed", margin="0.04,0.02", fontsize=8.5, fontcolor="#2E8B2E"' if kind == "con" else ', style="filled", margin="0.18,0.08"')
        pen = (', color="#C00000", penwidth=2.2' if "Δ" in tag else (', color="#ED7D31", penwidth=2.2' if tag else f', color="{ec}"'))
        L.append(f' {i} [shape={shape}, fillcolor="{fc}"{pen}{extra}, label={lab(t)}];')
    for a, b, l, st in E:
        c, s, w = EST[st]
        cons = ", constraint=false" if st == "b" else ""
        L.append(f' {a} -> {b} [color="{c}", fontcolor="{c}", style={s}, penwidth={w}{cons}' + (f', label={lab(" " + l + " ")}' if l else "") + '];')
    for a, b in SAME:
        L.append(f' {{rank=same; {a}; {b}}}')
    leg = "".join(f'<tr><td align="left" valign="top"><font color="#C00000"><b>{k}</b></font></td><td align="left">{escape(v)}</td></tr>' for k, v in CHANGES)
    opn = "".join(f'<tr><td align="left" valign="top"><font color="#ED7D31"><b>{k}</b></font></td><td align="left">{escape(v)}</td></tr>' for k, v in CHECKS)
    sw = "".join(f'<td bgcolor="{COL[k][0]}" border="1" color="{COL[k][1]}">&nbsp;{t}&nbsp;</td>' for k, t in
                 (("USER", "User / physical"), ("EV", "2W EV (vehicle / BMS)"), ("IOT", "IoT controller"), ("EVSE", "EVSE (750 W charger)"), ("ERR", "Error / stop")))
    L.append(' LEG [shape=plaintext, fontsize=9.5, label=<<table border="1" color="#999999" cellborder="0" cellspacing="3" cellpadding="3">'
             f'<tr><td colspan="2" align="left"><b>Swimlanes / entities</b></td></tr><tr><td colspan="2"><table border="0" cellspacing="3"><tr>{sw}</tr></table></td></tr>'
             f'<tr><td colspan="2" align="left"><b>Changed from your flow</b> (red border). Everything else is as in your flow.</td></tr>{leg}'
             f'<tr><td colspan="2" align="left"><b>To confirm</b> (orange border, not changed)</td></tr>{opn}</table>>];')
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
    tc = "#C00000" if "Δ" in tag else "#ED7D31"
    stroke = f"strokeColor={tc};strokeWidth=2;" if tag else f"strokeColor={ec};"
    val = escape(text).replace("\n", "<br>") + (f'<br><font color="{tc}"><b>[{escape(tag)}]</b></font>' if tag else "")
    fs = 9 if kind == "dec" else 10
    cells.append(f'<mxCell id="{nm}" value="{attr(val)}" style="{STY[kind]}fillColor={fc};{stroke}fontSize={fs};fontFamily=Helvetica;" vertex="1" parent="1">'
                 f'<mxGeometry x="{x - w / 2:.0f}" y="{H - y - h / 2:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
# legend as a text block
leg_html = "<b>Changed from your flow</b> (red border). Everything else is as in your flow.<br>" + "<br>".join(f'<font color="#C00000"><b>{k}</b></font> {escape(v)}' for k, v in CHANGES) \
           + "<br><br><b>To confirm</b> (orange border, not changed)<br>" + "<br>".join(f'<font color="#ED7D31"><b>{k}</b></font> {escape(v)}' for k, v in CHECKS)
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
