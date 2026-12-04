# -*- coding: utf-8 -*-
"""V900 signal timing diagram per state (A ... E1), in the style of the team's sheet, including a key-ON pause / resume.
One drawing model -> PNG (matplotlib) + editable draw.io. Usage: timing_v900.py OUTDIR"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from xml.sax.saxutils import escape

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
def attr(s): return escape(s, {'"': "&quot;"})

# ------------------------------------------------------------------ columns (states) and phases
COLS = ["A", "B1", "B2", "B2\nauth", "B3", "B4", "D1", "D2", "D3", "D4\n(key ON)", "PAUSE\n(CAN off)", "RESUME\nB3-B4-D1-D2", "D3", "D4", "E1\n(key ON)", "A"]
PHASES = [(0, 1, "Standby", "#F2F2F2"), (1, 8, "Initialization", "#DCE6F2"), (8, 9, "Energy\ntransfer", "#E2EFDA"),
          (9, 12, "Key-ON pause and resume (no re-auth)", "#FFF2CC"), (12, 13, "Energy\ntransfer", "#E2EFDA"),
          (13, 15, "De-initialization", "#FCE4D6"), (15, 16, "Standby", "#F2F2F2")]
NC = len(COLS)

# ------------------------------------------------------------------ signals: (label, source, kind, data)
# kind "d": digital, data = list of (x0, x1, text) high segments; "m": multi-level, data = list of (x0, x1, level 0..2, text)
# kind "na": not fitted; "a": analogue, data = list of (x, value 0..1); SILENT = charger not transmitting
NOTX = 0
SILENT = []
SIG = [
    ("Control Pilot (CP)", "contact 6", "na", "Not fitted in V900 (deviation D-01). Detection is by CAN only."),
    ("Proximity Pilot (PP)", "scooter PP-Detect only", "d", [(1.0, 14.85, "Plugged: scooter sees PP-R 150 Ω (charger has no PP sense)")]),
    ("Scooter key", "user", "d", [(9.0, 11.0, "Key ON (pause)"), (14.35, 16, "Key ON (ride)")]),
    ("EV CAN messages", "500H-505H, 580H-58AH", "d", [(1.05, 9.6, "CAN on (EV heartbeat, 100 ms) - starts when connected"),
                                                      (11.05, 14.85, "CAN back after key OFF (VIN re-sent)")]),
    ("EVSE CAN messages", "508H-50AH, 584H-587H", "d", [(0, 16, "CAN on from power ON (EVSE heartbeat, standby values) - continues through the pause and after the session")]),
    ("Charging session", "charger / IoT", "d", [(1.1, 15.0, "Session active (VIN, kWh kept through the pause)")]),
    ("requested_charging_mode", "503H ev_param_4 · B0 b0", "d", [(2.0, 9.6, "1 (DC)"), (11.05, 14.85, "1 (DC)")]),
    ("ev_incompatibility", "508H se_param_1 · B0 b2", "m", [(0, 16, 0, "0 (your flow) - the LECCS reference trace has 1 until the handshake passes (check ?a)")]),
    ("ev_authentication_status", "508H se_param_1 · B0 b4-6", "m", [(0, 3.0, 0, "000 (standby / pending)"), (3.0, 3.85, 1, "011 in progress"),
                                                 (3.85, 15.0, 2, "010 success (kept: no re-auth on resume)"), (15.0, 16, 0, "000")]),
    ("ev_connector_latch_status", "503H ev_param_4 · B0 b1 (scooter)", "d", [(4.35, 14.55, "1 (latched) - through the pause and after full charge, until key ON")]),
    ("ev_charging_enabled", "500H ev_param_1 · B1 b0", "d", [(5.3, 9.3, "1 (enabled)"), (11.35, 13.25, "1")]),
    ("ev_charging_stop_control", "500H ev_param_1 · B1 b3", "d", [(9.0, 9.6, "1 (key ON)"), (13.0, 13.9, "1")]),
    ("evse_charging_disable", "508H se_param_1 · B1 b5", "d", [(0, 7.0, "1 (standby, your flow; see note 5)"), (14.0, 16, "1")]),
    ("ev_supply_equipment_ready", "508H se_param_1 · B1 b3", "d", [(7.0, 9.6, "1 (ready)"), (11.75, 13.1, "1")]),
    ("ev_supply_equipment_status", "508H se_param_1 · B1 b1", "d", [(8.0, 9.0, "1 (charging)"), (12.0, 13.0, "1 (charging)")]),
    ("ev_supply_equipment_stop_control", "508H se_param_1 · B1 b0", "d", [(9.0, 9.5, "1"), (13.0, 13.9, "1")]),
    ("safe_to_unlatch_connector", "50AH se_param_4 · B0 b2", "d", [(0, 7.0, "1 (Unlatch = 1 in standby)"), (9.5, 11.75, "1 (I < 1 A, V <= 60 V)"), (14.0, 16, "1")]),
    ("request_to_unlock_latch", "508H se_param_1 · B1 b7", "m", [(0, 16, 0, "0 throughout: the charger never asks to unlock; the scooter unlatches at key ON")]),
    ("Charger output", "charger (750 W)", "m", [(0, 6.0, 0, ""), (6.0, 7.0, 1, "58.4 V no-load"), (7.0, 9.5, 2, "on"), (9.5, 11.45, 0, ""),
                                               (11.45, 11.75, 1, ""), (11.75, 13.4, 2, "on (after D1 / D2 re-check)")]),
    ("dc_output_current", "509H se_param_2 (≤ 750 W, ≤ 20 A)", "a", [(0, 0), (8.0, 0), (8.3, 1.0), (9.0, 1.0), (9.3, 0), (12.0, 0), (12.25, 0.75), (12.45, 0.75),
                                                       (13.0, 0.2), (13.3, 0), (16, 0)]),
]
NOTES = ["Not to scale: each column is one state; edges inside a column show the order of events.",
         "Key ON (your flow): the scooter sets ev_charging_stop_control = 1 and ramps down at 200 A/s; its charging CAN then stops "
         "(your flow waits for 'EV CAN back in bus'). The EVSE keeps transmitting (ev_supply_equipment_ready = 0) and keeps the session.",
         "Key OFF: the scooter's CAN comes back with the VIN. Same VIN -> re-enters at latching (B3), permission (B4), safety check (D1) "
         "and start (D2) without re-authentication (as on your State Machine page). A different VIN -> new session.",
         "The EVSE transmits from power ON (your flow). With nothing plugged in, no node ACKs its frames: use one-shot mode or "
         "accept error-passive in standby (check ?g). Error states are not shown (see the charging flow).",
         "evse_charging_disable follows your flow (1 in standby, 0 when ev_supply_equipment_ready = 1). The public LECCS V2 reference trace keeps it 0 until the stop (check ?a).",
         "Full charge (battery_soc = 100 %): output off, safe_to_unlatch_connector = 1, but request_to_unlock_latch = 0; the connector stays latched until the user turns the key ON.",
         "requested_charging_mode (503H): 1 = DC in the DBC and the reference trace. '0 = DC' in your sheet is the charger's charging_mode bit (50AH), not 503H.",
         "Signal names as in the LECCS repo DBC IS_17017_31_Updated.dbc (message names: 500H ev_param_1, 503H ev_param_4, 508H se_param_1, 509H se_param_2, 50AH se_param_4)."]
EVSE_ROWS = {"EVSE CAN messages", "Charging session", "ev_incompatibility", "ev_authentication_status", "evse_charging_disable", "ev_supply_equipment_ready",
             "ev_supply_equipment_status", "ev_supply_equipment_stop_control", "safe_to_unlatch_connector", "request_to_unlock_latch"}

# ------------------------------------------------------------------ geometry (inches)
LW, SW = 2.75, 2.05             # label column, source column
CW = 1.05                       # state column width
RH = 0.52                       # row height
HDR1, HDR2 = 0.45, 0.42         # phase row, state row
X0 = LW + SW
W = X0 + NC * CW + 0.2
NR = len(SIG)
TOPPAD, TITLE = 0.25, 0.75
H = TOPPAD + TITLE + HDR1 + HDR2 + NR * RH + 0.25 + len(NOTES) * 0.24 + 0.3

ops = []  # drawing model
def rect(x, y, w, h, fc="none", ec="#7F7F7F", lw=0.8, ls="-", z="bottom"): ops.append(("rect", x, y, w, h, fc, ec, lw, ls, z))
def line(pts, c="#1F3864", lw=1.6, ls="-"): ops.append(("line", pts, c, lw, ls))
def text(x, y, s, fs=8, c="#262626", ha="left", va="center", bold=False, italic=False): ops.append(("text", x, y, s, fs, c, ha, va, bold, italic))
def cx(xc): return X0 + xc * CW

ytop = H - TOPPAD
text(0.15, ytop - 0.18, "V900 signal timing per state - 750 W, CAN-only detection, key-ON pause and resume", 17, "#1F3864", bold=True)
text(0.15, ytop - 0.52, "Draft IS 17017-31 V2 Annex EE / FF states and frames · V900 Rev B hardware (no CP, no PP sense) · companion to V900_Charging_Flow", 9.5, "#595959")
y = ytop - TITLE
# header
rect(0, y - HDR1 - HDR2, LW + SW, HDR1 + HDR2, "#D9D9D9", "#595959", 1.0)
text(0.12, y - (HDR1 + HDR2) / 2, "Signal / parameter", 10.5, bold=True)
text(LW + 0.08, y - (HDR1 + HDR2) / 2, "CAN frame / source", 10.5, bold=True)
for a, b, s, c in PHASES:
    rect(cx(a), y - HDR1, (b - a) * CW, HDR1, c, "#595959", 1.0)
    text(cx((a + b) / 2), y - HDR1 / 2, s, 9, ha="center", bold=True)
for i, s in enumerate(COLS):
    rect(cx(i), y - HDR1 - HDR2, CW, HDR2, "#F2F2F2", "#595959", 0.8)
    text(cx(i + 0.5), y - HDR1 - HDR2 / 2, s, 8.5, ha="center", bold=True, c="#C00000" if ("PAUSE" in s or "key" in s) else "#262626")
y -= HDR1 + HDR2
ybody_top = y
# rows
for r, (lab, src, kind, data) in enumerate(SIG):
    y0 = y - RH
    fc = "#FFFFFF" if r % 2 == 0 else "#FAFAFA"
    rect(0, y0, LW, RH, "#EEF2F8", "#595959", 0.8); rect(LW, y0, SW, RH, "#F7F7F7", "#595959", 0.8)
    rect(X0, y0, NC * CW, RH, fc, "#595959", 0.8)
    text(0.1, y0 + RH / 2, lab, 9.5, bold=True); text(LW + 0.08, y0 + RH / 2, src, 7.8, "#404040")
    lo, hi = y0 + 0.1, y0 + RH - 0.13
    if lab in EVSE_ROWS:
        for s0, s1 in SILENT:
            rect(cx(s0), y0 + 0.02, (s1 - s0) * CW, RH - 0.04, "#E7E6E6", "none", 0, "top")
    if kind == "na":
        rect(X0 + 0.02, y0 + 0.06, NC * CW - 0.04, RH - 0.12, "#EDEDED", "#BFBFBF", 0.6, "--")
        text(cx(NC / 2), y0 + RH / 2, data, 8.5, "#7F7F7F", ha="center", italic=True)
    elif kind == "d":
        pts = [(cx(0 if lab not in EVSE_ROWS else NOTX), lo)]
        for a, b, s in data:
            pts += [(cx(a), lo), (cx(a), hi), (cx(b), hi), (cx(b), lo)]
        pts.append((cx(NC), lo))
        line(pts)
        for a, b, s in data:
            text(cx(a) + 0.05, hi - 0.1, s, 7.3, "#1F3864")
    elif kind == "m":
        lv = [lo, (lo + hi) / 2, hi]
        pts = []
        for a, b, l, s in data:
            pts += [(cx(a), lv[l]), (cx(b), lv[l])]
        pts += [(cx(data[-1][1]), lo), (cx(NC), lo)]
        line(pts)
        for a, b, l, s in data:
            if not s: continue
            if l == 2: text(cx(a) + 0.05, lv[l] - 0.1, s, 7.3, "#1F3864")
            else: text(cx(a) + 0.05, lv[l] + 0.07, s, 7.3, "#1F3864", va="bottom")
    elif kind == "a":
        line([(cx(x), lo + v * (hi - lo)) for x, v in data], "#C00000", 1.8)
        text(cx(9.35) + 0.05, (lo + hi) / 2, "14.6 A @ 51.2 V (CC); ramp-down 200 A/s at key ON", 7.2, "#C00000")
        text(cx(13.3) + 0.05, (lo + hi) / 2, "CV taper, then end of charge", 7.2, "#C00000")
    y = y0
ybody_bot = y
# state grid lines (dashed) over the body
for i in range(1, NC):
    line([(cx(i), ybody_top), (cx(i), ybody_bot)], "#9E9E9E", 0.6, "--")
# notes
yn = ybody_bot - 0.3
text(0.12, yn, "Notes", 9.5, bold=True)
for k, s in enumerate(NOTES):
    text(0.12, yn - 0.24 * (k + 1), f"{k + 1}. {s}", 8.2, "#404040")

# ------------------------------------------------------------------ render PNG
plt.rcParams["font.family"] = "Liberation Sans"
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
for o in ops:
    if o[0] == "rect":
        _, x, y_, w, h, fc, ec, lw, ls, z = o
        ax.add_patch(Rectangle((x, y_), w, h, fc=fc, ec=ec, lw=lw, ls="--" if ls == "--" else "-", zorder=3.5 if z == "top" else 1, alpha=0.9 if z == "top" else 1))
    elif o[0] == "line":
        _, pts, c, lw, ls = o
        xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw, ls=(0, (4, 3)) if ls == "--" else "-", zorder=3, solid_joinstyle="miter")
    else:
        _, x, y_, s, fs, c, ha, va, b, it = o
        ax.text(x, y_, s, fontsize=fs, color=c, ha=ha, va=va, weight="bold" if b else "normal", style="italic" if it else "normal", zorder=4, linespacing=1.15)
fig.savefig(os.path.join(OUT, "V900_Signal_Timing.png"), dpi=130, facecolor="white")

# ------------------------------------------------------------------ draw.io export (1 in = 96 px)
S = 96
def X(v): return round(v * S)
def Y(v): return round((H - v) * S)
cells = []; k = 0
for o in ops:
    k += 1
    if o[0] == "rect":
        _, x, y_, w, h, fc, ec, lw, ls, z = o
        st = (f"rounded=0;html=1;fillColor={'none' if fc == 'none' else fc};strokeColor={'none' if ec == 'none' else ec};strokeWidth={lw};"
              + ("dashed=1;" if ls == "--" else "") + ("opacity=90;" if z == "top" else ""))
        cells.append(f'<mxCell id="c{k}" value="" style="{st}" vertex="1" parent="1"><mxGeometry x="{X(x)}" y="{Y(y_ + h)}" width="{X(w)}" height="{round(h * S)}" as="geometry"/></mxCell>')
    elif o[0] == "line":
        _, pts, c, lw, ls = o
        p0, p1 = pts[0], pts[-1]
        mid = "".join(f'<mxPoint x="{X(px)}" y="{Y(py)}"/>' for px, py in pts[1:-1])
        st = f"endArrow=none;html=1;rounded=0;strokeColor={c};strokeWidth={lw};" + ("dashed=1;" if ls == "--" else "")
        cells.append(f'<mxCell id="c{k}" value="" style="{st}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                     f'<mxPoint x="{X(p0[0])}" y="{Y(p0[1])}" as="sourcePoint"/><mxPoint x="{X(p1[0])}" y="{Y(p1[1])}" as="targetPoint"/>'
                     + (f'<Array as="points">{mid}</Array>' if mid else "") + '</mxGeometry></mxCell>')
    else:
        _, x, y_, s, fs, c, ha, va, b, it = o
        lines = s.split("\n"); w = max(len(l) for l in lines) * fs * 0.62 / 72 + 0.1; h = len(lines) * fs * 1.35 / 72
        xl = x - w / 2 if ha == "center" else x
        yt = y_ + h / 2 if va == "center" else (y_ + h if va == "bottom" else y_)
        fsx = round(fs * S / 72)
        st = (f"text;html=1;whiteSpace=nowrap;align={ha};verticalAlign=middle;fontSize={fsx};fontColor={c};fontFamily=Helvetica;spacing=0;"
              + ("fontStyle=1;" if b else ("fontStyle=2;" if it else "")))
        cells.append(f'<mxCell id="c{k}" value="{attr(escape(s).replace(chr(10), "<br>"))}" style="{st}" vertex="1" parent="1">'
                     f'<mxGeometry x="{X(xl)}" y="{Y(yt)}" width="{X(w)}" height="{round(h * S)}" as="geometry"/></mxCell>')
doc = ('<mxfile host="app.diagrams.net"><diagram name="V900 signal timing" id="v900timing"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')
open(os.path.join(OUT, "V900_Signal_Timing.drawio"), "w", encoding="utf-8").write(doc)
print("ok", len(SIG), "signals,", len(cells), "draw.io cells")
