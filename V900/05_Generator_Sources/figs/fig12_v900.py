# -*- coding: utf-8 -*-
"""Fig. 12-V900 Rev B: vehicle interface with CAN-only detection (no CP, no PP sense), withdrawal timing and the safety chain. Usage: fig12_v900.py OUT.png"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

OUT = sys.argv[1]
plt.rcParams["font.family"] = "Liberation Sans"
NAVY = "#1F3864"; GRN = "#548235"; PUR = "#7030A0"; BLU = "#2E75B6"; RED = "#C00000"; GRY = "#7F7F7F"; AMB = "#BF9000"; DK = "#262626"
W, H = 17.0, 11.6
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")


def box(x, y, w, h, txt="", fc="white", ec=NAVY, lw=1.1, fs=8, weight="normal", tc=DK, ls="-", va="center", ha="center", z=3, r=0.05):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.01,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))
    if txt:
        tx = x + w / 2 if ha == "center" else x + 0.1
        ty = y + h / 2 if va == "center" else y + h - 0.1
        ax.text(tx, ty, txt, ha=ha, va=va, fontsize=fs, weight=weight, color=tc, zorder=z + 1, linespacing=1.2)


def line(pts, c=DK, lw=1.2, ls="-", z=2, arrow=False):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=c, lw=lw, ls=ls, zorder=z, solid_capstyle="butt")
    if arrow:
        ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color=c, lw=lw, mutation_scale=11), zorder=z)


def t(x, y, s, fs=8, c=DK, ha="left", va="center", w="normal", st="normal"):
    ax.text(x, y, s, fontsize=fs, color=c, ha=ha, va=va, weight=w, style=st, zorder=6, linespacing=1.2)


# ---------------------------------------------------------------- titles
t(0.25, H - 0.3, "Fig. 12-V900 - Vehicle interface with CAN-only detection (no CP, no PP sense): withdrawal timing and safety chain", 18, NAVY, va="top", w="bold")
t(0.25, H - 0.72, "V900 (deviation D-01 from IS 17017-31: no CP-PS, RP or CP detection; Rev B: no PP sense, no latch sense, no output V/I sense in the charger) · derived from Draft IS 17017-31 V2 Fig. AA.1 · "
                  "SE-SOR-V900-001 Rev B, Calcs I, SYS-CHG-021/022, PRT-018 · Fig. 12-V900 Rev B", 9.5, "#595959", va="top")

# ---------------------------------------------------------------- frames
YT, YB = 9.95, 5.05
box(0.25, YB, 7.75, YT - YB, "", fc="#F7F9FC", ec=NAVY, lw=1.4, z=0)
box(8.35, YB, 1.75, YT - YB, "", fc="#FAFAFA", ec=GRY, lw=1.2, z=0)
box(10.45, YB, 6.3, YT - YB, "", fc="#F4F9F1", ec=GRN, lw=1.4, z=0)
for x, w, s, c in ((0.25, 7.75, "Charger V900 (SS-CTL, SS-DCO)", NAVY), (8.35, 1.75, "Cable & Type 7\nvehicle connector", GRY), (10.45, 6.3, "Scooter (EV side, per interface agreement TBC-25)", GRN)):
    ax.add_patch(Rectangle((x, YT - 0.02), w, 0.42, fc=c, ec=c, zorder=3))
    t(x + w / 2, YT + 0.19, s, 9 if "\n" not in s else 7.8, "white", "center", w="bold")

# connector contacts
PINS = [(1, "DC+", 9.25), (2, "DC−", 8.75), (5, "PE", 7.75), (7, "PP", 7.05), (6, "CP", 6.35), (8, "CAN_H", 5.85), (9, "CAN_L", 5.45)]
PY = {n: y for n, _, y in PINS}
CX0, CX1 = 8.35, 10.1
for n, nm, y in PINS:
    c = GRY if n == 6 else DK
    ax.add_patch(Rectangle((CX0 + 0.55, y - 0.11), 0.65, 0.22, fc="white", ec=c, lw=1, ls="--" if n == 6 else "-", zorder=4))
    t(CX0 + 0.875, y, f"{n}  {nm}", 7.2, c, "center", w="bold")
# PP-R between PP and PE inside the connector
rx = CX0 + 0.3
line([(CX0 + 0.55, PY[7]), (rx, PY[7]), (rx, PY[7] + 0.12)], z=5)
ax.add_patch(Rectangle((rx - 0.07, PY[7] + 0.12), 0.14, PY[5] - PY[7] - 0.24, fc="white", ec=RED, lw=1.3, zorder=5))
line([(rx, PY[5] - 0.12), (rx, PY[5]), (CX0 + 0.55, PY[5])], z=5)
t(rx - 0.12, (PY[5] + PY[7]) / 2, "PP-R\n150 Ω\n±5 %", 6.8, RED, "right", w="bold")

# ---------------------------------------------------------------- charger internals
# power path
box(0.45, 8.85, 1.35, 0.6, "DC-DC\n30-120 V · 20 A", fc="#EEF2F8", fs=7.4)
box(2.15, 8.95, 0.9, 0.42, "Fuse\n25 A DC", fc="white", fs=6.8)
box(3.4, 8.85, 1.2, 0.6, "I_OUT from DC-DC\nmodule (TBC-28)", fc="white", ec=AMB, fs=6.8)
box(5.0, 8.62, 1.15, 0.9, "K1 / K2\n2-pole\nrelay", fc="white", ec=NAVY, fs=7.2, weight="bold")
line([(1.8, 9.25), (2.15, 9.25)]); line([(3.05, 9.25), (3.4, 9.25)]); line([(4.6, 9.25), (5.0, 9.25)])
line([(6.15, 9.25), (CX0 + 0.55, 9.25)]); line([(6.15, 8.75), (CX0 + 0.55, 8.75)])
line([(1.8, 8.95), (1.95, 8.95), (1.95, 8.75), (5.0, 8.75)])
t(6.3, 9.38, "DC+", 7, DK); t(6.3, 8.62, "DC−", 7, DK)
# PE
line([(6.6, 7.75), (CX0 + 0.55, 7.75)], c=GRN, lw=1.6)
t(6.62, 7.66, "PE (plug earth)\nPE check: open (TBC-29)", 6.6, GRN, va="top")

# PP and CP contacts end in the connector: no sense circuit in the V900 charger
for pin in (7, 6):
    line([(7.3, PY[pin]), (CX0 + 0.55, PY[pin])], c=GRY, ls=(0, (2, 2)), lw=1)
    line([(8.52, PY[pin] - 0.08), (8.68, PY[pin] + 0.08)], c=RED, lw=2, z=6); line([(8.52, PY[pin] + 0.08), (8.68, PY[pin] - 0.08)], c=RED, lw=2, z=6)
box(4.75, 6.2, 2.55, 1.05, "", fc="white", ec=GRY, ls="--", lw=1)
t(6.02, 6.72, "REMOVED in V900:\nCP-PS 11.6 V · RP 887 Ω · CP detection\nPP sense (Rev B) · latch sense", 6.6, GRY, "center", st="italic")

# safety path and MCU
box(0.45, 7.75, 3.0, 0.72, "Independent safety path (no MCU)\nany trip → cut relay coil drive ≤ 10 ms", fc="#FBE5D6", ec=RED, fs=7.2, weight="bold")
line([(3.45, 8.11), (5.58, 8.11), (5.58, 8.62)], c=RED, lw=1.4, arrow=True)
t(4.0, 8.22, "coil drive", 6.6, RED)
box(3.4, 9.6, 2.2, 0.27, "Current-collapse comparator", fc="#FBE5D6", ec=RED, fs=6.8, weight="bold")
line([(4.0, 9.45), (4.0, 9.6)], c=RED)
t(5.7, 9.73, "I_OUT < 10 % of command > 5 ms (cmd > 2 A) → E308", 6.6, RED)
line([(3.4, 9.73), (3.25, 9.73), (3.25, 8.47)], c=RED, arrow=True)
t(1.05, 9.73, "> 150 V comparator · watchdog", 6.6, RED)
line([(2.95, 9.73), (3.1, 9.73), (3.1, 8.47)], c=RED, arrow=True)

box(0.45, 5.3, 4.1, 1.15, "Application MCU: Annex EE state machine (adapted)\ndetection = first valid EV frame · permission =\n503H latch AND 500H B1 b0 AND D1 passed\nend of session: no EV frame 1.2 s, output off", fc="#EEF2F8", fs=7.1)
box(5.05, 5.4, 2.1, 0.62, "Isolated CAN transceiver\nISO 11898-2 · 500 kbit/s", fc="#DEEAF6", ec=BLU, fs=7)
line([(4.55, 5.71), (5.05, 5.71)], c=BLU)
line([(7.15, 5.85), (CX0 + 0.55, PY[8])], c=BLU, lw=1.3); line([(7.15, 5.55), (CX0 + 0.55, PY[9])], c=BLU, lw=1.3)

# ---------------------------------------------------------------- scooter internals
# ---------------------------------------------------------------- scooter internals
SX = CX1
line([(CX0 + 1.2, PY[1]), (12.0, PY[1])]); line([(CX0 + 1.2, PY[2]), (12.0, PY[2])])
box(12.0, 8.55, 1.25, 0.9, "Battery\ncontactor\n(BMS)", fc="white", ec=GRN, fs=7.2, weight="bold")
box(13.65, 8.55, 1.3, 0.9, "Battery\n36-96 V nom.", fc="#E2EFDA", ec=GRN, fs=7.2)
line([(13.25, 9.25), (13.65, 9.25)]); line([(13.25, 8.75), (13.65, 8.75)])
t(15.05, 9.0, "Opens ≤ 20 ms after\nPP-Detect loss (IR-01,\nTBC-25) → charger sees\ncurrent collapse, E308", 6.8, RED)
# PP detect
box(12.0, 6.75, 2.0, 0.62, "PP-Detect source\n5 V ±5 % via 1 kΩ ±1 %", fc="white", ec=GRN, fs=7.1, weight="bold")
line([(CX0 + 1.2, PY[7]), (11.6, PY[7]), (11.6, 7.06), (12.0, 7.06)], c=PUR, lw=1.4)
line([(CX0 + 1.2, PY[5]), (11.3, PY[5]), (11.3, 7.75)], c=GRN, lw=1.6)
t(11.25, 7.88, "chassis / PE", 6.6, GRN, "center")
box(14.35, 6.7, 2.2, 0.72, "PP-Detect comparator →\nVCU starts CAN; on loss\nopens contactor ≤ 20 ms", fc="white", ec=GRN, fs=7.1)
line([(14.0, 7.06), (14.35, 7.06)], c=GRN, arrow=True)
line([(15.45, 7.42), (15.45, 8.3), (12.6, 8.3), (12.6, 8.55)], c=GRN, ls=(0, (3, 2)), arrow=True)
# CP on EV side
t(11.3, PY[6], "CP: EV must not require it\n(standard Type 7 EV never starts\nCAN → never energised, SAF-009)", 6.6, GRY, st="italic")
line([(CX0 + 1.2, PY[6]), (11.2, PY[6])], c=GRY, ls=(0, (2, 2)), lw=1)
# CAN
box(12.0, 5.35, 2.3, 0.62, "BMS / VCU CAN\nDraft V2 Annex FF (DBC unchanged)", fc="#DEEAF6", ec=BLU, fs=7)
line([(CX0 + 1.2, PY[8]), (12.0, 5.8)], c=BLU, lw=1.3); line([(CX0 + 1.2, PY[9]), (12.0, 5.5)], c=BLU, lw=1.3)
t(14.45, 5.66, "Stop paths without CP / PP sense:\n500H B1 b3 stop · 1 s CAN timeout (E304)\n· battery contactor → current collapse (E308)", 6.8, DK)

# ---------------------------------------------------------------- withdrawal timeline (Calcs I)
t(0.25, 4.7, "Connector pulled under load: what happens when (fast pull 1 m/s, Calcs I)", 11, NAVY, w="bold")
X0, X1, TMAX = 2.6, 9.9, 40.0
def xt(ms): return X0 + (ms + 5) / (TMAX + 5) * (X1 - X0)
for ms in range(-5, 41, 5):
    line([(xt(ms), 1.95), (xt(ms), 4.35)], c="#E6E6E6", lw=0.8, z=1)
    t(xt(ms), 1.82, f"{ms}", 7, GRY, "center", va="top")
line([(xt(0), 1.95), (xt(0), 4.35)], c=RED, lw=1, ls=(0, (3, 2)), z=2)
t((X0 + X1) / 2, 1.55, "time from PP contact break (ms)", 7.4, GRY, "center", va="top")
ROWS = [(4.1, "PP contact (seen by scooter)", [(-5, 0, GRN, "connected")], "PP breaks first (lead 2 mm)"),
        (3.6, "DC pins", [(-5, 2, GRN, "")], "part at +2 ms: still under load → ARC"),
        (3.1, "Scooter contactor (IR-01)", [(-5, 20, GRN, "closed")], "opens ≤ 20 ms (TBC-25)"),
        (2.6, "Charger relays K1 / K2", [(-5, 25, NAVY, "closed")], "E308 ≤ 30 ms: too late to prevent the arc"),
        (2.1, "Charger CAN", [(-5, 40, BLU, "running; 1.2 s without EV frame → state A")], "")]
for y, lab, bars, note in ROWS:
    t(X0 - 0.12, y, lab, 7.2, DK, "right", w="bold")
    for a, b, c, txt in bars:
        ax.add_patch(Rectangle((xt(a), y - 0.12), xt(b) - xt(a), 0.24, fc=c, ec="none", alpha=0.85, zorder=3))
        if txt: t(xt(a) + 0.08, y, txt, 6.6, "white", va="center", w="bold")
    if note:
        end = max(b for _, b, _, _ in bars)
        t(xt(end) + 0.1, y, note, 6.8, RED if ("ARC" in note or "late" in note) else DK)
ax.add_patch(Rectangle((xt(2) - 0.05, 3.42), 0.1, 0.36, fc=RED, ec="none", zorder=4))
t(0.4, 1.2, "Neither the scooter (≥ 15 ms) nor the charger (≤ 30 ms) can stop the current in the 2 ms between PP break and DC pin separation. Withdrawal under load "
            "must therefore be\nprevented mechanically: the connector latch, driven by the scooter while 503H latch = 1 and the output is on (Calcs I check CHK_WD = NO, SYS-PRT-012/013).", 7.2, DK, va="top")


# ---------------------------------------------------------------- safety chain table
TX = 10.95
t(TX, 4.7, "Safety chain without CP and PP sense", 11, NAVY, w="bold")
rows = [("Trigger", "Detection", "Response", "Code / ref"),
        ("Pull under load (fast)", "Prevented by latch", "Latch holds (mechanical)", "PRT-012/013"),
        ("Pull under load (latch defeated)", "Scooter PP-Detect", "EV contactor ≤ 20 ms", "IR-01 · TBC-25"),
        ("EV opens contactor under load", "Current-collapse comp.", "Relays open ≤ 30 ms (HW)", "E308 · SF-07"),
        ("503H latch = 0 under load", "Firmware (CAN)", "Emergency stop", "SF-02 · PRT-013"),
        ("V_OUT > 150 V", "HW comparator", "Relays open ≤ 30 ms", "E205 · SF-03"),
        ("EV stop flag / CAN lost 1 s", "Firmware", "Normal / error ramp-down", "E304 · CHG-014/015"),
        ("EV needs CP (standard EV)", "No EV frame", "Silent in A, never energised", "SAF-009"),
        ("PE missing", "Not detected (open)", "Requirement kept", "TBC-29"),
        ("Controller hang", "HW watchdog", "Outputs off ≤ 100 ms", "SF-04")]
cw = [2.0, 1.4, 1.6, 1.15]; rh = 0.27
yy = 4.3
for i, r in enumerate(rows):
    xx = TX
    if i == 0:
        ax.add_patch(Rectangle((TX - 0.05, yy - rh / 2), sum(cw) + 0.1, rh, fc=NAVY, ec=NAVY, zorder=2))
    elif i % 2 == 0:
        ax.add_patch(Rectangle((TX - 0.05, yy - rh / 2), sum(cw) + 0.1, rh, fc="#F2F2F2", ec="none", zorder=1))
    for j, v in enumerate(r):
        t(xx, yy, v, 6.8, "white" if i == 0 else (RED if (j == 2 and "HW" in v) or v.startswith("Not detected") else DK), w="bold" if i == 0 or j == 0 else "normal")
        xx += cw[j]
    yy -= rh
t(TX, yy - 0.05, "Residual: no hard-wired EV permission or stop (H-14, acceptance TBC-27);\nscooter response IR-01 to be confirmed (TBC-25); module V/I (TBC-28); PE check (TBC-29).", 6.8, RED, va="top", st="italic")


fig.savefig(OUT, dpi=140, facecolor="white", bbox_inches="tight", pad_inches=0.15)
from PIL import Image, ImageChops
im = Image.open(OUT).convert("RGB"); bb = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
im.crop((0, 0, im.size[0], min(im.size[1], bb[3] + 40))).save(OUT)
print("saved", OUT)
