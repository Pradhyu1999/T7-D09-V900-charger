# -*- coding: utf-8 -*-
"""V900 hierarchical state machine in the team's draw.io style (blue state containers, white sub-states, labelled transitions),
with Draft IS 17017-31 V2 CAN messages on every sub-state and transition. One layout model -> PNG (matplotlib) + draw.io.
Line markers inside boxes: '§' = LECCS CAN (blue mono), '¤' = internal IoT -> charger-module command (purple), '?' = to confirm (orange).
Usage: statemachine_v900.py OUTDIR"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse
from xml.sax.saxutils import escape

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
def attr(s): return escape(s, {'"': "&quot;"})

BLUE, BLUE_EC, CANC, INTC, CHKC, RED, GRN, DK = "#2C6DB8", "#1F4E79", "#1F4FD8", "#7030A0", "#C55A11", "#C00000", "#2E8B2E", "#262626"
W, H = 2920, 1960
items = []          # ("box", id, parent, x, y, w, h, text, kind) | ("edge", id, pts, color, dashed, src, dst) | ("label", x, y, w, text, color, align) | ("bubble", ...)
boxes = {}

def container(cid, x, y, w, title, subs, gap=18, top=56, pad=20):
    """subs: list of rows; a row is a list of (sid, h, text) placed side by side"""
    yy = y + top
    placed = []
    for row in subs:
        n = len(row); bw = (w - 2 * pad - (n - 1) * 14) / n; rh = max(h for _, h, _ in row)
        for k, (sid, h, text) in enumerate(row):
            bx = x + pad + k * (bw + 14)
            placed.append((sid, bx, yy, bw, h, text))
        yy += rh + gap
    hgt = yy - y + pad - gap + 4
    items.append(("box", cid, None, x, y, w, hgt, title, "cont"))
    boxes[cid] = (x, y, w, hgt)
    for sid, bx, by, bw, bh, text in placed:
        items.append(("box", sid, cid, bx, by, bw, bh, text, "sub"))
        boxes[sid] = (bx, by, bw, bh)
    return hgt

def edge(pts, color=DK, dashed=False, src=None, dst=None):
    items.append(("edge", f"e{len(items)}", pts, color, dashed, src, dst))

def label(x, y, w, text, color=DK, align="center", fs=10, bold=True):
    items.append(("label", x, y, w, text, color, align, fs, bold))

def bubble(bid, x, y, w, h, text):
    items.append(("bubble", bid, x, y, w, h, text)); boxes[bid] = (x, y, w, h)

def down_arrows(ids):
    for a, b in zip(ids, ids[1:]):
        ax_, ay, aw, ah = boxes[a]; bx, by, bw, bh = boxes[b]
        edge([(ax_ + aw / 2, ay + ah), (ax_ + aw / 2, by)], DK, False, a, b)

# ------------------------------------------------------------------ states
LX, LW, IX, IW, CX, CW, SX, SW = 40, 500, 820, 600, 1760, 560, 2400, 250
TOP = 150
hS = container("STBY", LX, TOP, LW, "Standby State (A)", [
    [("S1", 52, "Power ON\nAC power available? · self-test")],
    [("S2", 122, "Standby - EVSE transmits first\n§508 (100 ms): Err=0 Incomp=0 WaitAuth=1 Auth=000\n§            Stop=0 Stat=0 Rdy=0 Dis=1 UnlockReq=0\n"
                 "§509: Protocol=1 (B0) · Power=15 -> 750 W (B1) · 510: Vctrl=0 (B0.1)\n§50A: DCcap=1 (B0.1) SafeToUnlatch=1 (B0.2) Mode=0 DC (B0.3) faults=0\n§584-587 (1 s): EVSE ID / protocol ID")],
    [("S3", 66, "Wait for EV\nno 500 frame · no CP, no PP sense\n?g: alone on the bus, no frame is ACKed")],
])
hI = container("INIT", IX, TOP, IW, "Initializing State (B1, B2, B3, B4, D1, D2)", [
    [("B1", 124, "EV detected (B1)\nEV connected: its PP-Detect sees the plug, it starts 500-503\n§501: Protocol=1 (B0) · 503: ReqMode=1 DC (B0.0), Latch=0 (B0.1)\n"
                 "§588-58A: VIN, 17 chars · 580-583: EV ID / protocol ID\n§EVSE keeps 508/509/510/50A from standby · 509 Power=15 (750 W)\ncharger temp < threshold?")],
    [("B2", 124, "Compatibility and authentication (B2)\ncompatible within 6 s · authenticated within 60 s\n§508: Auth = 011 while checking (B0.4-6)\n"
                 "§compatible: 501 B0=1 · 503 B0.0=1 · 500 B6-7 <= 508 B2-3\n§-> 508 Incomp=0 (B0.2) · confirmed V limit (B6-7) · Auth=010")],
    [("B3", 106, "Latching (B3)\nscooter drives the latch; charger waits 5 s for the status on CAN\n§508: Auth = 010 (B0.4-6) · 503: Latch = 1 (B0.1)\nkey-OFF resume enters here (same VIN, no re-auth)")],
    [("B4", 106, "EV permission check (B4)\nEV charging enabled AND no EVSE fault\n§500: Charging enabled = 1 (B1.0) · 508: Err = 0 (B0.0)\n"
                 "§508 Dis stays 1 here; it goes to 0 in D2\nfault-recovered re-entry comes here")],
    [("D1", 124, "Safety checks (D1) - EV contactor open\nturn on 58.4 V OCV · SCD test, up to 3 tries\n§500: ReqDCCurrent = 0 A (B2-3) · 50A: SafeToUnlatch = 1 (B0.2)\n"
                 "short circuit (E207) · insulation (E208) · polarity (E211)\n¤internal command that switches the 58.4 V test: TBC\n?c: 58.4 V suits a 16-cell LFP pack only")],
    [("D2", 124, "Start (D2)\nEV closes its contactor · output within ±x V of 505 in y s (TBC)\n§505: BMS voltage (B0-1) · 500: ReqDCCurrent = 0 A\n"
                 "§508: Dis = 0 (B1.5) · Rdy = 1 (B1.3) -> Stat = 1 (B1.1)\n§50A: SafeToUnlatch = 0 (B0.2)\nno voltage match in y s -> Fault")],
])
hC = container("CHG", CX, TOP, CW, "Charging State (D3)", [
    [("C0", 120, "Power flow (D3) - 50 ms monitoring loop\n§500: ReqDCCurrent (B2-3, 0.1 A) · DCVoltageTarget (B4-5)\n§505: BMS V (B0-1) · BMS I (B2-3) · 501: SoC (B1)\n"
                 "§509: Vout (B2-3) · Iout (B4-5) · AvailPower = 15 (B1)\n§508: AvailDCCurrent (B4-5) · Stat = 1 (B1.1)")],
    [("CC", 74, "CC mode\n¤Charger_CtrlMode = 0x01\n§I = 500 ReqDCCurrent"),
     ("CV", 74, "CV mode (EV requests CV)\n§502 B0.0 = 1 -> 510 B0.1 = 1\n¤Charger_CtrlMode = 0x02")],
    [("DR", 90, "Derating (AC < 205 V) / cut off (AC < 180 V)\n§508 AvailDCCurrent (B4-5) and 509 AvailPower (B1) reduced\n"
                 "§< 180 V: 50A ACInputUnderVoltage = 1 (B2.3), 508 Malfunction = 1 (B0.1)")],
])
PY = TOP + hC + 150
hP = container("PAUSE", CX, PY, CW, "Paused State (key ON)", [
    [("P1", 118, "Key ON - EV stops charging\n§500: Stop = 1 (B1.3) · ReqDCCurrent -> 0 · Enabled = 0 (B1.0)\n§508: Stop = 1 (B1.0) · Stat = 0 (B1.1) · Rdy = 0 (B1.3)\n"
                 "ramp-down 200 A/s\n¤Charger_OpReq = 0x02 (disable)")],
    [("P2", 104, "Waiting for key OFF\nEV CAN stops; EVSE keeps transmitting; session (VIN, kWh) kept\n§508: Auth stays 010 · 50A: SafeToUnlatch = 1 (I < 1 A)\n"
                 "?h: EV sets 500 B1.5 comm toggle before it stops CAN?")],
])
DY = PY + hP + 150
hD = container("DEINIT", CX, DY, CW, "De-initializing State (D4, E1)", [
    [("E1a", 80, "Ramp-down (D4) >= 100 A/s\n§508: Stop = 1 (B1.0) · AvailDCCurrent -> 0 (B4-5)\n¤Charger_CtrlMode = 0x03 (charge complete)")],
    [("E1b", 62, "Open output (D4)\n§508: Stat = 0 (B1.1) · Rdy = 0 (B1.3)")],
    [("E1c", 92, "Charge complete - latched until key ON (E1)\n§508: Dis = 1 (B1.5) · UnlockReq = 0 (B1.7): no unlock request\n§50A: SafeToUnlatch = 1 (B0.2) once I < 1 A, V <= 60 V")],
    [("E1d", 76, "Key ON -> scooter unlatches (it drives the latch)\n§503: Latch = 0 (B0.1) · 500: Enabled = 0 (B1.0)")],
])
FY = TOP + hS + 170
hF = container("FAULT", LX, FY, LW, "Fault State (E2 / E3)", [
    [("Fa", 128, "E2 - recoverable (auto-recover)\n§high temp 50A B1.4 · AC under / over-voltage 50A B2.3 / B2.2\n§rectifier overload 50A B1.0 · CAN lost while charging 50A B1.5\n"
                 "handshake / auth / latch timeouts\n?proposed split - confirm")],
    [("Fb", 128, "E3 - non-recoverable (shut down)\n§SCD fail x3 50A B1.6 · insulation 508 B0.0 + B0.1\n§DC over-voltage 50A B1.2 · DC over-current 50A B1.1\n"
                 "§earth fault 50A B2.4 · EV error 500 B0.0-5 / 503 B0.2-4\ncurrent collapse / pull under load (E308)")],
    [("Fc", 88, "On any fault\n§508: Err = 1 (B0.0) charger side / Malfunction = 1 (B0.1) supply side\n§50A: matching fault bit · output off <= 30 ms (emergency) or ramp 200 A/s")],
])
hX = container("SHUT", SX, TOP, SW, "Shutdown State", [
    [("X1", 128, "Output off\nwaits for power cycle / service\n§508: Err = 1 (B0.0)\n§508: Stop = 1 (B1.0)\n¤Charger_OpReq = 0x03")],
])
down_arrows(["S1", "S2", "S3"]); down_arrows(["B1", "B2", "B3", "B4", "D1", "D2"])
down_arrows(["P1", "P2"]); down_arrows(["E1a", "E1b", "E1c", "E1d"])
x0, y0, w0, h0 = boxes["C0"]; xc, yc, wc, hc = boxes["CC"]; xv, yv, wv, hv = boxes["CV"]; xd, yd, wd, hd = boxes["DR"]
edge([(xc + wc / 2, y0 + h0), (xc + wc / 2, yc)], DK, False, "C0", "CC"); edge([(xv + wv / 2, y0 + h0), (xv + wv / 2, yv)], DK, False, "C0", "CV")
edge([(xc + wc, yc + hc / 2), (xv, yv + hv / 2)], DK, False, "CC", "CV")
edge([(xd + wd / 2, yc + hc), (xd + wd / 2, yd)], DK, True, "CC", "DR")

def B(i): return boxes[i]
sx, sy, sw, sh = B("STBY"); ix, iy, iw, ih = B("INIT"); cx, cy, cw, ch = B("CHG"); px_, py_, pw, ph = B("PAUSE")
dx, dy, dw, dh = B("DEINIT"); fx, fy, fw, fh = B("FAULT"); xx, xy, xw, xh = B("SHUT")
gapL = (sx + sw, ix); gapR = (ix + iw, cx)

# ------------------------------------------------------------------ transitions
GW = gapL[1] - gapL[0]
b1x, b1y, b1w, b1h = B("B1"); b2x, b2y, b2w, b2h = B("B2"); b3x, b3y, b3w, b3h = B("B3"); b4x, b4y, b4w, b4h = B("B4")
d1x, d1y, d1w, d1h = B("D1"); d2x, d2y, d2w, d2h = B("D2")
# Standby -> B1
yA = b1y + 22
edge([(sx + sw, yA), (b1x, yA)], DK, False, "STBY", "B1")
label(gapL[0] + 10, yA - 48, GW - 20, "EV connected:\nfirst 500 frame received")
# B1 / B2 / B3 -> Standby (start-up failures)
yB1 = b1y + b1h - 18
edge([(b1x, yB1), (sx + sw, yB1)], RED, False, "B1", "STBY")
label(gapL[0] + 10, yB1 - 62, GW - 20, "Charging system error = 1 (508 B0.0)\n§high temp: 50A B1.4 (wait 1 s)\n§handshake 6 s: E305", RED)
yB2 = b2y + b2h / 2 + 10
edge([(b2x, yB2), (sx + sw, yB2)], RED, False, "B2", "STBY")
label(gapL[0] + 10, yB2 - 48, GW - 20, "§Auth = 001 (508 B0.4-6): I603\n§Incomp = 1 (508 B0.2): E306", RED)
yB3 = b3y + b3h / 2
xB3 = gapL[0] + 60
edge([(b3x, yB3), (xB3, yB3), (xB3, sy + sh - 30), (sx + sw, sy + sh - 30)], RED, False, "B3", "STBY")
label(xB3 + 10, yB3 + 8, gapL[1] - xB3 - 30, "Latch failure: no 503 B0.1 = 1 in 5 s\nCharging system error = 1 (508 B0.0)", RED, "left")
# any sub-state -> Standby (bubble)
yAny = b4y + 30
bubble("GSI", gapL[0] + 60, yAny - 22, 150, 44, "to Standby (A)")
edge([(ix, yAny), (gapL[0] + 210, yAny)], RED, True, "INIT", "GSI")
label(gapL[0] + 10, yAny + 28, GW - 20, "from any sub-state:\nEV CAN lost (no 500 for 1.2 s)\n§or EV stop: 500 B1.3 = 1 / B1.0 = 0", RED)
# D1 -> Fault
yC = d1y + d1h / 2 + 6
edge([(d1x, yC), (fx + fw, yC)], RED, False, "D1", "FAULT")
label(gapL[0] + 10, yC + 8, GW - 20, "safety check failed 3x\n§50A SCD fail = 1 (B1.6) · 508 Err = 1\nE207 / E208 / E211, output off,\ndischarge <= 60 V, no energising", RED)
# any fault during setup -> Fault
yS = d2y + d2h / 2 + 20
edge([(ix, yS), (fx + fw, yS)], RED, False, "INIT", "FAULT")
label(gapL[0] + 10, yS + 8, GW - 20, "fault during setup:\nover-temp, AC, earth fault,\n§no voltage match (50A B1 / B2)", RED)
# Fault -> B4 (recovered)
yD = fy + fh - 60
bubble("GB4", gapL[0] + 40, yD - 22, 200, 44, "to B4 (permission)")
edge([(fx + fw, yD), (gapL[0] + 40, yD)], GRN, False, "FAULT", "GB4")
label(gapL[0] + 10, yD + 28, GW - 20, "Charging system error = 0\n(fault recovered) & 500 still\nreceived & latch = 1 (503 B0.1)", GRN)
# Fault -> Standby
xE = sx + 120
edge([(xE, fy), (xE, sy + sh)], GRN, False, "FAULT", "STBY")
label(xE + 12, sy + sh + 28, 330, "fault cleared & EV gone\n(no 500 for 1.2 s)", GRN, "left")
# D2 -> Charging
xF = cx - 70; yF1 = d2y + d2h / 2 - 10; yF2 = cy + ch - 50
edge([(d2x + d2w, yF1), (xF, yF1), (xF, yF2), (cx, yF2)], DK, False, "D2", "CHG")
label(gapR[0] + 150, yF2 + 18, xF - gapR[0] - 160, "D2 done & Fault == 0\n§508 Rdy = 1 (B1.3)\n§508 Stat = 1 (B1.1)\n¤Charger_OpReq = 0x01\n¤CtrlMode = 0x01 / 0x02\n(CC / CV), 100 ms", DK, "right")
# Paused -> B3 (resume)
xR = gapR[0] + 70; yR = py_ + ph - 50
edge([(cx, yR), (xR, yR), (xR, b3y + b3h / 2), (b3x + b3w, b3y + b3h / 2)], GRN, False, "PAUSE", "B3")
label(xR + 10, yR + 10, cx - xR - 20, "resume: key OFF & EV CAN back (500)\n§& same VIN (588-58A)\nskip B2 (no re-auth), re-check latch,\nthen B4, D1, D2\n¤Charger_OpReq = 0x01", GRN, "left")
# Charging -> Fault (bubble)
yG = cy + 95
bubble("GF", cx - 190, yG - 22, 150, 44, "to Fault State")
edge([(cx, yG), (cx - 40, yG)], RED, False, "CHG", "GF")
label(cx - 250, yG + 28, 240, "fault while charging\n(F1-F23, see Fault State)", RED, "right")
# Charging -> Paused
xH1 = cx + 120
edge([(xH1, cy + ch), (xH1, py_)], DK, False, "CHG", "PAUSE")
label(xH1 + 10, cy + ch + 20, 260, "Key ON\n§500 B1.3 Stop = 1\n¤Charger_OpReq = 0x02", DK, "left")
# Paused -> Standby (bubble)
yJ = py_ + 70
bubble("GS1", cx + cw + 50, yJ - 22, 150, 44, "to Standby (A)")
edge([(cx + cw, yJ), (cx + cw + 50, yJ)], RED, False, "PAUSE", "GS1")
label(cx + cw + 20, yJ + 28, 215, "resume window expired (TBC)\nor a different VIN", RED, "left")
# Charging -> De-initializing (right side)
xK = cx + cw + 260
yK1 = xy + xh + 40; yK2 = dy + 60
edge([(cx + cw, yK1), (xK, yK1), (xK, yK2), (cx + cw, yK2)], DK, False, "CHG", "DEINIT")
label(xK + 12, yK1 + 300, 260, "End of charge\n100 % SoC (501 B1)\nor < 1 A at 60 V for 1 min\n§or EV 500 B1.3 Stop = 1\n§or app stop (I601, 508 B1.0)\n¤Charger_CtrlMode = 0x03\n(charge complete)", DK, "left")
# De-initializing -> Standby (bubble)
yL = dy + dh + 40
bubble("GS2", cx + cw / 2 - 75, yL, 150, 44, "to Standby (A)")
edge([(cx + cw / 2, dy + dh), (cx + cw / 2, yL)], GRN, False, "DEINIT", "GS2")
label(cx + cw / 2 + 85, yL - 6, 330, "key ON -> unlatched (503 B0.1 = 0) -> unplugged\nEV CAN stops; standby frames continue", GRN, "left")
# any -> Shutdown
yM = TOP - 40
edge([(ix + iw / 2, iy), (ix + iw / 2, yM), (xx + xw / 2, yM), (xx + xw / 2, xy)], RED, False, "INIT", "SHUT")
label(ix + iw / 2 + 20, yM - 24, 1100, "from any state: Non-recoverable fault == 1 (E3)  OR  Charger_OpReq == 0x03 (shut-down), 100 ms", RED, "left")
# Fault (E3) -> Shutdown via bubble
bubble("GX", fx, fy + fh + 30, 170, 44, "to Shutdown State")
edge([(fx + 85, fy + fh), (fx + 85, fy + fh + 30)], RED, False, "FAULT", "GX")
label(fx + 185, fy + fh + 34, 300, "E3 non-recoverable", RED, "left")

# ------------------------------------------------------------------ legend
LY = max(fy + fh + 110, iy + ih + 60)
LEG = ("Legend\n"
       "blue box = state (Annex EE states in brackets) · white box = sub-state · arrows: black = normal, red = fault / failure, green = recovery / resume\n"
       "§blue mono = Draft IS 17017-31 V2 CAN (frame byte.bit), e.g. 508 B0.4-6 = byte 0, bits 4-6 of ID 0x508\n"
       "¤purple = internal command IoT controller -> charger module (from your diagram; its frame ID is internal, not in the draft)\n"
       "?orange = to confirm\n"
       "EVSE transmits 508 / 509 / 510 / 50A every 100 ms and 584-587 every 1 s from power ON; the EV sends 500-505 and 580-58A when connected.")
LGW = cx - 60 - LX
items.append(("box", "LEG", None, LX, LY, LGW, 150, LEG, "legend")); boxes["LEG"] = (LX, LY, LGW, 150)
H = int(max(LY + 170, dy + dh + 120))

# ------------------------------------------------------------------ text helpers
def lines_of(text):
    out = []
    for ln in text.split("\n"):
        if ln.startswith("§"): out.append((ln[1:], CANC, "mono"))
        elif ln.startswith("¤"): out.append((ln[1:], INTC, "sans"))
        elif ln.startswith("?"): out.append((ln, CHKC, "sans"))
        else: out.append((ln, None, "sans"))
    return out

FS_SUB, FS_MONO, FS_TITLE, FS_CONT = 11, 9.6, 11.5, 19

# ------------------------------------------------------------------ render PNG
plt.rcParams["font.family"] = "Liberation Sans"
S = 100.0
fig = plt.figure(figsize=(W / S, H / S)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
pt = lambda px: px * 72 / S
ax.text(30, 30, "V900 charger state machine - with Draft IS 17017-31 V2 CAN messages", fontsize=pt(26), weight="bold", color="#1F3864", va="top")
ax.text(30, 72, "750 W · CAN-only detection (no CP, no PP sense) · EVSE transmits first · key-ON pause and resume · follows the team's State Machine page and charging flow",
        fontsize=pt(13), color="#595959", va="top")

def draw_lines(cx_, top, lines, first_bold=True, align="center", x_left=None, base_color=DK, fs=FS_SUB):
    y = top
    for k, (s, c, f) in enumerate(lines):
        size = FS_MONO if f == "mono" else fs
        col = c or base_color
        wgt = "bold" if (k == 0 and first_bold) else "normal"
        ax.text(cx_ if align == "center" else x_left, y, s, fontsize=pt(size), color=col, ha=align, va="top", weight=wgt,
                family="Liberation Mono" if f == "mono" else "Liberation Sans")
        y += size * 1.42
    return y

for it in items:
    if it[0] == "box":
        _, bid, par, x, y, w, h, text, kind = it
        if kind == "cont":
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=4", fc=BLUE, ec=BLUE_EC, lw=1.6, zorder=1))
            ax.text(x + 14, y + 12, text, fontsize=pt(FS_CONT), color="white", weight="bold", va="top", zorder=2)
        elif kind == "sub":
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=2", fc="white", ec="#BFBFBF", lw=1.0, zorder=3))
            L = lines_of(text); tot = sum((FS_MONO if f == "mono" else FS_SUB) * 1.42 for _, _, f in L)
            draw_lines(x + w / 2, y + (h - tot) / 2 + 1, L)
        else:
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=3", fc="#FAFAFA", ec="#999999", lw=1.0, zorder=3))
            draw_lines(None, y + 12, lines_of(text), True, "left", x + 14)
for it in items:
    if it[0] == "edge":
        _, eid, pts, c, dsh, *_ = it
        xs, ys = zip(*pts)
        ax.plot(xs[:-1] + (xs[-1],), ys, color=c, lw=1.6, ls=(0, (5, 3)) if dsh else "-", zorder=4, solid_joinstyle="miter")
        ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color=c, lw=1.6, mutation_scale=15, shrinkA=0, shrinkB=0), zorder=5)
    elif it[0] == "bubble":
        _, bid, x, y, w, h, text = it
        ax.add_patch(Ellipse((x + w / 2, y + h / 2), w, h, fc="white", ec=GRN, lw=1.4, ls=(0, (4, 3)), zorder=4))
        ax.text(x + w / 2, y + h / 2, text, fontsize=pt(10.5), color=GRN, weight="bold", ha="center", va="center", zorder=5)
    elif it[0] == "label":
        _, x, y, w, text, c, align, fs, bold = it
        if not text: continue
        L = lines_of(text); tot = sum((FS_MONO if f == "mono" else fs) * 1.42 for _, _, f in L)
        ax.add_patch(FancyBboxPatch((x - 2, y - 2), w + 4, tot + 4, boxstyle="square,pad=0", fc="white", ec="none", alpha=0.92, zorder=5))
        xa = x + w / 2 if align == "center" else (x if align == "left" else x + w)
        yy = y
        for k, (s, cc, f) in enumerate(L):
            size = FS_MONO if f == "mono" else fs
            ax.text(xa, yy, s, fontsize=pt(size), color=cc or c, ha=align, va="top", weight="bold" if (bold and f != "mono" and cc is None) else "normal",
                    family="Liberation Mono" if f == "mono" else "Liberation Sans", zorder=6)
            yy += size * 1.42
fig.savefig(os.path.join(OUT, "V900_State_Machine.png"), dpi=150, facecolor="white")

# ------------------------------------------------------------------ draw.io export
def html_lines(text, first_bold=True, fs=FS_SUB, base=None):
    out = []
    for k, (s, c, f) in enumerate(lines_of(text)):
        e = escape(s)
        if f == "mono": e = f'<font face="Courier New" color="{c}" style="font-size:{FS_MONO:.0f}px">{e}</font>'
        elif c: e = f'<font color="{c}">{e}</font>'
        elif base: e = f'<font color="{base}">{e}</font>'
        if k == 0 and first_bold: e = f"<b>{e}</b>"
        out.append(e)
    return "<br>".join(out)

cells = ['<mxCell id="TITLE" value="&lt;b&gt;V900 charger state machine - with Draft IS 17017-31 V2 CAN messages&lt;/b&gt;" style="text;html=1;fontSize=26;fontColor=#1F3864;" vertex="1" parent="1"><mxGeometry x="30" y="20" width="1400" height="40" as="geometry"/></mxCell>']
for it in items:
    if it[0] == "box":
        _, bid, par, x, y, w, h, text, kind = it
        if kind == "cont":
            st = (f"rounded=1;arcSize=1;whiteSpace=wrap;html=1;container=1;collapsible=0;fillColor={BLUE};strokeColor={BLUE_EC};strokeWidth=2;"
                  f"fontColor=#FFFFFF;fontStyle=1;fontSize={FS_CONT};verticalAlign=top;align=left;spacingLeft=12;spacingTop=6;")
            cells.append(f'<mxCell id="{bid}" value="{attr(escape(text))}" style="{st}" vertex="1" parent="1"><mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
        elif kind == "sub":
            px0, py0 = boxes[par][0], boxes[par][1]
            st = f"rounded=1;arcSize=2;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#BFBFBF;fontSize={FS_SUB};fontColor={DK};"
            cells.append(f'<mxCell id="{bid}" value="{attr(html_lines(text))}" style="{st}" vertex="1" parent="{par}"><mxGeometry x="{x - px0:.0f}" y="{y - py0:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
        else:
            st = f"rounded=1;arcSize=2;whiteSpace=wrap;html=1;fillColor=#FAFAFA;strokeColor=#999999;fontSize={FS_SUB};align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;"
            cells.append(f'<mxCell id="{bid}" value="{attr(html_lines(text))}" style="{st}" vertex="1" parent="1"><mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
for it in items:
    if it[0] == "bubble":
        _, bid, x, y, w, h, text = it
        cells.append(f'<mxCell id="{bid}" value="{attr(escape(text))}" style="ellipse;whiteSpace=wrap;html=1;dashed=1;strokeColor={GRN};fontColor={GRN};fontStyle=1;fontSize=11;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
for it in items:
    if it[0] == "edge":
        _, eid, pts, c, dsh, src, dst = it
        st = f"endArrow=block;endFill=1;html=1;rounded=0;strokeColor={c};strokeWidth=1.6;" + ("dashed=1;" if dsh else "")
        conn = ""
        if src and dst:
            sx0, sy0, sw0, sh0 = boxes[src]; tx0, ty0, tw0, th0 = boxes[dst]
            ex, ey = (pts[0][0] - sx0) / sw0, (pts[0][1] - sy0) / sh0; nx, ny = (pts[-1][0] - tx0) / tw0, (pts[-1][1] - ty0) / th0
            st += f"exitX={ex:.4f};exitY={ey:.4f};exitDx=0;exitDy=0;entryX={nx:.4f};entryY={ny:.4f};entryDx=0;entryDy=0;"
            conn = f' source="{src}" target="{dst}"'
        mid = "".join(f'<mxPoint x="{p[0]:.0f}" y="{p[1]:.0f}"/>' for p in pts[1:-1])
        cells.append(f'<mxCell id="{eid}" value="" style="{st}" edge="1" parent="1"{conn}><mxGeometry relative="1" as="geometry">'
                     f'<mxPoint x="{pts[0][0]:.0f}" y="{pts[0][1]:.0f}" as="sourcePoint"/><mxPoint x="{pts[-1][0]:.0f}" y="{pts[-1][1]:.0f}" as="targetPoint"/>'
                     + (f'<Array as="points">{mid}</Array>' if mid else "") + '</mxGeometry></mxCell>')
k = 0
for it in items:
    if it[0] == "label":
        _, x, y, w, text, c, align, fs, bold = it
        if not text: continue
        k += 1
        n = len(text.split("\n"))
        st = f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=top;fontSize={fs};fontColor={c};fillColor=#FFFFFF;spacing=0;" + ("fontStyle=1;" if bold else "")
        cells.append(f'<mxCell id="L{k}" value="{attr(html_lines(text, False, fs))}" style="{st}" vertex="1" parent="1">'
                     f'<mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{n * fs * 1.45:.0f}" as="geometry"/></mxCell>')
doc = ('<mxfile host="app.diagrams.net"><diagram name="State Machine (V900, CAN)" id="v900sm"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')
open(os.path.join(OUT, "V900_State_Machine.drawio"), "w", encoding="utf-8").write(doc)
print("ok", W, H)
