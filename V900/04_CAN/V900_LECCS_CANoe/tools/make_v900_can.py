# -*- coding: utf-8 -*-
"""Build the V900 CANoe package from the T7-D09 package: same protocol DBC (frames / signals unchanged),
CAN-only detection (no control pilot, no PP sense in the charger), current-collapse emergency E308 (also covers
withdrawal under load), session end on CAN silence, standard EV that needs CP stays silent in A. Every change is a text patch on the T7-D09 sources, listed below (V-66 in v900_delta.py)."""
import os, re, shutil
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leccs_step as LS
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
      '''    ("EnvEVSE_Fault", 0, 0, 6, "", 0, "Fault injected in the charger (key F cycles). 6 = PP-R open in the cable: the scooter PP-Detect reads not connected and never starts CAN.",
     {0: "None", 1: "DC_Over_Voltage", 2: "Short_Circuit_Test_Fail", 3: "Over_Temperature", 4: "Insulation_Fault", 5: "CAN_Silent", 6: "PP_R_Open"}),''')
patch("tools/gen_dbc.py", '''    ("EnvEV_Fault", 0, 0, 3, "", 0, "Fault injected in the scooter (key E cycles).",
     {0: "None", 1: "High_Batt_Temp", 2: "CAN_Silent", 3: "Wrong_Protocol"}),''',
      '''    ("EnvEV_Fault", 0, 0, 5, "", 0, "Fault injected in the scooter (key E cycles). 4 = scooter opens its battery contactor under load without a CAN stop; 5 = standard Type 7 EV that waits for CP and never starts CAN.",
     {0: "None", 1: "High_Batt_Temp", 2: "CAN_Silent", 3: "Wrong_Protocol", 4: "Contactor_Opens_Under_Load", 5: "Standard_EV_Needs_CP"}),''')
patch("tools/gen_dbc.py", '''    ("EnvEVSE_CP_V", 1, 0, 12, "V", 11.6, "Simulated CP voltage seen by the charger (output): ~11.6 V none, >8-12 V wait, >4-8 V permission, 0-4 V error.", {}),''',
      '''    ("EnvEV_Contactor", 0, 0, 1, "", 0, "Scooter battery contactor (output).", {0: "Open", 1: "Closed"}),''')
patch("tools/gen_dbc.py", "I601-I603 info (e.g. 603 = I603 authentication failed, 304 = E304 CAN timeout).",
      "I601-I603 info (e.g. 603 = I603 authentication failed, 304 = E304 CAN timeout, 308 = E308 current collapse: EV contactor opened or connector pulled under load).")

# ===================================================================================================== Python reference model
R = "tools/refmodel.py"
patch(R, '''V_UNLATCH = 10.0                                    # V, connector voltage below which unlatching is safe''',
      '''V_UNLATCH = 10.0                                    # V, connector voltage below which unlatching is safe
# V900: CAN-only detection - no control pilot (deviation D-01) and no PP sense in the charger; SYS-CHG-009/022, SYS-PRT-018
T_COLLAPSE = 5                                      # ms: current-collapse detector (I < 10 % of setpoint)
T_NOEV = 1200                                       # ms: no EV frame with output off -> session over, back to A (SYS-CHG-022)
T_EV_OPEN = 20                                      # ms: IR-01, scooter opens its contactor this long after losing PP''')
patch(R, "EnvEVSE_ErrorCode=0, EnvEVSE_CP_V=11.6,", "EnvEVSE_ErrorCode=0, EnvEV_Contactor=0,")
patch(R, '''        self.bus, self.env = bus, env
        self.reset()''', '''        self.bus, self.env = bus, env
        self.lastRx = -1000000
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

    def power_limit(self):''')
patch(R, '''        plugged = e["EnvEV_Plugged"]
        if not plugged:
            if self.state != A:
                self.reset(); self.set_state(t, A); e["EnvEVSE_ErrorCode"] = 0
            self.outputs(); return
        if self.state == A:
            self.reset(); self.set_state(t, B1); self.tB1 = t
            self.waitAuth = 0 if e["EnvEVSE_AnyVehicle"] else 1
        st = self.state''', '''        # ---- V900: no CP, no PP sense. Detection = first EV frame; end of session = CAN silence with the output off
        if self.state != A and not self.relays and t - self.lastRx > T_NOEV:
            keep = self.err
            self.reset(); self.set_state(t, A); e["EnvEVSE_ErrorCode"] = keep
        if self.state == A:
            if self.rxInA:
                self.reset(); self.set_state(t, B1); self.tB1 = t; e["EnvEVSE_ErrorCode"] = 0
                self.waitAuth = 0 if e["EnvEVSE_AnyVehicle"] else 1
            else:
                self.outputs(); return
        st = self.state''')
patch(R, '''            if self.g("EV_ConnectorLatchStatus") and self.g("EV_ChargingEnabled"):''',
      '''            if self.g("EV_ConnectorLatchStatus") and self.g("EV_ChargingEnabled"):''')
patch(R, "if abs(self.vOut - vb) < 2.0: self.relays, self.status = 1, 1; self.set_state(t, CHG)",
      "if abs(self.vOut - vb) < 2.0: self.relays, self.status = 1, 1; self.set_state(t, CHG)")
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
            dc = self.contactor and t - self.tUnplug < T_EV_OPEN      # IR-01: scooter opens its contactor 20 ms after losing PP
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
        cur = (env["EnvEVSE_State"], env["EnvEVSE_ErrorCode"], env["EnvEVSE_OutI"] == 0, 0)
        if cur != last: events.append(dict(t=t, st=cur[0], err=cur[1], i0=cur[2], pps=cur[3])); last = cur
        if t % 100 == 0:''')
patch(R, '''                            cp=env["EnvEVSE_CP_V"], wh=env["EnvEVSE_EnergyWh"]))
    return bus.frames, log, env''', '''                            wh=env["EnvEVSE_EnergyWh"]))
    env["_events"] = events
    return bus.frames, log, env''')

# ===================================================================================================== scenarios
S = "tools/scenarios.py"
patch(S, '''    ("S9_Unplug_Under_Load", "Connector pulled at 25 s while charging: emergency stop, current to 0 at once", 30,
     [(500, "EnvEV_Plugged", 1), (25000, "EnvEV_Plugged", 0)], dict()),''', '''    ("S9_Unplug_Under_Load", "Connector pulled at 25 s while charging: the scooter opens its contactor (IR-01), the charger stops on the current collapse (E308), back to A on CAN silence", 30,
     [(500, "EnvEV_Plugged", 1), (25000, "EnvEV_Plugged", 0)], dict()),
    ("S10_PP_R_Open", "PP-R open in the cable: the scooter's PP-Detect reads 'not connected', it never starts CAN; the charger stays silent in A", 6,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEVSE_Fault=6)),
    ("S11_EV_Contactor_Opens", "Scooter opens its battery contactor under load at 30 s without a CAN stop: current collapse, emergency E308 within 30 ms", 35,
     [(500, "EnvEV_Plugged", 1), (30000, "EnvEV_Fault", 4)], dict()),
    ("S12_Standard_EV_Needs_CP", "Standard Type 7 EV that waits for CP never starts CAN: the charger stays silent in A and never energises", 9,
     [(500, "EnvEV_Plugged", 1)], dict(EnvEV_Fault=5)),''')
patch(S, '''    if name.startswith("S9"):
        tU = 25000
        nxt = [r for r in log if r["t"] * 1000 >= tU]
        ok(nxt[0]["i"] == 0 and nxt[0]["st"] == M.A, "Current 0 and state A at the tick of unplugging")''', '''    ev = env["_events"]
    def ev_first(after, cond):
        return next((x["t"] for x in ev if x["t"] >= after and cond(x)), None)
    # V900 rule for every scenario: the charger transmits nothing before the first EV frame
    if 0x508 in ts and 0x500 in ts:
        ok(min(ts[0x508]) >= min(ts[0x500]), f"Charger silent until the first EV frame (first 500H {min(ts[0x500]):.0f} ms, first 508H {min(ts[0x508]):.0f} ms)")
    if name.startswith("S9"):
        tU = 25000
        tI = ev_first(tU, lambda x: x["i0"]); tE = ev_first(tU, lambda x: x["err"] == 308); tA = ev_first(tU, lambda x: x["st"] == M.A)
        ok(tI is not None and tI - tU <= 30, f"Current 0 A at +{tI - tU} ms after unplug (scooter contactor, IR-01; limit 30 ms)")
        ok(tE is not None and tE - tU <= 40, f"Charger current-collapse emergency E308 at +{tE - tU} ms")
        ok(tA is not None and 1000 <= tA - tU <= 1500 and env["EnvEVSE_ErrorCode"] == 308, f"Back to A at +{tA - tU} ms on CAN silence (1.2 s after the last EV frame), code E308 kept for the user")
    if name.startswith("S10"):
        ok(0x500 not in ts and 0x508 not in ts and tStat is None and imax == 0 and log[-1]["st"] == M.A,
           "Scooter silent (its PP-Detect reads PP-R open), charger silent in A, no energy transfer")
    if name.startswith("S11"):
        tF = 30000
        tE = ev_first(tF, lambda x: x["err"] == 308)
        ok(tE is not None and tE - tF <= 30, f"Current collapse: emergency E308 {tE - tF} ms after the contactor opened (limit 30 ms)")
        ok(first(sig, "SE_ChargingSysError", 1, tF) is not None and log[-1]["st"] in (M.ESTOP, M.EHOLD), f"508H ChargingSysError set; final state {M.STATE_NAME[log[-1]['st']]}")
    if name.startswith("S12"):
        ok(0x500 not in ts and 0x508 not in ts and tStat is None and imax == 0 and all(r["st"] == M.A for r in log),
           "EV never sends, charger stays silent in A for 9 s, never energised (SAF-009)")''')
patch(S, '''        ok(first(sig, "SE_ShortCircuitFail", 1) is not None and env["EnvEVSE_ErrorCode"] == 207 and tStat is None, "Short-circuit failure flagged, E207, no energy transfer")''',
      '''        ok(first(sig, "SE_ShortCircuitFail", 1) is not None and env["EnvEVSE_ErrorCode"] == 207 and tStat is None, "Short-circuit failure flagged, E207, no energy transfer")''')
patch(S, '''    json.dump(log, open(os.path.join(OUT, f"_{name}_log.json"), "w"))''', '''    json.dump(dict(log=log, events=env["_events"]), open(os.path.join(OUT, f"_{name}_log.json"), "w"))''')

patch(S, '''    if name.startswith("S1"):''', '''    if name.startswith("S1_"):''')

# ===================================================================================================== CAN matrix workbook
K = "tools/build_kmatrix.py"
patch(K, '''C.DATE = "02-Dec-2026"''', '''C.DATE = "02-Dec-2026"
C.SUB = "900 W DC-only charger, Type 7 connector, CAN-only detection (no CP, no PP sense) - Model V900"; C.title.__defaults__ = ("A", C.SUB)''')
patch(K, '''    (0, "A_Unplugged", "A", "No vehicle (CP 11.6 V).", "No transmission.", "Plug-in (CP / PP) -> 1"),''',
      '''    (0, "A_Unplugged", "A", "No vehicle (no EV frame). V900 has no CP and no PP sense.", "No transmission.", "First valid EV frame (scooter starts CAN on its own PP-Detect) -> 1."),''')
patch(K, '''"Waits for 503H latched = 1 and 500H EV charging enabled = 1."''', '''"Waits for 503H latched = 1 and 500H EV charging enabled = 1 (no CP permission in V900)."''')
patch(K, '''Mains < 176 V or > 276 V for 1 s -> 10 (E103 / E101). Unplug -> 0 at once.", "-"),''',
      '''Mains < 176 V or > 276 V for 1 s -> 10 (E103 / E101). Current collapse (EV contactor open or connector pulled under load) -> relays open in <= 30 ms (E308). No EV frame for 1.2 s with the output off -> 0 (code kept).", "-"),''')
patch(K, '''"Error shutdown; CP shown 0 V", "Charger fault 2", "P-16"),''', '''"Error shutdown", "Charger fault 2", "P-16"),''')
patch(K, '''    ("E304", "CAN timeout (1000 ms)",''', '''    ("E304", "CAN timeout (1000 ms)",''')
patch(K, '''"Scooter never sends (EV fault 2 before plug-in)", "P-26"),''', '''"Scooter never sends after starting (EV fault 2). EV fault 5 (standard EV waiting for CP) never starts CAN: charger stays silent in A, no code", "P-26"),''')
patch(K, '''    ("E401", "Over-temperature",''', '''    ("E308", "Current collapse: EV contactor opened or connector pulled under load", "508H ChargingSysError", "Relays open by the hardware path <= 30 ms", "EV fault 4; unplug under load", "P-40"),
    ("E401", "Over-temperature",''')
patch(K, '''    ("TC-12", "Unplug under load: current 0 at once, state A", "S9", "SYS-CHG-016, SYS-PRT-013", "DV-PRT"),''',
      '''    ("TC-12", "Unplug under load: scooter opens contactor (IR-01), E308, current 0 A within 30 ms, then state A on CAN silence", "S9", "SYS-CHG-007/016/022, SYS-PRT-018", "DV-SAF-02"),
    ("TC-13", "CAN-only detection: silent in A until the first EV frame; session starts without CP or PP sense", "S1", "SYS-CHG-004/009/021/022", "DV-CTL-01"),
    ("TC-14", "PP-R open: scooter never starts CAN, charger silent in A, no energy transfer", "S10", "SYS-CHG-005, IR-01", "DV-CTL-01"),
    ("TC-15", "Scooter opens its contactor under load without a CAN stop: E308 within 30 ms", "S11", "SYS-PRT-018", "DV-SAF-02, DV-CTL-03"),
    ("TC-16", "Standard Type 7 EV that needs CP: charger stays silent in A, never energised", "S12", "SYS-SAF-009", "DV-INT-01"),''')
patch(K, '''], WD, center=(1,), bold_first=False)''', '''    (14, "V900: no CP, no PP sense", "V900 has no CP (deviation D-01) and no PP sense (V900-CIA-001 Rev B). Detection = first EV frame; permission = 503H latch + 500H enable; session end = 1.2 s CAN silence with the output off.",
     "No DBC change: CP and PP are not CAN signals, so frames and signals equal the T7-D09 DBC. E301 / E302 not used in V900; E308 added (current collapse)."),
], WD, center=(1,), bold_first=False)''')

# ===================================================================================================== CAPL: charger
E = "pkg/capl/EVSE_V900.can"
patch(E, '''   Same logic, states, timings and error codes as tools/refmodel.py (verified against 9 scenarios).''',
      '''   V900: NO CONTROL PILOT (deviation D-01) AND NO PP SENSE. Detection = first valid EV frame (the scooter starts CAN on its
   own PP-Detect); permission = 503H latch + 500H enable; current collapse (scooter contactor opened, or connector pulled
   under load - the scooter opens its contactor <= 20 ms after losing PP, IR-01) -> relays open (E308); no EV frame for
   1.2 s with the output off -> back to A.
   Same logic, states, timings and error codes as tools/refmodel.py (verified against 12 scenarios).''')
patch(E, '''     E101 mains over-voltage        E103 mains under-voltage          E204 DC over-voltage (EV limit)''',
      '''     E101 mains over-voltage        E103 mains under-voltage          E204 DC over-voltage (EV limit)
     E308 current collapse (EV contactor opened or connector pulled under load)''')
patch(E, '''  const float K_DISCHARGE  = 0.97368;  // exp(-4 ms / 150 ms): output capacitor discharge per tick''',
      '''  const float K_DISCHARGE  = 0.97368;  // exp(-4 ms / 150 ms): output capacitor discharge per tick

  // ---------------- V900 CAN-only detection (SYS-CHG-009/022, SYS-PRT-018)
  const long  T_NOEV       = 1200;     // ms: no EV frame with the output off -> session over, back to A
  const long  T_COLLAPSE   = 5;        // ms: current-collapse detector''')
patch(E, '''  float gVOut, gIOut, gICmd, gEnergyWh, gPMax, gIAdv, gConfVlim;''', '''  float gVOut, gIOut, gICmd, gEnergyWh, gPMax, gIAdv, gConfVlim;
  float gIMeas;                                    // measured output current (0 when the EV contactor is open)
  int   gRxInA;
  long  gTCollapse, gLastRx;''')
patch(E, '''  gCnt = 0;
}''', '''  gCnt = 0;
  gRxInA = 0; gIMeas = 0; gTCollapse = -1;
}''')
patch(E, '''// available output power from mains voltage and ambient temperature (SOR Calcs B and E)''', '''// emergency shutdown through the independent hardware path: relays open at once (SF-07 current collapse)
void evseEmergency(int code)
{
  gErr = code; gSysErr = 1; gStopCtl = 1; gReady = 0; gStatus = 0;
  gRelays = 0; gIOut = 0; gIMeas = 0; gICmd = 0;
  putValue(EnvEVSE_ErrorCode, code);
  write("[EVSE %9.3f s] EMERGENCY E%d: relays opened by the hardware path", nowMs() / 1000.0, code);
  evseSetState(ST_ESTOP);
}

// available output power from mains voltage and ambient temperature (SOR Calcs B and E)''')
patch(E, '''  float dt, vs, ta, vb, vlim, vref, iNow, up, dn;
  int   plugged, st, bad, fault, approve, uStop;''', '''  float dt, vs, ta, vb, vlim, vref, iNow, up, dn;
  int   st, bad, fault, approve, uStop, keepCode;''')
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
  }''', '''  // ---------------- V900: no CP, no PP sense. Detection = first EV frame; session end = CAN silence with the output off
  if (gState != ST_A && !gRelays && t - gLastRx > T_NOEV)
  {
    keepCode = gErr;
    evseSetState(ST_A); evseReset();
    putValue(EnvEVSE_ErrorCode, keepCode);
  }
  if (gState == ST_A)
  {
    if (gRxInA)
    {
      evseReset(); evseSetState(ST_B1); gTB1 = t; putValue(EnvEVSE_ErrorCode, 0);
      if (getValue(EnvEVSE_AnyVehicle) == 1) gWaitAuth = 0; else gWaitAuth = 1;
    }
    else { evseOutputs(); return; }
  }''')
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
  gLastRx = -1000000;
  putValue(EnvEVSE_State, ST_A);''')
patch(E, '''  putValue(EnvEVSE_Fault, (getValue(EnvEVSE_Fault) + 1) % 6);
  write("[EVSE] charger fault = %d (0 none, 1 DC OV, 2 short-circuit test, 3 over-temp, 4 insulation, 5 CAN silent)", getValue(EnvEVSE_Fault));''',
      '''  putValue(EnvEVSE_Fault, (getValue(EnvEVSE_Fault) + 1) % 7);
  write("[EVSE] charger fault = %d (0 none, 1 DC OV, 2 short-circuit test, 3 over-temp, 4 insulation, 5 CAN silent, 6 PP-R open in cable)", getValue(EnvEVSE_Fault));''')
patch(E, '''model started. Keys:''', '''model started (CAN-only detection: no CP, no PP sense). Keys:''')

# ===================================================================================================== CAPL: scooter
V = "pkg/capl/EV_Scooter_V900.can"
patch(V, '''   Same logic and timings as tools/refmodel.py (class EV).''', '''   V900: the scooter starts CAN on its own PP detection (no CP). Fault 4 opens the battery contactor under load without
   a CAN stop (charger must detect the current collapse, E308); fault 5 models a standard Type 7 EV that waits for CP
   and never starts CAN (charger stays silent in A, never energised). On loss of PP the scooter opens its contactor
   within 20 ms (IR-01). An open PP-R (charger fault 6) reads as 'not connected'.
   Same logic and timings as tools/refmodel.py (class EV).''')
patch(V, '''  if (!getValue(EnvEV_Plugged))
  {
    if (gPhase != P_OFF) evSetPhase(P_OFF);
    putValue(EnvEV_BattVoltage, 0);
    return;
  }''', '''  if (!getValue(EnvEV_Plugged) || getValue(EnvEVSE_Fault) == 6)      // PP-Detect: unplugged, or PP-R open reads as not connected
  {
    if (gPhase != P_OFF) { evSetPhase(P_OFF); gTUnplug = t; }
    if (gContactor && t - gTUnplug < T_EV_OPEN) putValue(EnvEV_Contactor, 1);    // IR-01: contactor opens <= 20 ms after losing PP
    else { gContactor = 0; putValue(EnvEV_Contactor, 0); putValue(EnvEV_BattVoltage, 0); }
    return;
  }''')
patch(V, '''  const long T_CANTO = 1000;''', '''  const long T_CANTO = 1000;
  const long T_EV_OPEN = 20;       // ms: IR-01, the scooter opens its battery contactor this long after losing PP''')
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
   V900 (no CP, no PP sense): TC-12 unplug under load E308, TC-13 CAN-only detection, TC-14 PP-R open (silent),
   TC-15 current collapse E308, TC-16 standard Type 7 EV that needs CP is never energised (charger silent in A).''')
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
  testCaseTitle("TC-12", "Connector pulled under load: scooter contactor + current-collapse emergency (V900)");
  testCaseDescription("DV-SAF-02. SYS-CHG-007 / 016 / 022, SYS-PRT-018, IR-01. The scooter opens its contactor <= 20 ms after losing PP; the charger sees the current collapse (E308, <= 30 ms); back to A after 1.2 s of CAN silence.");
  bench(0, 0, 0, 20, 30);
  if (!plugAndCharge()) return;
  testWaitForTimeout(3000);
  putValue(EnvEV_Plugged, 0);
  d = waitFor(W_OUTI, 0, 100);
  snprintf(gTxt, elcount(gTxt), "Output current 0 A %d ms after unplugging (limit 30 ms; scooter contactor 20 ms, sim tick 4 ms)", d);
  chk(d >= 0 && d <= 30, "TC12.1", gTxt);
  d = waitFor(W_ERR, 308, 100);
  snprintf(gTxt, elcount(gTxt), "Error code %d (308 = E308 current collapse)", (int)getValue(EnvEVSE_ErrorCode));
  chk(d >= 0, "TC12.2", gTxt);
  d2 = waitFor(W_STATE, 0, 2000);
  snprintf(gTxt, elcount(gTxt), "EVSE in A_Unplugged %d ms later (1.2 s without an EV frame)", d2);
  chk(d2 >= 1000 && d2 <= 1600, "TC12.3", gTxt);
}

testcase TC13_CAN_Detection()
{
  long d;
  testCaseTitle("TC-13", "CAN-only detection: no CP, no PP sense (V900)");
  testCaseDescription("DV-CTL-01. SYS-CHG-004 / 009 / 021 / 022. Unplugged the charger is silent in A; the session starts on the first valid EV frame.");
  bench(0, 0, 0, 20, 30);
  testWaitForTimeout(500);
  snprintf(gTxt, elcount(gTxt), "Unplugged: EVSE state %d (0 = A, silent)", (int)getValue(EnvEVSE_State));
  chk(getValue(EnvEVSE_State) == 0, "TC13.1", gTxt);
  putValue(EnvEV_Plugged, 1);
  d = waitFor(W_STATE, 1, 1000);
  snprintf(gTxt, elcount(gTxt), "State B1 %d ms after plug-in (first EV frame, no CP / PP sense)", d);
  chk(d >= 0 && d <= 300, "TC13.2", gTxt);
}

testcase TC14_PP_R_Open()
{
  testCaseTitle("TC-14", "PP-R open in the cable: scooter never starts, charger stays silent");
  testCaseDescription("DV-CTL-01. SYS-CHG-005, IR-01. The scooter's PP-Detect reads 'not connected' and never sends; the charger never leaves A and never energises.");
  bench(0, 0, 0, 20, 30);
  putValue(EnvEVSE_Fault, 6);
  putValue(EnvEV_Plugged, 1);
  testWaitForTimeout(3000);
  snprintf(gTxt, elcount(gTxt), "State %d (0 = A), output current %.1f A, Ready %d", (int)getValue(EnvEVSE_State), getValue(EnvEVSE_OutI), (int)$SE_Ready);
  chk(getValue(EnvEVSE_State) == 0 && getValue(EnvEVSE_OutI) == 0 && $SE_Ready == 0, "TC14.1", gTxt);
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
  testCaseTitle("TC-16", "Standard Type 7 EV that needs CP: never energised");
  testCaseDescription("DV-INT-01. SYS-SAF-009 / D-02. The EV waits for a CP signal that V900 does not have and never starts CAN; the charger stays silent in A.");
  bench(0, 0, 0, 20, 30);
  putValue(EnvEV_Fault, 5);
  putValue(EnvEV_Plugged, 1);
  testWaitForTimeout(8000);
  snprintf(gTxt, elcount(gTxt), "After 8 s: state %d (0 = A), Ready %d, output current %.1f A", (int)getValue(EnvEVSE_State), (int)$SE_Ready, getValue(EnvEVSE_OutI));
  chk(getValue(EnvEVSE_State) == 0 && $SE_Ready == 0 && getValue(EnvEVSE_OutI) == 0, "TC16.1", gTxt);
  putValue(EnvEV_Fault, 0);
}''')
patch(T, '''  TC12_Unplug_UnderLoad();
  putValue(EnvEV_Plugged, 0);''', '''  TC12_Unplug_UnderLoad();
  TC13_CAN_Detection();
  TC14_PP_R_Open();
  TC15_EV_Contactor_Opens();
  TC16_Standard_EV_Needs_CP();
  putValue(EnvEV_Plugged, 0);''')
patch(T, '''testModuleTitle("V900 LECCS V2 DC charging - CAN protocol and sequence tests");''',
      '''testModuleTitle("V900 (CAN-only detection, no CP) LECCS V2 DC charging - CAN protocol and sequence tests");''')


def build():
    if os.path.exists(DST + "/tools"): shutil.rmtree(DST + "/tools")
    if os.path.exists(DST + "/pkg"): shutil.rmtree(DST + "/pkg")
    for s, d in FILES.items():
        t = rename(open(f"{SRC}/{s}", encoding="utf-8", errors="strict").read())
        for old, new, n in P.get(d, []):
            c = t.count(old)
            assert c == n, (d, c, n, old[:80])
            t = t.replace(old, new)
        t = LS.leccs(d, t)                     # LECCS message / signal names (leccs_step.py)
        os.makedirs(os.path.dirname(f"{DST}/{d}"), exist_ok=True)
        open(f"{DST}/{d}", "w", encoding="utf-8", newline="").write(t)
    unused = [d for d in P if d not in FILES.values()]
    unused += [d for d in LS.L if d not in FILES.values()]
    assert not unused, unused
    print("V900 CANoe sources written:", len(FILES), "files,", sum(len(v) for v in P.values()), "patches")


if __name__ == "__main__":
    build()
