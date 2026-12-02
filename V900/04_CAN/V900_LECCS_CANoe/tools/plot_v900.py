# -*- coding: utf-8 -*-
"""Plots for the V900 package from the reference model: a full session (S1) and the two new emergency stops
(S9 unplug under load -> E302, S11 scooter contactor opens -> E308) at 4 ms resolution. Usage: plot_v900.py OUT_DIR"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import refmodel as M

OUT = sys.argv[1]
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 9, "axes.edgecolor": "#BFBFBF", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666", "axes.spines.top": False, "axes.spines.right": False})
BLUE, ORANGE, AQUA, TXT, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#E6E6E6"


def run_fine(duration_s, actions, window, **kw):
    env = M.Env(**kw); bus = M.Bus(); evse = M.EVSE(bus, env); ev = M.EV(bus, env); bus.nodes = [evse, ev]
    acts = sorted(actions); ai = 0; rows = []; log = []
    for t in range(0, int(duration_s * 1000) + 1, M.TICK):
        while ai < len(acts) and acts[ai][0] <= t:
            env[acts[ai][1]] = acts[ai][2]; ai += 1
        ev.tick(t); evse.tick(t)
        if window and window[0] <= t <= window[1]:
            rows.append(dict(t=t, i=env["EnvEVSE_OutI"], pp=env["EnvEVSE_PP_V"], err=env["EnvEVSE_ErrorCode"], relays=evse.relays,
                             dc=env["EnvEV_Contactor"]))
        if t % 100 == 0:
            log.append(dict(t=t / 1000, i=env["EnvEVSE_OutI"], v=env["EnvEVSE_OutV"], soc=env["EnvEV_SoC"]))
    return rows, log


def grid(ax):
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)


# ------------------------------------------------------------------ emergency stops (one y-scale per panel)
cases = [("S9  Connector pulled under load", 25000, "unplug", "E302 PP loss", [(500, "EnvEV_Plugged", 1), (25000, "EnvEV_Plugged", 0)]),
         ("S11  Scooter opens its contactor under load", 30000, "contactor opens", "E308 current collapse",
          [(500, "EnvEV_Plugged", 1), (30000, "EnvEV_Fault", 4)])]
fig, axs = plt.subplots(3, 2, figsize=(12, 7.4), sharex="col", gridspec_kw=dict(height_ratios=[1.2, 1, 0.9], hspace=0.3, wspace=0.2))
for c, (ttl, tf, what, code, acts) in enumerate(cases):
    rows, _ = run_fine(tf / 1000 + 0.3, acts, (tf - 60, tf + 160))
    x = [r["t"] - tf for r in rows]
    tE = next(r["t"] - tf for r in rows if r["t"] >= tf and r["err"] in (302, 308))
    a = axs[0][c]
    a.step(x, [r["i"] for r in rows], where="post", color=BLUE, lw=2)
    a.set_ylabel("Output current (A)"); a.set_ylim(0, 20); grid(a)
    a.set_title(ttl, loc="left", fontsize=11, weight="bold", color=TXT)
    a = axs[1][c]
    a.axhspan(0.45, 0.90, color="#efefef", zorder=0)
    a.text(155, 1.2, "valid window 0.45-0.90 V", ha="right", va="bottom", fontsize=8, color=MUTED)
    a.step(x, [r["pp"] for r in rows], where="post", color=ORANGE, lw=2)
    a.set_ylabel("V_PP at charger (V)"); a.set_ylim(0, 5.2); grid(a)
    a = axs[2][c]
    a.step(x, [r["relays"] + 2.0 for r in rows], where="post", color=BLUE, lw=2)
    a.step(x, [r["dc"] for r in rows], where="post", color=AQUA, lw=2)
    a.set_yticks([0, 1, 2.0, 3.0]); a.set_yticklabels(["open", "closed", "open", "closed"])
    a.text(-58, 3.15, "Charger relays K1 / K2", fontsize=8, color=TXT)
    a.text(-58, 1.15, "EV-side DC path (contactor and DC pins)", fontsize=8, color=TXT)
    a.set_ylim(-0.25, 3.6); a.set_xlabel(f"Time from {what} (ms)")
    for r_ in range(3):
        axs[r_][c].axvline(0, color=MUTED, lw=1, ls=(0, (3, 2)))
        axs[r_][c].axvline(tE, color=TXT, lw=1)
    axs[0][c].text(tE + 3, 18.5, f"{code}\nrelays open at +{tE} ms", fontsize=8.5, color=TXT, va="top")
    axs[0][c].text(-3, 1.0, what, fontsize=8, color=MUTED, ha="right")
fig.suptitle("V900 (no CP): emergency stops in the reference model, 4 ms resolution", x=0.07, ha="left", fontsize=13, weight="bold", color=TXT)
fig.text(0.07, 0.915, "Left: PP is the first-break contact; the 20 ms hardware filter opens the relays before the DC pins part (30 ms after PP).\n"
                      "Right: the current-collapse detector (I < 10 % for 5 ms) replaces the hard-wired EV stop that CP used to give.",
         fontsize=8.5, color=MUTED)
fig.subplots_adjust(top=0.86, bottom=0.08, left=0.07, right=0.98)
fig.savefig(os.path.join(OUT, "V900_Emergency_Stops_S9_S11.png"), dpi=130, facecolor="white")

# ------------------------------------------------------------------ full session
_, log = run_fine(420, [(500, "EnvEV_Plugged", 1)], None, EnvEV_PackType=0, EnvEV_SoCStart=20)
fig, axs = plt.subplots(3, 1, figsize=(10, 6.6), sharex=True, gridspec_kw=dict(hspace=0.25))
for a, key, lab in ((axs[0], "i", "Output current (A)"), (axs[1], "v", "Output voltage (V)"), (axs[2], "soc", "Scooter SoC (%)")):
    a.plot([r["t"] for r in log], [r[key] for r in log], color=BLUE, lw=2); a.set_ylabel(lab); grid(a)
axs[0].set_ylim(0, 20); axs[1].set_ylim(0, 65); axs[2].set_ylim(0, 105); axs[2].set_xlabel("Time (s; battery time x30)")
fig.suptitle("V900 S1: paired scooter, LFP 51.2 V, 20 % to full (PP-only detection, no CP)", x=0.08, ha="left", fontsize=12, weight="bold", color=TXT)
fig.subplots_adjust(top=0.92, bottom=0.08, left=0.08, right=0.98)
fig.savefig(os.path.join(OUT, "V900_S1_FullCharge_Session.png"), dpi=130, facecolor="white")
print("plots written to", OUT)
