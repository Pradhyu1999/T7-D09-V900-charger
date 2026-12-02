# -*- coding: utf-8 -*-
"""Fig. 12-V900: vehicle interface without control pilot (PP-only), PP voltage windows and the safety chain. Usage: fig12_v900.py OUT.png"""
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
t(0.25, H - 0.3, "Fig. 12-V900 - Vehicle interface without control pilot: PP sense, voltage windows and safety chain", 18, NAVY, va="top", w="bold")
t(0.25, H - 0.72, "V900 (deviation D-01 from IS 17017-31: no CP-PS, RP or CP detection) · derived from Draft IS 17017-31 V2 Fig. AA.1 / Table AA.2 · SE-SOR-V900-001 Rev A, Calcs I, "
                  "SYS-CHG-021/022, PRT-018 · Fig. 12-V900 Rev A", 9.5, "#595959", va="top")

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
# CP not connected marker
t(CX0 + 0.875, PY[6] - 0.25, "not connected", 6.6, GRY, "center", st="italic")

# ---------------------------------------------------------------- charger internals
# power path
box(0.45, 8.85, 1.35, 0.6, "DC-DC\n30-120 V · 20 A", fc="#EEF2F8", fs=7.4)
box(2.15, 8.95, 0.9, 0.42, "Fuse\n25 A DC", fc="white", fs=6.8)
box(3.4, 8.85, 1.2, 0.6, "Shunt\n(I_OUT)", fc="white", fs=7)
box(5.0, 8.62, 1.15, 0.9, "K1 / K2\n2-pole\nrelay", fc="white", ec=NAVY, fs=7.2, weight="bold")
line([(1.8, 9.25), (2.15, 9.25)]); line([(3.05, 9.25), (3.4, 9.25)]); line([(4.6, 9.25), (5.0, 9.25)])
line([(6.15, 9.25), (CX0 + 0.55, 9.25)]); line([(6.15, 8.75), (CX0 + 0.55, 8.75)])
line([(1.8, 8.95), (1.95, 8.95), (1.95, 8.75), (5.0, 8.75)])
t(6.3, 9.38, "DC+", 7, DK); t(6.3, 8.62, "DC−", 7, DK)
# PE
line([(6.6, 7.75), (CX0 + 0.55, 7.75)], c=GRN, lw=1.6)
t(6.62, 7.66, "PE (plug earth;\nPP reference)", 6.6, GRN, va="top")

# PP sense chain
box(5.05, 6.75, 2.6, 0.62, "Isolated differential PP sense\nZ_in ≥ 1 MΩ · 1 kHz low-pass", fc="#EDE7F6", ec=PUR, fs=7.2, weight="bold")
line([(7.65, 7.2), (7.95, 7.2), (7.95, PY[7]), (CX0 + 0.55, PY[7])], c=PUR, lw=1.4)
line([(7.65, 6.9), (7.85, 6.9), (7.85, 7.6), (8.1, 7.6), (8.1, PY[5])], c=PUR, lw=1.0, ls=(0, (3, 2)))
box(2.55, 6.75, 2.15, 0.62, "Window comparator\n0.30 · 0.45 · 0.90 · 2.0 V", fc="#EDE7F6", ec=PUR, fs=7.2)
line([(5.05, 7.06), (4.7, 7.06)], c=PUR, arrow=True)
box(0.45, 6.75, 1.75, 0.62, "Classify ≤ 10 ms:\nnot conn. / valid / fault", fc="#EDE7F6", ec=PUR, fs=6.9)
line([(2.55, 7.06), (2.2, 7.06)], c=PUR, arrow=True)

# safety path and MCU
box(0.45, 7.75, 3.0, 0.72, "Independent safety path (no MCU)\nany trip → cut relay coil drive ≤ 10 ms", fc="#FBE5D6", ec=RED, fs=7.2, weight="bold")
line([(3.45, 8.11), (5.58, 8.11), (5.58, 8.62)], c=RED, lw=1.4, arrow=True)
t(4.0, 8.22, "coil drive", 6.6, RED)
box(3.65, 7.62, 1.2, 0.36, "20 ms filter", fc="white", ec=RED, fs=6.8)
line([(4.25, 7.37), (4.25, 7.62)], c=RED, arrow=True)
line([(3.65, 7.8), (3.45, 7.8)], c=RED, arrow=True)
t(4.92, 7.82, "PP outside\nvalid window", 6.4, RED)
box(3.4, 9.6, 2.2, 0.27, "Current-collapse comparator", fc="#FBE5D6", ec=RED, fs=6.8, weight="bold")
line([(4.0, 9.45), (4.0, 9.6)], c=RED)
t(5.7, 9.73, "I_OUT < 10 % of command > 5 ms (cmd > 2 A) → E308", 6.6, RED)
line([(3.4, 9.73), (3.25, 9.73), (3.25, 8.47)], c=RED, arrow=True)
t(1.05, 9.73, "> 150 V comparator · latch loss · watchdog", 6.6, RED)
line([(2.95, 9.73), (3.1, 9.73), (3.1, 8.47)], c=RED, arrow=True)

box(0.45, 5.3, 4.1, 1.15, "Application MCU: Annex EE state machine (adapted)\nCAN start on PP valid or first EV frame · permission =\nPP valid AND 503H latch AND 500H B1 b0 AND D1 passed\nfault-band error E301 · handshake timeout 6 s E305", fc="#EEF2F8", fs=7.1)
line([(1.3, 6.75), (1.3, 6.45)], c=PUR, arrow=True)
box(5.05, 5.4, 2.1, 0.62, "Isolated CAN transceiver\nISO 11898-2 · 500 kbit/s", fc="#DEEAF6", ec=BLU, fs=7)
line([(4.55, 5.71), (5.05, 5.71)], c=BLU)
line([(7.15, 5.85), (CX0 + 0.55, PY[8])], c=BLU, lw=1.3); line([(7.15, 5.55), (CX0 + 0.55, PY[9])], c=BLU, lw=1.3)
# removed CP circuit
box(5.05, 6.17, 2.6, 0.4, "", fc="white", ec=GRY, ls="--", lw=1)
t(6.35, 6.37, "CP-PS 11.6 V · RP 887 Ω · CP detection: REMOVED", 6.5, GRY, "center", st="italic")
line([(7.65, 6.37), (CX0 + 0.55, PY[6])], c=GRY, ls=(0, (2, 2)), lw=1)
line([(8.52, PY[6] - 0.08), (8.68, PY[6] + 0.08)], c=RED, lw=2, z=6); line([(8.52, PY[6] + 0.08), (8.68, PY[6] - 0.08)], c=RED, lw=2, z=6)

# ---------------------------------------------------------------- scooter internals
SX = CX1
line([(CX0 + 1.2, PY[1]), (12.0, PY[1])]); line([(CX0 + 1.2, PY[2]), (12.0, PY[2])])
box(12.0, 8.55, 1.25, 0.9, "Battery\ncontactor\n(BMS)", fc="white", ec=GRN, fs=7.2, weight="bold")
box(13.65, 8.55, 1.3, 0.9, "Battery\n36-96 V nom.", fc="#E2EFDA", ec=GRN, fs=7.2)
line([(13.25, 9.25), (13.65, 9.25)]); line([(13.25, 8.75), (13.65, 8.75)])
t(15.05, 9.0, "Opening the contactor\nunder load is the EV's\nlast-resort stop →\ncharger E308 ≤ 30 ms", 6.8, RED)
# PP detect
box(12.0, 6.75, 2.0, 0.62, "PP-Detect source\n5 V ±5 % via 1 kΩ ±1 %", fc="white", ec=GRN, fs=7.1, weight="bold")
line([(CX0 + 1.2, PY[7]), (11.6, PY[7]), (11.6, 7.06), (12.0, 7.06)], c=PUR, lw=1.4)
line([(CX0 + 1.2, PY[5]), (11.3, PY[5]), (11.3, 7.75)], c=GRN, lw=1.6)
t(11.25, 7.88, "chassis / PE", 6.6, GRN, "center")
box(14.35, 6.75, 2.2, 0.62, "PP-Detect comparator →\nVCU starts CAN", fc="white", ec=GRN, fs=7.1)
line([(14.0, 7.06), (14.35, 7.06)], c=GRN, arrow=True)
# CP on EV side
t(11.3, PY[6], "CP: EV must not require it\n(standard Type 7 EVs never\nenergised: E305, SAF-009)", 6.6, GRY, st="italic")
line([(CX0 + 1.2, PY[6]), (11.2, PY[6])], c=GRY, ls=(0, (2, 2)), lw=1)
# CAN
box(12.0, 5.35, 2.3, 0.62, "BMS / VCU CAN\nDraft V2 Annex FF (DBC unchanged)", fc="#DEEAF6", ec=BLU, fs=7)
line([(CX0 + 1.2, PY[8]), (12.0, 5.8)], c=BLU, lw=1.3); line([(CX0 + 1.2, PY[9]), (12.0, 5.5)], c=BLU, lw=1.3)
t(14.45, 5.66, "Stop paths without CP:\n500H B1 b3 stop · 1 s CAN timeout (E304)\n· battery contactor (E308)", 6.8, DK)

# ---------------------------------------------------------------- PP windows
Y0 = 2.95
t(0.25, 4.7, "PP sense voltage V(PP–PE): bands and margins (Calcs I)", 11, NAVY, w="bold")
SEG = [(0.0, 0.30, 1.6, "Not connected\n< 0.30 V", "#E7E6E6", "State A"),
       (0.30, 0.45, 1.25, "Fault\n(between bands)", "#FBE5D6", "E301"),
       (0.45, 0.90, 3.6, "VALID 0.45-0.90 V", "#C6E0B4", "B1 … E1"),
       (0.90, 2.0, 1.4, "Fault\n(between bands)", "#FBE5D6", "E301"),
       (2.0, 5.3, 2.1, "Fault: > 2.0 V\nPP-R open", "#F8CBAD", "E301")]
x = 0.4; XS = {}
for lo, hi, w, lab, c, st in SEG:
    ax.add_patch(Rectangle((x, Y0), w, 0.75, fc=c, ec="#595959", lw=0.8, zorder=2))
    t(x + w / 2 + (0.75 if "VALID" in lab else 0), Y0 + (0.55 if "VALID" in lab else 0.375), lab, 7.4, DK, "center", w="bold" if "VALID" in lab else "normal")
    t(x + w / 2, Y0 - 0.5, st, 6.8, GRY, "center", st="italic")
    XS[(lo, hi)] = (x, w)
    t(x, Y0 - 0.17, f"{lo:g} V", 7, DK, "center")
    x += w
t(x, Y0 - 0.17, "5.3 V", 7, DK, "center")


def xv(v):
    for (lo, hi), (x0, w) in XS.items():
        if lo <= v <= hi: return x0 + (v - lo) / (hi - lo) * w


for v, lab, c, dy in ((0.587, "0.587 V\nworst-case min", BLU, 0.95), (0.652, "0.652 V nominal", NAVY, 1.2), (0.721, "0.721 V\nworst-case max", BLU, 0.95)):
    line([(xv(v), Y0 - 0.02), (xv(v), Y0 + dy)], c=c, lw=1.5 if "nominal" in lab else 1.1, z=4)
    t(xv(v), Y0 + dy + 0.1, lab, 6.9, c, "center", va="bottom", w="bold" if "nominal" in lab else "normal")
ax.add_patch(Rectangle((xv(0.587), Y0 + 0.08), xv(0.721) - xv(0.587), 0.12, fc=BLU, ec="none", alpha=0.35, zorder=3))
line([(xv(4.745), Y0 - 0.02), (xv(4.745), Y0 + 0.95)], c=RED, lw=1.2, z=4)
t(xv(4.745), Y0 + 1.05, "PP-R open ≥ 4.75 V", 6.9, RED, "center", va="bottom")
t(xv(0.45) + 0.05, Y0 + 0.95, "margin\n0.137 V", 6.6, "#375623", "left", va="bottom")
t(xv(0.90) - 0.05, Y0 + 0.95, "margin\n0.179 V", 6.6, "#375623", "right", va="bottom")
t(0.4, 1.95, "Scale is piecewise linear inside each band. V_PP = 5 V × (PP-R || Z_in) / (1 kΩ + PP-R || Z_in); worst case with source ±5 %, 1 kΩ ±1 %, PP-R ±5 %.\n"
            "Emergency: V_PP outside the valid window while energised → 20 ms filter → hardware path opens K1 / K2 within 30 ms in total (E302, SF-01). Thresholds ±0.02 V (SYS-CHG-022).", 7.2, DK, va="top")

# ---------------------------------------------------------------- safety chain table
TX = 10.95
t(TX, 4.7, "Safety chain without CP", 11, NAVY, w="bold")
rows = [("Trigger", "Detection", "Response", "Code / ref"),
        ("PP leaves valid window", "HW window comp., 20 ms", "Relays open ≤ 30 ms (HW)", "E302 · SF-01"),
        ("PP in fault band", "PP sense / firmware", "Error stop, start ≤ 100 ms", "E301 · CHG-006"),
        ("Latch lost under load", "Latch sense (HW)", "Relays open ≤ 30 ms", "SF-02 · PRT-013"),
        ("EV opens contactor under load", "Current-collapse comp.", "Relays open ≤ 30 ms (HW)", "E308 · SF-07"),
        ("V_OUT > 150 V", "HW comparator", "Relays open ≤ 30 ms", "E205 · SF-03"),
        ("EV stop flag / CAN lost 1 s", "Firmware", "Normal / error ramp-down", "E304 · CHG-014/015"),
        ("EV needs CP (standard EV)", "6 s handshake timer", "Never energised", "E305 · SAF-009"),
        ("Controller hang", "HW watchdog", "Outputs off ≤ 100 ms", "SF-04")]
cw = [1.95, 1.45, 1.65, 1.15]; rh = 0.27
yy = 4.3
for i, r in enumerate(rows):
    xx = TX
    if i == 0:
        ax.add_patch(Rectangle((TX - 0.05, yy - rh / 2), sum(cw) + 0.1, rh, fc=NAVY, ec=NAVY, zorder=2))
    elif i % 2 == 0:
        ax.add_patch(Rectangle((TX - 0.05, yy - rh / 2), sum(cw) + 0.1, rh, fc="#F2F2F2", ec="none", zorder=1))
    for j, v in enumerate(r):
        t(xx, yy, v, 6.9, "white" if i == 0 else (RED if (j == 2 and "HW" in v) else DK), w="bold" if i == 0 or j == 0 else "normal")
        xx += cw[j]
    yy -= rh
t(TX, yy - 0.05, "Residual: no hard-wired EV permission or stop (H-14, residual Serious; acceptance TBC-27).", 6.9, RED, va="top", st="italic")

fig.savefig(OUT, dpi=140, facecolor="white", bbox_inches="tight", pad_inches=0.15)
from PIL import Image, ImageChops
im = Image.open(OUT).convert("RGB"); bb = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
im.crop((0, 0, im.size[0], min(im.size[1], bb[3] + 40))).save(OUT)
print("saved", OUT)
