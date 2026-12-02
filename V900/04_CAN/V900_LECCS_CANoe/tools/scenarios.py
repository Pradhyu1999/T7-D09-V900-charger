# -*- coding: utf-8 -*-
"""Run the reference-model scenarios, check protocol rules, write ASC traces and a summary."""
import sys, os, json
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refmodel as M

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
db = M.db

SCEN = [
    ("S1_PairedVIN_LFP_FullCharge", "Paired VIN, LFP 51.2 V pack from 20 % to full, normal stop by the scooter (x30 battery time)", 420,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEV_PackType=0, EnvEV_SoCStart=20)),
    ("S2_UnknownVIN_OwnerApproves", "Unknown VIN; owner approves after 15 s; stopped by the rider at 60 s", 75,
     [(500, "EnvEV_Plugged", 1), (15500, "EnvEVSE_Approve", 1), (16000, "EnvEVSE_Approve", 0), (60000, "EnvEV_UserStop", 1)],
     dict(EnvEV_VINSelect=1)),
    ("S3_UnknownVIN_AuthTimeout", "Unknown VIN, no approval: authentication fails after 60 s (I603), back to B1", 70,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEV_VINSelect=1)),
    ("S4_EV_CAN_Loss", "Paired VIN; scooter CAN goes silent at 30 s during charging: EVSE stops on 1000 ms timeout (E304)", 40,
     [(500, "EnvEV_Plugged", 1), (30000, "EnvEV_Fault", 2)], dict()),
    ("S5_Derating_LowMains_HotAmbient", "Mains 185 V at 20 s, ambient 50 degC at 45 s: power derated, advertised current changed at most every 20 s", 110,
     [(500, "EnvEV_Plugged", 1), (20000, "EnvEVSE_SupplyV", 185), (45000, "EnvEVSE_AmbientC", 50), (100000, "EnvEV_UserStop", 1)],
     dict(EnvEV_PackType=1, EnvEV_TimeScale=1)),
    ("S6_AnyVehicle_NMC_ChargerStop", "'Any vehicle' mode (no authentication), NMC 72 V pack, stop from the charger button at 40 s", 50,
     [(500, "EnvEV_Plugged", 1), (40000, "EnvEVSE_UserStop", 1)], dict(EnvEV_PackType=1, EnvEVSE_AnyVehicle=1)),
    ("S7_WrongProtocol", "Scooter reports control protocol 2: EVSE keeps 'incompatible' (E306), no charging", 15,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEV_Fault=3)),
    ("S8_ShortCircuitTestFail", "Short-circuit test on the DC cable fails (E207): error shutdown before energy transfer", 20,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEVSE_Fault=2)),
    ("S9_Unplug_Under_Load", "Connector pulled at 25 s while charging: PP leaves the valid window, emergency stop E302 within 30 ms, then state A", 30,
     [(500, "EnvEV_Plugged", 1), (25000, "EnvEV_Plugged", 0)], dict()),
    ("S10_PP_R_Open", "PP-R open in the cable (V_PP about 4.75 V): PP fault band, E301, scooter stays silent, no energy transfer", 6,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEVSE_Fault=6)),
    ("S11_EV_Contactor_Opens", "Scooter opens its battery contactor under load at 30 s without a CAN stop: current collapse, emergency E308 within 30 ms", 35,
     [(500, "EnvEV_Plugged", 1), (30000, "EnvEV_Fault", 4)], dict()),
    ("S12_Standard_EV_Needs_CP", "Standard Type 7 EV that waits for CP never starts CAN: handshake timeout E305 after 6 s, never energised", 9,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEV_Fault=5)),
]

def decode_series(frames):
    """Per-signal list of (t, value) changes, plus frame timestamps per ID."""
    ts = defaultdict(list); sig = defaultdict(list); last = {}
    for t, fid, data in frames:
        ts[fid].append(t)
        for k, v in db.decode_message(fid, data, decode_choices=False).items():
            if last.get(k) != v: sig[k].append((t, v)); last[k] = v
    return ts, sig

def first(sig, name, value, after=0):
    for t, v in sig.get(name, []):
        if t >= after and v == value: return t
    return None

def check(name, frames, log, env):
    ts, sig = decode_series(frames)
    R = []
    def ok(cond, text): R.append(("PASS" if cond else "FAIL", text))
    # generic rules for every scenario
    for fid in (0x500, 0x501, 0x503, 0x505, 0x508, 0x509, 0x50A, 0x510):
        t = ts.get(fid, [])
        if len(t) > 3:
            d = [b - a for a, b in zip(t, t[1:])]
            gaps = [x for x in d if x > 150]
            ok(all(95 <= x <= 105 for x in d if x <= 150), f"{fid:03X}H cycle 100 ms (min {min(d)} ms, max {max(x for x in d if x <= 150)} ms; {len(gaps)} gaps = TX stopped)")
    st = sig.get("SE_Status", []); rd = sig.get("SE_Ready", [])
    tStat = first(sig, "SE_Status", 1); tReady = first(sig, "SE_Ready", 1); tEn = first(sig, "EV_ChargingEnabled", 1)
    if tStat:
        ok(tReady is not None and tReady <= tStat, "Ready set before energy transfer status")
        ok(tEn is not None and tReady - tEn >= M.T_SCT, f"Short-circuit test >= 2 s between EV enable and Ready ({(tReady - tEn) / 1000:.2f} s)")
    imax = max((r["i"] for r in log), default=0); pmax = max((r["p"] for r in log), default=0)
    ok(imax <= M.I_RATED + 0.05, f"Output current <= 20.0 A (max {imax:.2f} A)")
    ok(all(r["p"] <= r["pmax"] + 2.0 for r in log), f"Output power <= available power limit (max {pmax:.0f} W)")
    adv = [t for t, v in sig.get("SE_AvailDCCurrent", [])]
    tch = [t for t in adv if tStat and t > tStat]
    ok(all(b - a >= M.T_ADV_MIN for a, b in zip(tch, tch[1:])), f"Available current changed at most once per 20 s during transfer ({len(tch)} changes)")
    # unlatch only when safe
    tUnl = [t for t, v in sig.get("EV_ConnectorLatchStatus", []) if v == 0 and t > 0]
    tLat = first(sig, "EV_ConnectorLatchStatus", 1)
    if tLat:
        for tu in tUnl:
            if tu > tLat:
                safe = [v for t, v in sig["SE_SafeToUnlatch"] if t <= tu][-1]
                ok(safe == 1 or name.startswith("S9"), f"Scooter unlatched at {tu / 1000:.2f} s with SafeToUnlatch = {safe}")
    # scenario specific
    auth = sig.get("SE_EVAuthStatus", [])
    if name.startswith("S1_"):
        tS = first(sig, "SE_EVAuthStatus", 2)
        ok(tS is not None and tS < 3000, f"Paired VIN authenticated at {tS / 1000:.2f} s")
        ok(tStat is not None, f"Energy transfer started at {tStat / 1000:.2f} s")
        tStop = first(sig, "EV_ChargingStopControl", 1)
        ok(tStop is not None and log[-1]["st"] == M.DSAFE, f"Charge completed: scooter stop at {tStop / 1000:.1f} s, final state {M.STATE_NAME[log[-1]['st']]}, SoC {log[-1]['soc']:.1f} %")
        vin_last = ts[0x58A][-1]
        ok(vin_last <= tS + 200, f"VIN frames stop after authentication (last 58AH at {vin_last / 1000:.2f} s)")
    if name.startswith("S2"):
        tS = first(sig, "SE_EVAuthStatus", 2)
        ok(tS is not None and 15500 <= tS <= 16200, f"Authentication success after owner approval at {tS / 1000:.2f} s")
        ok(first(sig, "SE_EVAuthStatus", 3) is not None, "Status In_Progress while waiting for approval")
        ok(tStat is not None, "Energy transfer started after approval")
    if name.startswith("S3"):
        tA = first(sig, "SE_EVAuthStatus", 3); tF = first(sig, "SE_EVAuthStatus", 1)
        ok(tF is not None and tA is not None, f"Authentication failed at {tF / 1000:.2f} s")
        tAuthEntry = min(t for t, r in [(r["t"] * 1000, r) for r in log] if r["st"] == M.AUTH)
        ok(tF is not None and 59900 <= tF - tAuthEntry <= 60300, f"Failure {(tF - tAuthEntry) / 1000:.2f} s after authentication started (60 s)")
        ok(env["EnvEVSE_ErrorCode"] == 603 and log[-1]["st"] == M.B1, f"Error code {env['EnvEVSE_ErrorCode']}, final state {M.STATE_NAME[log[-1]['st']]}")
        ok(tStat is None and imax == 0, "No energy transfer")
    if name.startswith("S4"):
        tLast = max(t for t in ts[0x500] if t <= 30000)
        tErr = first(sig, "SE_CANCommFail", 1)
        tI0 = next((r["t"] * 1000 for r in log if r["t"] * 1000 > 30000 and r["i"] == 0), None)
        ok(tErr is not None and 1000 <= tErr - tLast <= 1200, f"CAN timeout flagged {(tErr - tLast) / 1000:.2f} s after last 500H")
        ok(tI0 is not None and tI0 - tLast <= 1300, f"Output current 0 A {(tI0 - tLast) / 1000:.2f} s after last 500H")
        ok(env["EnvEVSE_ErrorCode"] == 304, f"Error code {env['EnvEVSE_ErrorCode']}")
    if name.startswith("S5"):
        pa = [v for t, v in sig.get("SE_AvailDCPower", [])]
        ok(min(pa) < 900, f"Advertised power reduced (min {min(pa)} W)")
        ok(len(tch) >= 1, f"Available current re-advertised during transfer: {[ (round(t / 1000, 1), v) for t, v in sig['SE_AvailDCCurrent'] if t > tStat]}")
    if name.startswith("S6"):
        ok(first(sig, "SE_WaitForAuth", 1) is None, "WaitForAuth = 0 (skip authentication)")
        ok(first(sig, "SE_StopControl", 1) is not None and env["EnvEVSE_ErrorCode"] == 601, "Charger-initiated normal stop (I601)")
    if name.startswith("S7"):
        ok(first(sig, "SE_EVIncompatibility", 0) is None and env["EnvEVSE_ErrorCode"] == 306 and tStat is None, "Incompatible kept, E306, no energy transfer")
    if name.startswith("S8"):
        ok(first(sig, "SE_ShortCircuitFail", 1) is not None and env["EnvEVSE_ErrorCode"] == 207 and tStat is None, "Short-circuit failure flagged, E207, no energy transfer")
    ev = env["_events"]
    def ev_first(after, cond):
        return next((x["t"] for x in ev if x["t"] >= after and cond(x)), None)
    # V900 rule for every scenario: relays never close without PP valid
    if tStat:
        pps = [x for x in ev if x["t"] <= tStat][-1]["pps"]
        ok(pps == M.PP_VALID, f"PP valid when energy transfer started (PP state {pps})")
    if name.startswith("S9"):
        tU = 25000
        tE = ev_first(tU, lambda x: x["err"] == 302); tI = ev_first(tU, lambda x: x["i0"]); tA = ev_first(tU, lambda x: x["st"] == M.A)
        ok(tE is not None and tI is not None and tI - tU <= 30, f"PP-loss emergency E302 at +{tE - tU} ms, current 0 A at +{tI - tU} ms (limit 30 ms)")
        ok(tA is not None and env["EnvEVSE_ErrorCode"] == 302, f"State A at +{tA - tU} ms, code E302 kept for the user")
    if name.startswith("S10"):
        tE = ev_first(500, lambda x: x["err"] == 301)
        ok(tE is not None and tE - 500 <= 100, f"PP fault band detected: E301 {tE - 500} ms after plug-in (limit 100 ms)")
        ok(0x500 not in ts and tStat is None and imax == 0, "Scooter silent (its PP-Detect reads PP-R open), no energy transfer")
        ok(max(r["pp"] for r in log) > 2.0 and log[-1]["pps"] == M.PP_FAULT, f"V_PP {max(r['pp'] for r in log):.2f} V, PP state Fault")
    if name.startswith("S11"):
        tF = 30000
        tE = ev_first(tF, lambda x: x["err"] == 308); tI = ev_first(tF, lambda x: x["i0"])
        ok(tE is not None and tE - tF <= 30, f"Current collapse: emergency E308 {tE - tF} ms after the contactor opened (limit 30 ms)")
        ok(first(sig, "SE_ChargingSysError", 1, tF) is not None and log[-1]["st"] in (M.ESTOP, M.EHOLD), f"508H ChargingSysError set; final state {M.STATE_NAME[log[-1]['st']]}")
    if name.startswith("S12"):
        tB1 = ev_first(500, lambda x: x["st"] == M.B1); tE = ev_first(500, lambda x: x["err"] == 305)
        ok(tB1 is not None and tE is not None and 6000 <= tE - tB1 <= 6100, f"Handshake timeout E305 {(tE - tB1) / 1000:.2f} s after B1 (PP valid)")
        ok(0x500 not in ts and tStat is None and imax == 0 and first(sig, "SE_Ready", 1) is None, "EV never sends, Ready never set, never energised (SAF-009)")
    return R

summary = {}
for name, desc, dur, acts, kw in SCEN:
    frames, log, env = M.run(dur, acts, **kw)
    M.write_asc(os.path.join(OUT, f"V900_{name}.asc"), frames, desc)
    res = check(name, frames, log, env)
    json.dump(dict(log=log, events=env["_events"]), open(os.path.join(OUT, f"_{name}_log.json"), "w"))
    summary[name] = dict(desc=desc, frames=len(frames), results=res, end_state=M.STATE_NAME[log[-1]["st"]], err=env["EnvEVSE_ErrorCode"])
    nf = sum(1 for r in res if r[0] == "FAIL")
    print(f"\n== {name}: {desc}\n   frames {len(frames)}, end state {M.STATE_NAME[log[-1]['st']]}, code {env['EnvEVSE_ErrorCode']}, FAIL {nf}")
    for r in res:
        if r[0] == "FAIL" or "cycle" not in r[1]: print("  ", r[0], r[1])
json.dump(summary, open(os.path.join(OUT, "_summary.json"), "w"), indent=1)
print("\nTOTAL FAIL:", sum(1 for s in summary.values() for r in s["results"] if r[0] == "FAIL"))
