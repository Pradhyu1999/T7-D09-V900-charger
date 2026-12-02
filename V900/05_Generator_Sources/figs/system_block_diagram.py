# System block diagram (V900), redrawn from the user's sketch. Writes PNG and an editable .drawio file.
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from xml.sax.saxutils import escape

plt.rcParams["font.family"] = "Liberation Sans"
W, H = 16.0, 7.4
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
DK, MUT = "#262626", "#595959"
STYLE = {"src": ("#F8CECC", "#B85450"), "in": ("#FFE6CC", "#D79B00"), "veh": ("#B1DDF0", "#10739E"), "bnd": ("#EEF4FB", "#6C8EBF")}
cells = []   # for draw.io: (id, label, x, y, w, h, style)

def box(i, x, y, w, h, label, kind, fs=12, bold=False):
    fc, ec = STYLE[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=fc, ec=ec, lw=1.6, zorder=2))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fs, color=DK, weight="bold" if bold else "normal", zorder=3, linespacing=1.3)
    cells.append((i, label, x, y, w, h, kind))

def arrow(x0, x1, y, label, c="#404040", dashed=False, lab_y=0.13):
    ax.annotate("", xy=(x1, y), xytext=(x0, y), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.6, ls="--" if dashed else "-", mutation_scale=14), zorder=1)
    if label: ax.text((x0 + x1) / 2, y + lab_y, label, ha="center", va="bottom", fontsize=10, color=c)

ax.text(0.3, H - 0.35, "V900 charger - system block diagram", fontsize=18, weight="bold", color="#1F3864", va="top")
ax.text(0.3, H - 0.85, "AC supply to vehicle inlet · Type 7 connector · CAN-only detection (no CP; PP-R goes to the scooter only)", fontsize=10.5, color=MUT, va="top")

# boundary
BX, BY, BW, BH = 3.35, 1.25, 8.35, 4.6
ax.add_patch(FancyBboxPatch((BX, BY), BW, BH, boxstyle="round,pad=0,rounding_size=0.1", fc=STYLE["bnd"][0], ec=STYLE["bnd"][1], lw=1.6, ls=(0, (5, 3)), zorder=0))
ax.text(BX + 0.15, BY + BH - 0.15, "System boundary: V900 charger", fontsize=10.5, weight="bold", color=STYLE["bnd"][1], va="top")
cells.append(("bnd", "System boundary: V900 charger", BX, BY, BW, BH, "bnd"))

Y0, HH = 1.65, 3.75
box("ac", 0.3, Y0, 1.75, HH, "AC Supply\n230 V AC, 50 Hz", "src", bold=True)
box("plug", 3.7, Y0, 1.35, HH, "AC Plug\n3-pin\n(Type D)", "in")
box("rcd", 5.65, Y0, 1.25, HH, "RCD", "in")
box("chg", 7.5, Y0, 2.0, HH, "Enclosed\nCharger\n750 W", "in", bold=True)
box("cbl", 10.05, Y0, 1.35, HH, "Cable and\nType 7\nConnector", "in")
box("veh", 13.85, Y0, 1.85, HH, "Vehicle\nInlet", "veh", bold=True)

ACY = [4.35, 3.5, 2.65]
for y, lab in zip(ACY, ("Phase (L)", "Neutral (N)", "Earth (PE)")):
    arrow(2.05, 3.7, y, lab)
    arrow(5.05, 5.65, y, "")
arrow(6.9, 7.5, 3.5, "", dashed=True)
arrow(9.5, 10.05, 3.5, "", dashed=True)
OUT = [("CAN_H (+)  · pin 8", "#2E75B6"), ("CAN_L (−)  · pin 9", "#2E75B6"), ("Earth (PE)  · pin 5", "#548235"),
       ("PP  · pin 7", "#7030A0"), ("DC (+)  · pin 1", "#C00000"), ("DC (−)  · pin 2", "#C00000")]
OY = [5.0, 4.45, 3.75, 3.2, 2.5, 1.95]
for y, (lab, c) in zip(OY, OUT):
    arrow(11.4, 13.85, y, lab, c=c, lab_y=0.06)
ax.text((11.4 + 13.85) / 2, 1.5, "CP (pin 6): not used in V900", ha="center", fontsize=9, color=MUT, style="italic")
ax.text(W / 2, 0.55, "Solid arrows: wired connections · dashed: power path inside the enclosure", ha="center", fontsize=9, color=MUT)
fig.savefig("V900_System_Block_Diagram.png", dpi=150, facecolor="white", bbox_inches="tight", pad_inches=0.2)

# ---------------- draw.io export (1 unit = 60 px, y flipped)
S = 60
def px(x, y, w, h): return int(x * S), int((H - y - h) * S), int(w * S), int(h * S)
st = {"src": "rounded=1;arcSize=4;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontStyle=1;fontSize=14;",
      "in": "rounded=1;arcSize=4;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;fontSize=14;",
      "veh": "rounded=1;arcSize=4;whiteSpace=wrap;html=1;fillColor=#b1ddf0;strokeColor=#10739e;fontStyle=1;fontSize=14;",
      "bnd": "rounded=1;arcSize=2;whiteSpace=wrap;html=1;fillColor=#eef4fb;strokeColor=#6c8ebf;dashed=1;verticalAlign=top;align=left;spacingLeft=8;fontStyle=1;fontColor=#6c8ebf;"}
xml = []
for i, lab, x, y, w, h, k in cells:
    X, Y, WW, HH_ = px(x, y, w, h)
    xml.append(f'<mxCell id="{i}" value="{escape(lab).replace(chr(10), "&lt;br&gt;")}" style="{st[k]}" vertex="1" parent="1"><mxGeometry x="{X}" y="{Y}" width="{WW}" height="{HH_}" as="geometry"/></mxCell>')
n = 0
def edge(x0, x1, y, lab, color="#404040", dashed=False):
    global n; n += 1
    X0, Y0_ = int(x0 * S), int((H - y) * S); X1 = int(x1 * S)
    s = f"endArrow=block;endFill=1;html=1;strokeColor={color};fontColor={color};strokeWidth=1.5;" + ("dashed=1;" if dashed else "") + "verticalAlign=bottom;labelBackgroundColor=none;"
    xml.append(f'<mxCell id="e{n}" value="{escape(lab)}" style="{s}" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{X0}" y="{Y0_}" as="sourcePoint"/><mxPoint x="{X1}" y="{Y0_}" as="targetPoint"/></mxGeometry></mxCell>')
for y, lab in zip(ACY, ("Phase (L)", "Neutral (N)", "Earth (PE)")):
    edge(2.05, 3.7, y, lab); edge(5.05, 5.65, y, "")
edge(6.9, 7.5, 3.5, "", dashed=True); edge(9.5, 10.05, 3.5, "", dashed=True)
for y, (lab, c) in zip(OY, OUT): edge(11.4, 13.85, y, lab, c)
title = '<mxCell id="t" value="&lt;b&gt;V900 charger - system block diagram&lt;/b&gt;" style="text;html=1;fontSize=20;fontColor=#1F3864;" vertex="1" parent="1"><mxGeometry x="18" y="10" width="700" height="34" as="geometry"/></mxCell>'
doc = ('<mxfile host="app.diagrams.net"><diagram name="System diagram" id="v900sys"><mxGraphModel grid="1" gridSize="10" page="1" pageWidth="1000" pageHeight="460"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(xml[:1]) + title + "".join(xml[1:]) + '</root></mxGraphModel></diagram></mxfile>')
open("V900_System_Block_Diagram.drawio", "w", encoding="utf-8").write(doc)
print("ok")
