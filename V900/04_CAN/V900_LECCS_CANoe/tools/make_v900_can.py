# -*- coding: utf-8 -*-
"""Build the V900 CANoe package from the T7-D09 package: same protocol DBC (frames / signals unchanged),
PP-only detection (no control pilot), PP fault E301, PP-loss emergency E302, current-collapse emergency E308,
standard-EV-needs-CP case (E305). Every change is a text patch on the T7-D09 sources, listed below (V-66 in v900_delta.py)."""
import os, re, shutil
SRC = "/home/claude/t7d/can"
DST = "/home/claude/t7d/v900/can"

FILES = {  # source -> destination (relative)
    "tools/spec.py": "tools/spec.py", "tools/gen_dbc.py": "tools/gen_dbc.py", "tools/refmodel.py": "tools/refmodel.py",
    "tools/scenarios.py": "tools/scenarios.py", "tools/capl_lint.py": "tools/capl_lint.py", "tools/parse_trc.py": "tools/parse_trc.py",
    "tools/build_kmatrix.py": "tools/build_kmatrix.py",
    "pkg/capl/EVSE_T7D09.can": "pkg/capl/EVSE_V900.can", "pkg/capl/EV_Scooter.can": "pkg/capl/EV_Scooter_V900.can",
    "pkg/capl/T7D09_TestModule.can": "pkg/capl/V900_TestModule.can",
}


def rename(t):
    t = t.replace("T7D09SN000000123", "V900SN0000000123")
    t = t.replace("EVSE_T7D09.can", "EVSE_V900.can").replace("EV_Scooter.can", "EV_Scooter_V900.can")
    t = t.replace("T7D09_TestModule", "V900_TestModule").replace("T7D09_SimControl", "V900_SimControl")
    t = re.sub(r"SE-([A-Za-z]+)-T7D-", r"SE-\1-V900-", t)
    return t.replace("T7D09", "V900").replace("T7-D09", "V900")


P = {}  # destination file -> list of (old, new, count)
def patch(f, old, new, n=1): P.setdefault(f, []).append((old, new, n))

# ===================================================================================================== DBC generator (control DBC only)
patch("tools/gen_dbc.py", '''    ("EnvEVSE_Fault", 0, 0, 5, "", 0, "Fault injected in the charger (key F cycles).",
     {0: "None", 1: "DC_Over_Voltage", 2: "Short_Circuit_Test_Fail", 3: "Over_Temperature", 4: "Insulation_Fault", 5: "CAN_Silent"}),''',
      '''    ("EnvEVSE_Fault", 0, 0, 6, "", 0, "Fault injected in the charger (key F cycles). 6 = PP-R open in the cable (V_PP about 4.75 V, PP fault band).",
     {0: "None", 1: "DC_Over_Voltage", 2: "Short_Circuit_Test_Fail", 3: "Over_Temperature", 4: "Insulation_Fault", 5: "CAN_Silent", 6: "PP_R_Open"}),''')
patch("tools/gen_dbc.py", '''    ("EnvEV_Fault", 0, 0, 3, "", 0, "Fault injected in the scooter (key E cycles).",
     {0: "None", 1: "High_Batt_Temp", 2: "CAN_Silent", 3: "Wrong_Protocol"}),''',
      '''    ("EnvEV_Fault", 0, 0, 5, "", 0, "Fault injected in the scooter (key E cycles). 4 = scooter opens its battery contactor under load without a CAN stop; 5 = standard Type 7 EV that waits for CP and never starts CAN.",
     {0: "None", 1: "High_Batt_Temp", 2: "CAN_Silent", 3: "Wrong_Protocol", 4: "Contactor_Opens_Under_Load", 5: "Standard_EV_Needs_CP"}),''')
patch("tools/gen_dbc.py", '''    ("EnvEVSE_CP_V", 1, 0, 12, "V", 11.6, "Simulated CP voltage seen by the charger (output): ~11.6 V none, >8-12 V wait, >4-8 V permission, 0-4 V error.", {}),''',
      '''    ("EnvEVSE_PP_V", 1, 0, 6, "V", 0, "PP sense voltage V(PP-PE) seen by the charger (output): < 0.30 V not connected, 0.45-0.90 V valid (0.652 V nominal), > 2.0 V or between bands fault (PP-R open 4.75 V). V900 has no CP.", {}),
    ("EnvEVSE_PPState", 0, 0, 2, "", 0, "Debounced PP classification in the charger (output, 10 ms).", {0: "Not_Connected", 1: "Valid", 2: "Fault"}),
    ("EnvEV_Contactor", 0, 0, 1, "", 0, "Scooter battery contactor (output).", {0: "Open", 1: "Closed"}),''')
patch("tools/gen_dbc.py", "I601-I603 info (e.g. 603 = I603 authentication failed, 304 = E304 CAN timeout).",
      "I601-I603 info (e.g. 603 = I603 authentication failed, 304 = E304 CAN timeout, 301 = E301 PP fault band, 302 = E302 PP-loss emergency, 308 = E308 EV contactor opened under load).")

# ===================================================================================================== Python reference model
R = "tools/refmodel.py"
patch(R, '''V_UNLATCH = 10.0                                    # V, connector voltage below which unlatching is safe''',
      '''V_UNLATCH = 10.0                                    # V, connector voltage below which unlatching is safe
# V900: PP-only detection, no control pilot (deviation D-01); SOR Calcs I, SYS-CHG-021/022, SSR-CTL-002, SYS-PRT-018
VPP_VALID, VPP_OPEN = 0.652, 4.745                  # V: scooter PP-Detect 5 V via 1 kOhm into PP-R 150 Ohm || 1 MOhm; PP-R open
PP_NC, PP_VALID, PP_FAULT = 0, 1, 2
T_PP_CLASS, T_PP_EM, T_PP_UNPLUG, T_COLLAPSE = 10, 20, 100, 5   # ms: classification debounce, HW emergency filter, end of session, current collapse
T_DC_BREAK = 30                                     # ms: on withdrawal the DC contacts part this long after PP (PP is first-break)

def pp_class(v):
    if v < 0.30: return PP_NC
    if 0.45 <= v <= 0.90: return PP_VALID
    return PP_FAULT''')
patch(R, "EnvEVSE_ErrorCode=0, EnvEVSE_CP_V=11.6,", "EnvEVSE_ErrorCode=0, EnvEVSE_PP_V=0.0, EnvEVSE_PPState=0, EnvEV_Contactor=0,")
patch(R, '''        self.bus, self.env = bus, env
        self.reset()''', '''        self.bus, self.env = bus, env
        self.ppRaw, self.ppState, self.tPPRaw, self.tPPBad, self.lastRx = PP_NC, PP_NC, 0, -1, -1000000
        self.reset()''')
patch(R, '''        self.rx = {}; self.rxT = {}; self.vin = [0] * 17; self.vinSeen = set(); self.authT = -1
        self.cnt = 0''', '''        self.rx = {}; self.rxT = {}; self.vin = [0] * 17; self.vinSeen = set(); self.authT = -1
        self.cnt = 0
        self.rxInA, self.iMeas, self.tCollapse = 0, 0.0, -1''')
patch(R, '''        if self.state == A: return
        self.rxT[fid] = t''', '''        self.lastRx = t
        if self.state == A: self.rxInA = 1; return
        self.rxT[fid] = t''')
patch(R, "if code in (305, 207, 208, 204, 304, 307): self.sysErr = 1", "if code in (301, 305, 207, 208, 204, 304, 307): self.sysErr = 1")
patch(R, '''    def power_limit(self):''', '''    def emergency(self, t, code):
        """Emergency shutdown through the independent hardware path: relays open at once (SF-01 PP loss, SF-07 current collapse)."""
        self.err, self.sysErr, self.stopCtl, self.ready, self.status = code, 1, 1, 0, 0
        self.relays, self.iOut, self.iMeas, self.iCmd = 0, 0.0, 0.0, 0.0
        self.env["EnvEVSE_ErrorCode"] = code
        self.set_state(t, ESTOP)

    def pp_voltage(self):
        e = self.env
        if not e["EnvEV_Plugged"]: return 0.0
        if e["EnvEVSE_Fault"] == 6: return VPP_OPEN
        return VPP_VALID

    def power_limit(self):''')
patch(R, '''        plugged = e["EnvEV_Plugged"]
        if not plugged:
            if self.state != A:
                self.reset(); self.set_state(t, A); e["EnvEVSE_ErrorCode"] = 0
            self.outputs(); return
        if self.state == A:
            self.reset(); self.set_state(t, B1); self.tB1 = t
            self.waitAuth = 0 if e["EnvEVSE_AnyVehicle"] else 1
        st = self.state''', '''        # ---- PP sense (V900: no control pilot)
        vpp = self.pp_voltage(); raw = pp_class(vpp)
        if raw != self.ppRaw: self.ppRaw, self.tPPRaw = raw, t
        if raw != self.ppState and t - self.tPPRaw >= T_PP_CLASS: self.ppState = raw
        e["EnvEVSE_PP_V"], e["EnvEVSE_PPState"] = vpp, self.ppState
        # hardware emergency path: PP outside the valid window while energised (20 ms filter, relays open <= 30 ms)
        if self.relays and raw != PP_VALID:
            if self.tPPBad < 0: self.tPPBad = t
            if t - self.tPPBad >= T_PP_EM: self.emergency(t, 302)
        else: self.tPPBad = -1
        if self.ppState == PP_NC and self.state != A and t - self.tPPRaw >= T_PP_UNPLUG and t - self.lastRx > 200:
            keep = self.err == 302
            self.reset(); self.set_state(t, A); e["EnvEVSE_ErrorCode"] = 302 if keep else 0
        if self.state == A:
            if self.ppState == PP_VALID or self.rxInA:
                self.reset(); self.set_state(t, B1); self.tB1 = t; e["EnvEVSE_ErrorCode"] = 0
                self.waitAuth = 0 if e["EnvEVSE_AnyVehicle"] else 1
            elif self.ppState == PP_FAULT:
                self.reset(); self.fail(t, 301)
            else:
                self.outputs(); return
        if self.ppState == PP_FAULT and not self.relays and self.state not in (ESTOP, EHOLD):
            self.fail(t, 301)
        st = self.state''')
patch(R, '''            if self.g("EV_ConnectorLatchStatus") and self.g("EV_ChargingEnabled"):''',
      '''            if self.g("EV_ConnectorLatchStatus") and self.g("EV_ChargingEnabled") and self.ppState == PP_VALID:''')
patch(R, "if abs(self.vOut - vb) < 2.0: self.relays, self.status = 1, 1; self.set_state(t, CHG)",
      "if abs(self.vOut - vb) < 2.0 and self.ppState == PP_VALID: self.relays, self.status = 1, 1; self.set_state(t, CHG)")
patch(R, '''            self.iOut = max(0.0, min(self.iOut, self.pMax / vref))              # input-current limit acts at once (PFC)
            self.vOut = e["EnvEV_BattVoltage"] + self.iOut * R_CABLE
            self.energyWh += self.vOut * self.iOut * dt / 3600.0
        elif self.state not in (PRE,):
            self.iOut = 0.0''', '''            self.iOut = max(0.0, min(self.iOut, self.pMax / vref))              # input-current limit acts at once (PFC)
            self.iMeas = self.iOut if e["EnvEV_Contactor"] else 0.0             # EV contactor open: load gone, current collapses
            if self.iOut > 2.0 and self.iMeas < 0.1 * self.iOut:                # HW current-collapse detector (SYS-PRT-018, SF-07)
                if self.tCollapse < 0: self.tCollapse = t
                if t - self.tCollapse >= T_COLLAPSE: self.emergency(t, 308)
            else: self.tCollapse = -1
            if self.relays:
                self.vOut = e["EnvEV_BattVoltage"] + self.iMeas * R_CABLE
                self.energyWh += self.vOut * self.iMeas * dt / 3600.0
        elif self.state not in (PRE,):
            self.iOut = self.iMeas = 0.0''')
patch(R, '''        e["EnvEVSE_OutV"], e["EnvEVSE_OutI"] = round(self.vOut, 2), round(self.iOut, 3)
        e["EnvEVSE_OutP"], e["EnvEVSE_EnergyWh"] = round(self.vOut * self.iOut, 1), round(self.energyWh, 2)
        if not e["EnvEV_Plugged"]: cp = 11.6
        elif self.state in (ESTOP, EHOLD) and self.err in (207, 208): cp = 0.0
        elif self.g("EV_ChargingEnabled"): cp = 6.0
        else: cp = 9.0
        e["EnvEVSE_CP_V"] = cp''', '''        e["EnvEVSE_OutV"], e["EnvEVSE_OutI"] = round(self.vOut, 2), round(self.iMeas, 3)
        e["EnvEVSE_OutP"], e["EnvEVSE_EnergyWh"] = round(self.vOut * self.iMeas, 1), round(self.energyWh, 2)''')
patch(R, "SE_DCOutputCurrent=round(self.iOut, 1)", "SE_DCOutputCurrent=round(self.iMeas, 1)")
patch(R, '''        self.phase = P_OFF; self.rx = {}; self.rxT = {}; self.cnt = 0''', '''        self.phase = P_OFF; self.rx = {}; self.rxT = {}; self.cnt = 0; self.contactor = 0; self.tUnplug = -1000000''')
patch(R, '''        if not e["EnvEV_Plugged"]:
            self.phase = P_OFF; e["EnvEV_BattVoltage"] = 0.0; return''', '''        if not e["EnvEV_Plugged"] or e["EnvEVSE_Fault"] == 6:      # scooter PP-Detect: unplugged, or PP-R open reads as not connected
            if self.phase != P_OFF: self.phase, self.tUnplug = P_OFF, t
            dc = self.contactor and t - self.tUnplug < T_DC_BREAK     # PP is the first-break contact: DC pins part 30 ms later
            if not dc: self.contactor = 0; e["EnvEV_BattVoltage"] = 0.0
            e["EnvEV_Contactor"] = 1 if dc else 0
            return''')
patch(R, '''        elif ph == P_CHARGING:
            if (t - self.tPhase) % 100 < TICK:''', '''        elif ph == P_CHARGING:
            if e["EnvEV_Fault"] == 4 and self.contactor: self.contactor = 0      # opens its contactor under load, no CAN stop
            if (t - self.tPhase) % 100 < TICK:''')
patch(R, '''        self.transmit(t, vb, i)

    def est_min''', '''        e["EnvEV_Contactor"] = self.contactor
        self.transmit(t, vb, i)

    def est_min''')
patch(R, '''        if e["EnvEV_Fault"] == 2: return                               # CAN silent''',
      '''        if e["EnvEV_Fault"] in (2, 5): return                          # CAN silent, or standard EV waiting for CP''')
patch(R, '''    log = []
    for t in range(0, int(duration_s * 1000) + 1, TICK):''', '''    log = []; events = []; last = None
    for t in range(0, int(duration_s * 1000) + 1, TICK):''')
patch(R, '''        ev.tick(t); evse.tick(t)
        if t % 100 == 0:''', '''        ev.tick(t); evse.tick(t)
        cur = (env["EnvEVSE_State"], env["EnvEVSE_ErrorCode"], env["EnvEVSE_OutI"] == 0, env["EnvEVSE_PPState"])
        if cur != last: events.append(dict(t=t, st=cur[0], err=cur[1], i0=cur[2], pps=cur[3])); last = cur
        if t % 100 == 0:''')
patch(R, '''                            cp=env["EnvEVSE_CP_V"], wh=env["EnvEVSE_EnergyWh"]))
    return bus.frames, log, env''', '''                            pp=env["EnvEVSE_PP_V"], pps=env["EnvEVSE_PPState"], wh=env["EnvEVSE_EnergyWh"]))
    env["_events"] = events
    return bus.frames, log, env''')

# ===================================================================================================== scenarios
S = "tools/scenarios.py"
patch(S, '''    ("S9_Unplug_Under_Load", "Connector pulled at 25 s while charging: emergency stop, current to 0 at once", 30,
     [(500, "EnvEV_Plugged", 1), (25000, "EnvEV_Plugged", 0)], dict()),''', '''    ("S9_Unplug_Under_Load", "Connector pulled at 25 s while charging: PP leaves the valid window, emergency stop E302 within 30 ms, then state A", 30,
     [(500, "EnvEV_Plugged", 1), (25000, "EnvEV_Plugged", 0)], dict()),
    ("S10_PP_R_Open", "PP-R open in the cable (V_PP about 4.75 V): PP fault band, E301, scooter stays silent, no energy transfer", 6,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEVSE_Fault=6)),
    ("S11_EV_Contactor_Opens", "Scooter opens its battery contactor under load at 30 s without a CAN stop: current collapse, emergency E308 within 30 ms", 35,
     [(500, "EnvEV_Plugged", 1), (30000, "EnvEV_Fault", 4)], dict()),
    ("S12_Standard_EV_Needs_CP", "Standard Type 7 EV that waits for CP never starts CAN: handshake timeout E305 after 6 s, never energised", 9,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEV_Fault=5)),''')
patch(S, '''    if name.startswith("S9"):
        tU = 25000
        nxt = [r for r in log if r["t"] * 1000 >= tU]
        ok(nxt[0]["i"] == 0 and nxt[0]["st"] == M.A, "Current 0 and state A at the tick of unplugging")''', '''    ev = env["_events"]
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
        ok(0x500 not in ts and tStat is None and imax == 0 and first(sig, "SE_Ready", 1) is None, "EV never sends, Ready never set, never energised (SAF-009)")''')
patch(S, '''        ok(first(sig, "SE_ShortCircuitFail", 1) is not None and env["EnvEVSE_ErrorCode"] == 207 and tStat is None, "Short-circuit failure flagged, E207, no energy transfer")''',
      '''        ok(first(sig, "SE_ShortCircuitFail", 1) is not None and env["EnvEVSE_ErrorCode"] == 207 and tStat is None, "Short-circuit failure flagged, E207, no energy transfer")''')
patch(S, '''    json.dump(log, open(os.path.join(OUT, f"_{name}_log.json"), "w"))''', '''    json.dump(dict(log=log, events=env["_events"]), open(os.path.join(OUT, f"_{name}_log.json"), "w"))''')

patch(S, '''    if name.startswith("S1"):''', '''    if name.startswith("S1_"):''')

# ===================================================================================================== CAN matrix workbook
K = "tools/build_kmatrix.py"
patch(K, '''C.DATE = "02-Dec-2026"''', '''C.DATE = "02-Dec-2026"
C.SUB = "900 W DC-only charger, Type 7 connector, PP-only (no CP) - Model V900"; C.title.__defaults__ = ("A", C.SUB)''')
patch(K, '''    (0, "A_Unplugged", "A", "No vehicle (CP 11.6 V).", "No transmission.", "Plug-in (CP / PP) -> 1"),''',
      '''    (0, "A_Unplugged", "A", "No vehicle (V_PP < 0.30 V). V900 has no CP.", "No transmission.", "PP valid (0.45-0.90 V, 10 ms) or first EV frame -> 1. PP fault band -> 10 (E301)."),''')
patch(K, '''"Waits for 503H latched = 1 and 500H EV charging enabled = 1."''', '''"Waits for 503H latched = 1 and 500H EV charging enabled = 1 with PP valid (no CP permission in V900)."''')
patch(K, '''Mains < 176 V or > 276 V for 1 s -> 10 (E103 / E101). Unplug -> 0 at once.", "-"),''',
      '''Mains < 176 V or > 276 V for 1 s -> 10 (E103 / E101). PP fault band before energising -> 10 (E301). PP outside the valid window while energised -> relays open by the hardware path in <= 30 ms (E302). Current collapse (EV contactor open) -> relays open (E308). PP not connected for 100 ms -> 0.", "-"),''')
patch(K, '''"Error shutdown; CP shown 0 V", "Charger fault 2", "P-16"),''', '''"Error shutdown", "Charger fault 2", "P-16"),''')
patch(K, '''    ("E304", "CAN timeout (1000 ms)",''', '''    ("E301", "PP fault band (> 2.0 V, e.g. PP-R open, or between bands)", "508H ChargingSysError", "Error shutdown before energising", "Charger fault 6 (PP-R open)", "P-22"),
    ("E302", "PP loss while energised (emergency)", "508H ChargingSysError", "Relays open by the hardware path <= 30 ms (20 ms filter)", "Unplug under load", "P-23"),
    ("E304", "CAN timeout (1000 ms)",''')
patch(K, '''"Scooter never sends (EV fault 2 before plug-in)", "P-26"),''', '''"Scooter never sends (EV fault 2 before plug-in; EV fault 5 standard EV waiting for CP)", "P-26"),''')
patch(K, '''    ("E401", "Over-temperature",''', '''    ("E308", "EV opened its contactor under load (current collapse)", "508H ChargingSysError", "Relays open by the hardware path <= 30 ms", "EV fault 4", "P-40"),
    ("E401", "Over-temperature",''')
patch(K, '''    ("TC-12", "Unplug under load: current 0 at once, state A", "S9", "SYS-CHG-016, SYS-PRT-013", "DV-PRT"),''',
      '''    ("TC-12", "Unplug under load: E302, current 0 A within 30 ms, then state A", "S9", "SYS-CHG-007/016, SSR-CTL-002", "DV-SAF-02"),
    ("TC-13", "PP sense: < 0.30 V unplugged, 0.45-0.90 V plugged; session starts without CP", "S1", "SYS-CHG-004/009/021/022", "DV-CTL-01"),
    ("TC-14", "PP-R open: E301 within 100 ms, no energy transfer", "S10", "SYS-CHG-006", "DV-CTL-01"),
    ("TC-15", "Scooter opens its contactor under load: E308 within 30 ms", "S11", "SYS-PRT-018", "DV-SAF-02, DV-CTL-03"),
    ("TC-16", "Standard Type 7 EV that needs CP: E305 after 6 s, never energised", "S12", "SYS-SAF-009", "DV-INT-01"),''')
patch(K, '''], WD, center=(1,), bold_first=False)''', '''    (14, "V900: no control pilot", "V900 has no CP (deviation D-01, V900-CIA-001). Detection by PP sense (0.652 V nominal) plus CAN; permission = PP valid + 503H latch + 500H enable.",
     "No DBC change: CP is not a CAN signal, so frames and signals equal the T7-D09 DBC. E301 / E302 now mean PP fault / PP loss; E308 added (current collapse)."),
], WD, center=(1,), bold_first=False)''')

# ===================================================================================================== CAPL: charger
E = "pkg/capl/EVSE_V900.can"
patch(E, '''   Same logic, states, timings and error codes as tools/refmodel.py (verified against 9 scenarios).''',
      '''   V900: NO CONTROL PILOT (deviation D-01). Detection by PP sense (V_PP 0.652 V nominal, valid 0.45-0.90 V) or the first EV
   frame; permission = PP valid + 503H latch + 500H enable; PP fault band -> E301; PP outside the window while energised ->
   20 ms hardware filter -> relays open (E302); current collapse when the scooter opens its contactor under load -> E308.
   Same logic, states, timings and error codes as tools/refmodel.py (verified against 12 scenarios).''')
patch(E, '''     E101 mains over-voltage        E103 mains under-voltage          E204 DC over-voltage (EV limit)''',
      '''     E101 mains over-voltage        E103 mains under-voltage          E204 DC over-voltage (EV limit)
     E301 PP fault band             E302 PP loss (emergency)          E308 EV contactor opened under load''')
patch(E, '''  const float K_DISCHARGE  = 0.97368;  // exp(-4 ms / 150 ms): output capacitor discharge per tick''',
      '''  const float K_DISCHARGE  = 0.97368;  // exp(-4 ms / 150 ms): output capacitor discharge per tick

  // ---------------- V900 PP sense (SOR Calcs I, SYS-CHG-021/022, SSR-CTL-002, SYS-PRT-018)
  const float VPP_VALID    = 0.652;    // V: scooter PP-Detect 5 V via 1 kOhm into PP-R 150 Ohm || 1 MOhm
  const float VPP_OPEN     = 4.745;    // V: PP-R open (fault band)
  const int   PP_NC = 0;   const int PP_VALID = 1;   const int PP_FAULT = 2;
  const long  T_PP_CLASS   = 10;       // ms: classification debounce
  const long  T_PP_EM      = 20;       // ms: hardware window-comparator filter (relays open <= 30 ms)
  const long  T_PP_UNPLUG  = 100;      // ms: PP not connected -> end of session (state A)
  const long  T_COLLAPSE   = 5;        // ms: current-collapse detector''')
patch(E, '''  float gVOut, gIOut, gICmd, gEnergyWh, gPMax, gIAdv, gConfVlim;''', '''  float gVOut, gIOut, gICmd, gEnergyWh, gPMax, gIAdv, gConfVlim;
  float gIMeas;                                    // measured output current (0 when the EV contactor is open)
  int   gPPRaw, gPPState, gRxInA;
  long  gTPPRaw, gTPPBad, gTCollapse, gLastRx;''')
patch(E, '''  gCnt = 0;
}''', '''  gCnt = 0;
  gRxInA = 0; gIMeas = 0; gTCollapse = -1;
}''')
patch(E, "if (code == 305 || code == 207", "if (code == 301 || code == 305 || code == 207")
patch(E, '''// available output power from mains voltage and ambient temperature (SOR Calcs B and E)''', '''// emergency shutdown through the independent hardware path: relays open at once (SF-01 PP loss, SF-07 current collapse)
void evseEmergency(int code)
{
  gErr = code; gSysErr = 1; gStopCtl = 1; gReady = 0; gStatus = 0;
  gRelays = 0; gIOut = 0; gIMeas = 0; gICmd = 0;
  putValue(EnvEVSE_ErrorCode, code);
  write("[EVSE %9.3f s] EMERGENCY E%d: relays opened by the hardware path", nowMs() / 1000.0, code);
  evseSetState(ST_ESTOP);
}

// PP sense voltage seen by the charger: scooter PP-Detect source through PP-R (no CP in V900)
float ppVoltage()
{
  if (!getValue(EnvEV_Plugged)) return 0.0;
  if (getValue(EnvEVSE_Fault) == 6) return VPP_OPEN;
  return VPP_VALID;
}

int ppClass(float v)
{
  if (v < 0.30) return PP_NC;
  if (v >= 0.45 && v <= 0.90) return PP_VALID;
  return PP_FAULT;
}

// available output power from mains voltage and ambient temperature (SOR Calcs B and E)''')
patch(E, '''  float dt, vs, ta, vb, vlim, vref, iNow, up, dn;
  int   plugged, st, bad, fault, approve, uStop;''', '''  float dt, vs, ta, vb, vlim, vref, iNow, up, dn, vpp;
  int   st, bad, fault, approve, uStop, ppNow, keepCode;''')
patch(E, '''  plugged = getValue(EnvEV_Plugged);

  if (!plugged)                                        // CP / PP lost: emergency stop, back to A
  {
    if (gState != ST_A) { evseSetState(ST_A); evseReset(); putValue(EnvEVSE_ErrorCode, 0); }
    evseOutputs();
    return;
  }
  if (gState == ST_A)
  {
    evseReset(); evseSetState(ST_B1); gTB1 = t;
    if (getValue(EnvEVSE_AnyVehicle) == 1) gWaitAuth = 0; else gWaitAuth = 1;
  }''', '''  // ---------------- PP sense (V900: no control pilot)
  vpp = ppVoltage();
  ppNow = ppClass(vpp);
  if (ppNow != gPPRaw) { gPPRaw = ppNow; gTPPRaw = t; }
  if (ppNow != gPPState && t - gTPPRaw >= T_PP_CLASS) gPPState = ppNow;
  putValue(EnvEVSE_PP_V, vpp);
  putValue(EnvEVSE_PPState, gPPState);
  if (gRelays && ppNow != PP_VALID)                      // hardware path: PP outside the valid window while energised
  {
    if (gTPPBad < 0) gTPPBad = t;
    if (t - gTPPBad >= T_PP_EM) evseEmergency(302);
  }
  else gTPPBad = -1;
  if (gPPState == PP_NC && gState != ST_A && t - gTPPRaw >= T_PP_UNPLUG && t - gLastRx > 200)
  {
    keepCode = (gErr == 302);
    evseSetState(ST_A); evseReset();
    if (keepCode) putValue(EnvEVSE_ErrorCode, 302); else putValue(EnvEVSE_ErrorCode, 0);
  }
  if (gState == ST_A)
  {
    if (gPPState == PP_VALID || gRxInA)
    {
      evseReset(); evseSetState(ST_B1); gTB1 = t; putValue(EnvEVSE_ErrorCode, 0);
      if (getValue(EnvEVSE_AnyVehicle) == 1) gWaitAuth = 0; else gWaitAuth = 1;
    }
    else if (gPPState == PP_FAULT) { evseReset(); evseFail(301); }
    else { evseOutputs(); return; }
  }
  if (gPPState == PP_FAULT && !gRelays && gState != ST_ESTOP && gState != ST_EHOLD) evseFail(301);''')
patch(E, "if (gRxLatch && gRxEnabled) { gSafe = 0; evseSetState(ST_SCT); }", "if (gRxLatch && gRxEnabled && gPPState == PP_VALID) { gSafe = 0; evseSetState(ST_SCT); }")
patch(E, "if (fAbs(gVOut - vb) < 2.0) { gRelays = 1;", "if (fAbs(gVOut - vb) < 2.0 && gPPState == PP_VALID) { gRelays = 1;")
patch(E, '''    gIOut = fMax(0, fMin(gIOut, gPMax / vref));                     // input-current limit acts at once
    gVOut = getValue(EnvEV_BattVoltage) + gIOut * R_CABLE;
    gEnergyWh = gEnergyWh + gVOut * gIOut * dt / 3600.0;
  }
  else if (gState != ST_PRE)
  {
    gIOut = 0;''', '''    gIOut = fMax(0, fMin(gIOut, gPMax / vref));                     // input-current limit acts at once
    if (getValue(EnvEV_Contactor)) gIMeas = gIOut; else gIMeas = 0;  // EV contactor open: load gone, current collapses
    if (gIOut > 2.0 && gIMeas < 0.1 * gIOut)                          // hardware current-collapse detector (SYS-PRT-018, SF-07)
    {
      if (gTCollapse < 0) gTCollapse = t;
      if (t - gTCollapse >= T_COLLAPSE) evseEmergency(308);
    }
    else gTCollapse = -1;
    if (gRelays)
    {
      gVOut = getValue(EnvEV_BattVoltage) + gIMeas * R_CABLE;
      gEnergyWh = gEnergyWh + gVOut * gIMeas * dt / 3600.0;
    }
  }
  else if (gState != ST_PRE)
  {
    gIOut = 0; gIMeas = 0;''')
patch(E, '''void evseOutputs()
{
  float cp;
  putValue(EnvEVSE_OutV, gVOut);
  putValue(EnvEVSE_OutI, gIOut);
  putValue(EnvEVSE_OutP, gVOut * gIOut);
  putValue(EnvEVSE_EnergyWh, gEnergyWh);
  if (!getValue(EnvEV_Plugged)) cp = 11.6;
  else if ((gState == ST_ESTOP || gState == ST_EHOLD) && (gErr == 207 || gErr == 208)) cp = 0.0;
  else if (gRxEnabled) cp = 6.0;
  else cp = 9.0;
  putValue(EnvEVSE_CP_V, cp);
}''', '''void evseOutputs()
{
  putValue(EnvEVSE_OutV, gVOut);
  putValue(EnvEVSE_OutI, gIMeas);
  putValue(EnvEVSE_OutP, gVOut * gIMeas);
  putValue(EnvEVSE_EnergyWh, gEnergyWh);
}''')
patch(E, "m509.SE_DCOutputCurrent.phys = gIOut;", "m509.SE_DCOutputCurrent.phys = gIMeas;")
patch(E, '''  if (gState == ST_A) return;
''', '''  gLastRx = nowMs();
  if (gState == ST_A) { gRxInA = 1; return; }
''', 7)
patch(E, '''  evseReset();
  putValue(EnvEVSE_State, ST_A);''', '''  evseReset();
  gPPRaw = PP_NC; gPPState = PP_NC; gTPPRaw = 0; gTPPBad = -1; gLastRx = -1000000;
  putValue(EnvEVSE_PP_V, 0); putValue(EnvEVSE_PPState, PP_NC);
  putValue(EnvEVSE_State, ST_A);''')
patch(E, '''  putValue(EnvEVSE_Fault, (getValue(EnvEVSE_Fault) + 1) % 6);
  write("[EVSE] charger fault = %d (0 none, 1 DC OV, 2 short-circuit test, 3 over-temp, 4 insulation, 5 CAN silent)", getValue(EnvEVSE_Fault));''',
      '''  putValue(EnvEVSE_Fault, (getValue(EnvEVSE_Fault) + 1) % 7);
  write("[EVSE] charger fault = %d (0 none, 1 DC OV, 2 short-circuit test, 3 over-temp, 4 insulation, 5 CAN silent, 6 PP-R open)", getValue(EnvEVSE_Fault));''')
patch(E, '''model started. Keys:''', '''model started (PP-only, no CP). Keys:''')

# ===================================================================================================== CAPL: scooter
V = "pkg/capl/EV_Scooter_V900.can"
patch(V, '''   Same logic and timings as tools/refmodel.py (class EV).''', '''   V900: the scooter starts CAN on its own PP detection (no CP). Fault 4 opens the battery contactor under load without
   a CAN stop (charger must detect the current collapse, E308); fault 5 models a standard Type 7 EV that waits for CP
   and never starts CAN (charger E305, never energised). An open PP-R (charger fault 6) reads as 'not connected'.
   Same logic and timings as tools/refmodel.py (class EV).''')
patch(V, '''  if (!getValue(EnvEV_Plugged))
  {
    if (gPhase != P_OFF) evSetPhase(P_OFF);
    putValue(EnvEV_BattVoltage, 0);
    return;
  }''', '''  if (!getValue(EnvEV_Plugged) || getValue(EnvEVSE_Fault) == 6)      // PP-Detect: unplugged, or PP-R open reads as not connected
  {
    if (gPhase != P_OFF) { evSetPhase(P_OFF); gTUnplug = t; }
    if (gContactor && t - gTUnplug < T_DC_BREAK) putValue(EnvEV_Contactor, 1);   // PP is first-break: DC pins part 30 ms later
    else { gContactor = 0; putValue(EnvEV_Contactor, 0); putValue(EnvEV_BattVoltage, 0); }
    return;
  }''')
patch(V, '''  const long T_CANTO = 1000;''', '''  const long T_CANTO = 1000;
  const long T_DC_BREAK = 30;      // ms: on withdrawal the DC contacts part this long after PP (PP is the first-break contact)''')
patch(V, '''  long  gTPhase;''', '''  long  gTPhase;
  long  gTUnplug;''')
patch(V, '''  else if (ph == P_CHARGING)
  {
    if ((t - gTPhase) % 100 < TICK_MS)''', '''  else if (ph == P_CHARGING)
  {
    if (getValue(EnvEV_Fault) == 4 && gContactor)                     // opens its contactor under load, no CAN stop
    {
      gContactor = 0;
      write("[EV   %9.3f s] battery contactor OPENED under load (fault 4, no CAN stop)", t / 1000.0);
    }
    if ((t - gTPhase) % 100 < TICK_MS)''')
patch(V, '''  evTransmit(vb, i);
}''', '''  putValue(EnvEV_Contactor, gContactor);
  evTransmit(vb, i);
}''')
patch(V, '''  if (getValue(EnvEV_Fault) == 2) return;                            // CAN silent fault''',
      '''  if (getValue(EnvEV_Fault) == 2 || getValue(EnvEV_Fault) == 5) return;   // CAN silent, or standard EV waiting for CP''')
patch(V, '''  putValue(EnvEV_Fault, (getValue(EnvEV_Fault) + 1) % 4);
  write("[EV] scooter fault = %d (0 none, 1 high battery temp, 2 CAN silent, 3 wrong protocol)", getValue(EnvEV_Fault));''',
      '''  putValue(EnvEV_Fault, (getValue(EnvEV_Fault) + 1) % 6);
  write("[EV] scooter fault = %d (0 none, 1 high battery temp, 2 CAN silent, 3 wrong protocol, 4 contactor opens under load, 5 standard EV needs CP)", getValue(EnvEV_Fault));''')

# ===================================================================================================== CAPL: test module
T = "pkg/capl/V900_TestModule.can"
patch(T, '''   Same checks as tools/scenarios.py. Total run time about 4 minutes (TC-06 waits the full 60 s).''',
      '''   Same checks as tools/scenarios.py. Total run time about 5 minutes (TC-06 waits the full 60 s).
   V900 (no CP): TC-12 PP-loss emergency E302, TC-13 PP sense, TC-14 PP-R open E301, TC-15 current collapse E308,
   TC-16 standard Type 7 EV that needs CP is never energised (E305).''')
patch(T, '''  const int W_STOPCTL = 13;''', '''  const int W_STOPCTL = 13; const int W_PPSTATE = 14;''')
patch(T, '''  if (w == W_OUTI)     return getValue(EnvEVSE_OutI);''', '''  if (w == W_OUTI)     return getValue(EnvEVSE_OutI);
  if (w == W_PPSTATE)  return getValue(EnvEVSE_PPState);''')
patch(T, '''testcase TC12_Unplug_UnderLoad()
{
  long d;
  testCaseTitle("TC-12", "Connector pulled under load: emergency stop");
  testCaseDescription("DV-PRT-xx. SYS-CHG-016 / SYS-PRT-013. CP / PP lost -> output current 0 A at once, EVSE back to state A.");
  bench(0, 0, 0, 20, 30);
  if (!plugAndCharge()) return;
  testWaitForTimeout(3000);
  putValue(EnvEV_Plugged, 0);
  d = waitFor(W_OUTI, 0, 100);
  snprintf(gTxt, elcount(gTxt), "Output current 0 A %d ms after unplugging (limit 30 ms emergency stop, sim tick 4 ms)", d);
  chk(d >= 0 && d <= 30, "TC12.1", gTxt);
  chk(getValue(EnvEVSE_State) == 0, "TC12.2", "EVSE in A_Unplugged");
}''', '''testcase TC12_Unplug_UnderLoad()
{
  long d, d2;
  testCaseTitle("TC-12", "Connector pulled under load: PP-loss emergency stop (V900)");
  testCaseDescription("DV-SAF-02. SYS-CHG-007 / SYS-CHG-016 / SSR-CTL-002. PP leaves the valid window -> 20 ms hardware filter -> relays open (E302) within 30 ms; then state A.");
  bench(0, 0, 0, 20, 30);
  if (!plugAndCharge()) return;
  testWaitForTimeout(3000);
  putValue(EnvEV_Plugged, 0);
  d = waitFor(W_OUTI, 0, 100);
  snprintf(gTxt, elcount(gTxt), "Output current 0 A %d ms after unplugging (limit 30 ms; 20 ms PP filter, sim tick 4 ms)", d);
  chk(d >= 0 && d <= 30, "TC12.1", gTxt);
  snprintf(gTxt, elcount(gTxt), "Error code %d (302 = E302 PP-loss emergency)", (int)getValue(EnvEVSE_ErrorCode));
  chk(getValue(EnvEVSE_ErrorCode) == 302, "TC12.2", gTxt);
  d2 = waitFor(W_STATE, 0, 500);
  snprintf(gTxt, elcount(gTxt), "EVSE in A_Unplugged %d ms later (PP not connected for 100 ms)", d2);
  chk(d2 >= 0, "TC12.3", gTxt);
}

testcase TC13_PP_Sense()
{
  float v;
  testCaseTitle("TC-13", "PP sense: not connected and valid window (V900, no CP)");
  testCaseDescription("DV-CTL-01. SYS-CHG-004 / 009 / 021 / 022. V_PP < 0.30 V unplugged; 0.45-0.90 V (0.652 V nominal) plugged into a listed scooter; the session starts without CP.");
  bench(0, 0, 0, 20, 30);
  v = getValue(EnvEVSE_PP_V);
  snprintf(gTxt, elcount(gTxt), "Unplugged: V_PP = %.3f V, PP state %d (0 = not connected)", v, (int)getValue(EnvEVSE_PPState));
  chk(v < 0.30 && getValue(EnvEVSE_PPState) == 0, "TC13.1", gTxt);
  plugIn();
  v = getValue(EnvEVSE_PP_V);
  snprintf(gTxt, elcount(gTxt), "Plugged: V_PP = %.3f V (window 0.45-0.90 V), PP state %d (1 = valid)", v, (int)getValue(EnvEVSE_PPState));
  chk(v >= 0.45 && v <= 0.90 && getValue(EnvEVSE_PPState) == 1, "TC13.2", gTxt);
  snprintf(gTxt, elcount(gTxt), "EVSE state %d (>= 1: session started without CP)", (int)getValue(EnvEVSE_State));
  chk(getValue(EnvEVSE_State) >= 1, "TC13.3", gTxt);
}

testcase TC14_PP_R_Open()
{
  long d;
  testCaseTitle("TC-14", "PP-R open in the cable: PP fault band, no energy transfer");
  testCaseDescription("DV-CTL-01. SYS-CHG-006 / P-22. V_PP about 4.75 V -> fault band -> E301 within 100 ms; the scooter's PP-Detect also reads open and stays silent.");
  bench(0, 0, 0, 20, 30);
  putValue(EnvEVSE_Fault, 6);
  putValue(EnvEV_Plugged, 1);
  d = waitFor(W_ERR, 301, 1000);
  snprintf(gTxt, elcount(gTxt), "E301 after %d ms (limit 100 ms); V_PP = %.2f V; PP state %d (2 = fault)", d, getValue(EnvEVSE_PP_V), (int)getValue(EnvEVSE_PPState));
  chk(d >= 0 && d <= 100 && getValue(EnvEVSE_PPState) == 2, "TC14.1", gTxt);
  testWaitForTimeout(2000);
  snprintf(gTxt, elcount(gTxt), "No energy transfer: state %d, output current %.1f A", (int)getValue(EnvEVSE_State), getValue(EnvEVSE_OutI));
  chk(getValue(EnvEVSE_State) >= 10 && getValue(EnvEVSE_OutI) == 0, "TC14.2", gTxt);
  putValue(EnvEVSE_Fault, 0);
}

testcase TC15_EV_Contactor_Opens()
{
  long d;
  testCaseTitle("TC-15", "Scooter opens its battery contactor under load: current-collapse emergency");
  testCaseDescription("DV-SAF-02 / DV-CTL-03. SYS-PRT-018, SF-07, P-40. Without CP the scooter has no hard-wired stop; the charger must stop within 30 ms (E308).");
  bench(0, 0, 0, 20, 30);
  if (!plugAndCharge()) return;
  testWaitForTimeout(3000);
  putValue(EnvEV_Fault, 4);
  d = waitFor(W_ERR, 308, 100);
  snprintf(gTxt, elcount(gTxt), "E308 %d ms after the contactor opened (limit 30 ms)", d);
  chk(d >= 0 && d <= 30, "TC15.1", gTxt);
  testWaitForTimeout(300);
  snprintf(gTxt, elcount(gTxt), "EVSE state %d (10 / 11 = error shutdown / hold); 508H ChargingSysError %d", (int)getValue(EnvEVSE_State), (int)$SE_ChargingSysError);
  chk(getValue(EnvEVSE_State) >= 10 && $SE_ChargingSysError == 1, "TC15.2", gTxt);
  putValue(EnvEV_Fault, 0);
}

testcase TC16_Standard_EV_Needs_CP()
{
  long d;
  testCaseTitle("TC-16", "Standard Type 7 EV that needs CP: never energised");
  testCaseDescription("DV-INT-01. SYS-SAF-009 / D-02. The EV waits for a CP signal that V900 does not have and never starts CAN; the charger ends the attempt on the 6 s handshake timeout (E305).");
  bench(0, 0, 0, 20, 30);
  putValue(EnvEV_Fault, 5);
  putValue(EnvEV_Plugged, 1);
  d = waitFor(W_ERR, 305, 8000);
  snprintf(gTxt, elcount(gTxt), "E305 after %d ms (expected 6.0-6.3 s)", d);
  chk(d >= 5900 && d <= 6300, "TC16.1", gTxt);
  snprintf(gTxt, elcount(gTxt), "Never energised: Ready %d, status %d, output current %.1f A", (int)$SE_Ready, (int)$SE_Status, getValue(EnvEVSE_OutI));
  chk($SE_Ready == 0 && $SE_Status == 0 && getValue(EnvEVSE_OutI) == 0, "TC16.2", gTxt);
  putValue(EnvEV_Fault, 0);
}''')
patch(T, '''  TC12_Unplug_UnderLoad();
  putValue(EnvEV_Plugged, 0);''', '''  TC12_Unplug_UnderLoad();
  TC13_PP_Sense();
  TC14_PP_R_Open();
  TC15_EV_Contactor_Opens();
  TC16_Standard_EV_Needs_CP();
  putValue(EnvEV_Plugged, 0);''')
patch(T, '''testModuleTitle("V900 LECCS V2 DC charging - CAN protocol and sequence tests");''',
      '''testModuleTitle("V900 (PP-only, no CP) LECCS V2 DC charging - CAN protocol and sequence tests");''')


def build():
    if os.path.exists(DST + "/tools"): shutil.rmtree(DST + "/tools")
    if os.path.exists(DST + "/pkg"): shutil.rmtree(DST + "/pkg")
    for s, d in FILES.items():
        t = rename(open(f"{SRC}/{s}", encoding="utf-8", errors="strict").read())
        for old, new, n in P.get(d, []):
            c = t.count(old)
            assert c == n, (d, c, n, old[:80])
            t = t.replace(old, new)
        os.makedirs(os.path.dirname(f"{DST}/{d}"), exist_ok=True)
        open(f"{DST}/{d}", "w", encoding="utf-8", newline="").write(t)
    unused = [d for d in P if d not in FILES.values()]
    assert not unused, unused
    print("V900 CANoe sources written:", len(FILES), "files,", sum(len(v) for v in P.values()), "patches")


if __name__ == "__main__":
    build()
