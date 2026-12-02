# -*- coding: utf-8 -*-
"""Reference model of the V900 CANoe simulation (EVSE + scooter), in Python.

It runs the same logic as EVSE_V900.can and EV_Scooter_V900.can (same state numbers, timings, error codes),
encodes every frame with the project DBC, writes Vector ASC traces per scenario and checks the protocol
rules that the CAPL test module checks. Tick = 4 ms; frames go out in fixed slots of a 100 ms cycle.
"""
import sys, os, math
import cantools

HERE = os.path.dirname(os.path.abspath(__file__))
DBC = next(p for p in (os.path.join(HERE, "..", "dbc", "LECCS_IS17017-31_V2_V900.dbc"),
                        os.path.join(HERE, "..", "pkg", "dbc", "LECCS_IS17017-31_V2_V900.dbc")) if os.path.exists(p))
db = cantools.database.load_file(DBC)
TICK = 4                                    # ms

# ------------------------------------------------------------------ shared constants (identical in the CAPL files)
V_RATED, I_RATED, P_RATED = 120.0, 20.0, 900.0
R_CABLE = 0.0505                             # ohm, 3 m 2.5 mm2 loop (SOR Calcs)
RAMP_UP, RAMP_DN, RAMP_ERR = 20.0, 100.0, 200.0   # A/s (SYS-DCO-010/011/012)
T_HANDSHAKE, T_AUTH, T_CANTO = 6000, 60000, 1000  # ms (EE.3.2, FF.1)
T_AUTH_PROC, T_SCT, T_ADV_MIN = 300, 2000, 20000  # ms; advertised current changes at most every 20 s (EE.5)
V_UNLATCH = 10.0                                    # V, connector voltage below which unlatching is safe
# V900: PP-only detection, no control pilot (deviation D-01); SOR Calcs I, SYS-CHG-021/022, SSR-CTL-002, SYS-PRT-018
VPP_VALID, VPP_OPEN = 0.652, 4.745                  # V: scooter PP-Detect 5 V via 1 kOhm into PP-R 150 Ohm || 1 MOhm; PP-R open
PP_NC, PP_VALID, PP_FAULT = 0, 1, 2
T_PP_CLASS, T_PP_EM, T_PP_UNPLUG, T_COLLAPSE = 10, 20, 100, 5   # ms: classification debounce, HW emergency filter, end of session, current collapse
T_DC_BREAK = 30                                     # ms: on withdrawal the DC contacts part this long after PP (PP is first-break)

def pp_class(v):
    if v < 0.30: return PP_NC
    if 0.45 <= v <= 0.90: return PP_VALID
    return PP_FAULT
PAIRED = ["MD9SMLT7DPR000001", "MYHABEKD14P012345"]
VINS = ["MD9SMLT7DPR000001", "MD9SMLT7DPR777777", ""]
EVSE_ID, EVSE_PROT = "V900SN0000000123", "IS17017-31V2DC09"
EV_PROT = "IS17017-31V2EV01"

# EVSE states (EnvEVSE_State)
A, B1, B2, AUTH, B3, SCT, PRE, CHG, DSTOP, DSAFE, ESTOP, EHOLD = range(12)
STATE_NAME = ["A_Unplugged", "B1_Connected", "B2_Handshake", "B2_Authentication", "B3_Latch_And_Enable", "B3_Short_Circuit_Test",
              "C_Precharge", "C_Charging", "D_Normal_Shutdown", "D_Safe_To_Unlatch", "E_Error_Shutdown", "E_Error_Hold"]
# EV phases
P_OFF, P_IDLE, P_LATCH, P_WAITREADY, P_CONTACTOR, P_CHARGING, P_STOPPING, P_WAITUNLATCH, P_DONE = range(9)

PACKS = [  # 0 = LFP 16S 50 Ah, 1 = NMC 20S 50 Ah (same as the earlier interactive simulator)
    dict(cells=16, Q=50.0, vCv=58.4, vLim=60.0, R0=0.035, R1=0.045, tau=90.0, iTerm=2.5, iBms=25.0, evId="LEVSIM16SLFP50AH",
         ocv=[(0, 2.9), (.05, 3.18), (.1, 3.23), (.2, 3.27), (.3, 3.29), (.4, 3.30), (.5, 3.31), (.6, 3.32), (.7, 3.33), (.8, 3.34), (.9, 3.36), (.95, 3.40), (.98, 3.48), (1, 3.65)]),
    dict(cells=20, Q=50.0, vCv=84.0, vLim=86.0, R0=0.05, R1=0.05, tau=120.0, iTerm=2.5, iBms=25.0, evId="LEVSIM20SNMC50AH",
         ocv=[(0, 3.0), (.05, 3.45), (.1, 3.55), (.2, 3.62), (.3, 3.68), (.4, 3.74), (.5, 3.80), (.6, 3.87), (.7, 3.94), (.8, 4.02), (.9, 4.10), (.95, 4.15), (1, 4.20)]),
]

def ocv(p, soc):
    t = p["ocv"]
    if soc <= 0: return t[0][1] * p["cells"]
    if soc >= 1: return t[-1][1] * p["cells"]
    for i in range(1, len(t)):
        if soc <= t[i][0]:
            x0, y0 = t[i - 1]; x1, y1 = t[i]
            return (y0 + (y1 - y0) * (soc - x0) / (x1 - x0)) * p["cells"]

def chars(s, first, n):
    return {f"{first + k:02d}": (ord(s[first - 1 + k]) if first - 1 + k < len(s) else 0) for k in range(n)}

class Env(dict):
    """Environment variables shared by both nodes (same names as V900_SimControl.dbc)."""
    def __init__(self, **kw):
        super().__init__(EnvEV_Plugged=0, EnvEV_PackType=0, EnvEV_SoCStart=20, EnvEV_VINSelect=0, EnvEV_UserStop=0, EnvEV_Fault=0,
                         EnvEV_TimeScale=30, EnvEV_SoC=0.0, EnvEV_BattVoltage=0.0, EnvEVSE_AnyVehicle=0, EnvEVSE_Approve=0,
                         EnvEVSE_UserStop=0, EnvEVSE_SupplyV=230, EnvEVSE_AmbientC=25, EnvEVSE_Fault=0, EnvEVSE_State=0,
                         EnvEVSE_ErrorCode=0, EnvEVSE_PP_V=0.0, EnvEVSE_PPState=0, EnvEV_Contactor=0, EnvEVSE_OutV=0.0, EnvEVSE_OutI=0.0, EnvEVSE_OutP=0.0, EnvEVSE_EnergyWh=0.0)
        self.update(kw)

class Bus:
    def __init__(self):
        self.frames = []          # (t_ms, id, bytes)
        self.nodes = []
    def send(self, t, name, sigs, sender):
        m = db.get_message_by_name(name)
        data = m.encode(sigs, scaling=True, strict=True)
        self.frames.append((t, m.frame_id, bytes(data)))
        for n in self.nodes:
            if n is not sender: n.on_frame(t, m.frame_id, data)

# ===================================================================================================== EVSE
class EVSE:
    def __init__(self, bus, env):
        self.bus, self.env = bus, env
        self.ppRaw, self.ppState, self.tPPRaw, self.tPPBad, self.lastRx = PP_NC, PP_NC, 0, -1, -1000000
        self.reset()

    def reset(self):
        self.state, self.tState, self.err = A, 0, 0
        self.incompat, self.waitAuth, self.auth, self.authFailed = 1, 1, 0, 0
        self.stopCtl = self.status = self.ready = self.disable = self.toggle = self.unlockReq = 0
        self.safe, self.sysErr, self.malf = 1, 0, 0
        self.fOV = self.fOT = self.fCAN = self.fSCD = 0
        self.relays, self.vOut, self.iOut, self.iCmd, self.energyWh = 0, 0.0, 0.0, 0.0, 0.0
        self.pMax, self.iAdv, self.tAdv, self.confVlim = P_RATED, I_RATED, 0, 0xFFFF * 0.1
        self.tB1, self.tSupplyBad = 0, -1
        self.rx = {}; self.rxT = {}; self.vin = [0] * 17; self.vinSeen = set(); self.authT = -1
        self.cnt = 0
        self.rxInA, self.iMeas, self.tCollapse = 0, 0.0, -1

    # ---------------------------------------------------------- receive
    def on_frame(self, t, fid, data):
        self.lastRx = t
        if self.state == A: self.rxInA = 1; return
        self.rxT[fid] = t
        if fid in (0x588, 0x589, 0x58A):
            off = {0x588: 0, 0x589: 3, 0x58A: 9}[fid]; n = {0x588: 3, 0x589: 6, 0x58A: 8}[fid]
            for k in range(n): self.vin[off + k] = data[k]
            self.vinSeen.add(fid)
            return
        try: self.rx.update(db.decode_message(fid, data, decode_choices=False))
        except KeyError: pass

    def g(self, name, default=0): return self.rx.get(name, default)

    # ---------------------------------------------------------- helpers
    def set_state(self, t, s):
        self.state, self.tState = s, t
        self.env["EnvEVSE_State"] = s

    def fail(self, t, code):
        """Error shutdown (state 10) with the flag set that matches the error code."""
        self.err = code
        if code in (301, 305, 207, 208, 204, 304, 307): self.sysErr = 1
        if code in (208, 401, 103, 101): self.malf = 1
        if code == 207: self.fSCD = 1
        if code == 204: self.fOV = 1
        if code == 401: self.fOT = 1
        if code == 304: self.fCAN = 1
        self.stopCtl = 1; self.ready = 0
        self.env["EnvEVSE_ErrorCode"] = code
        self.set_state(t, ESTOP)

    def emergency(self, t, code):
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

    def power_limit(self):
        e = self.env
        vs, ta = e["EnvEVSE_SupplyV"], e["EnvEVSE_AmbientC"]
        p = P_RATED
        p = min(p, 5.0 * vs * 0.98 * 0.924)                 # input current held at 5.0 A below 198.7 V (Calcs B)
        if ta > 40: p = min(p, P_RATED - (ta - 40) * 12.4)  # 714 W at 55 degC (Calcs E)
        return max(0.0, p)

    def ev_error(self):
        return any(self.g(s) for s in ("EV_EnergyTransferSysErr", "EV_BattOvervoltage", "EV_BattUndervoltage", "EV_BattCurrentDeviationErr",
                                       "EV_HighBattTemp", "EV_BattVoltDeviationErr")) or self.g("EV_ChargingError")

    # ---------------------------------------------------------- 4 ms tick
    def tick(self, t):
        e = self.env; dt = TICK / 1000.0
        # ---- PP sense (V900: no control pilot)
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
        st = self.state
        # ---- supervision (states with an EV session)
        if B2 <= st <= DSTOP:
            for fid in (0x500, 0x501, 0x503, 0x505):
                if t - self.rxT.get(fid, t) > T_CANTO:
                    self.fail(t, 304); break
        if self.state in (B2, AUTH, B3, SCT, PRE, CHG) and self.ev_error():
            self.fail(t, 307)
        vs = e["EnvEVSE_SupplyV"]
        if vs < 176 or vs > 276:
            if self.tSupplyBad < 0: self.tSupplyBad = t
            if t - self.tSupplyBad >= 1000 and self.state in (SCT, PRE, CHG): self.fail(t, 103 if vs < 176 else 101)
        else: self.tSupplyBad = -1
        if e["EnvEVSE_AmbientC"] > 60 and self.state in (SCT, PRE, CHG): self.fail(t, 401)
        st = self.state
        # ---- state machine
        if st == B1:
            if self.authFailed:
                if e["EnvEVSE_Approve"]:
                    self.authFailed, self.auth, self.err = 0, 2, 0; e["EnvEVSE_ErrorCode"] = 0; self.set_state(t, B3)
            elif self.rxT:
                self.set_state(t, B2)
            elif t - self.tB1 > T_HANDSHAKE:
                self.fail(t, 305)
        elif st == B2:
            have = all(f in self.rxT for f in (0x500, 0x501, 0x503, 0x505))
            if have:
                vlim = self.g("EV_DCVoltageLimit", 6553.5)
                bad = self.g("EV_ControlProtocolNum") != 1 or self.g("EV_ReqChargingMode") != 1 or (vlim < 6553.0 and vlim > V_RATED)
                if bad:
                    self.err = 306; e["EnvEVSE_ErrorCode"] = 306; self.incompat = 1; self.set_state(t, EHOLD)
                elif vlim < 6553.0:
                    self.incompat, self.confVlim = 0, vlim
                    self.pMax = self.power_limit(); self.iAdv = round(min(I_RATED, self.pMax / max(self.g("EV_BMSBattVoltage", 30.0), 30.0)), 1)
                    self.tAdv = t
                    if self.waitAuth: self.auth = 0; self.set_state(t, AUTH)
                    else: self.set_state(t, B3)
            if self.state == B2 and t - self.tB1 > T_HANDSHAKE:
                self.fail(t, 305)
        elif st == AUTH:
            if len(self.vinSeen) == 3:
                if self.auth == 0: self.auth, self.authT = 3, t
                if self.authT >= 0 and t - self.authT >= T_AUTH_PROC and "".join(map(chr, self.vin)) in PAIRED:
                    self.auth = 2
            if e["EnvEVSE_Approve"]: self.auth = 2
            if self.auth == 2:
                self.set_state(t, B3)
            elif t - self.tState >= T_AUTH:
                self.auth, self.authFailed, self.err = 1, 1, 603; e["EnvEVSE_ErrorCode"] = 603
                self.set_state(t, B1)
        elif st == B3:
            if self.g("EV_ConnectorLatchStatus") and self.g("EV_ChargingEnabled") and self.ppState == PP_VALID:
                self.safe = 0; self.set_state(t, SCT)
        elif st == SCT:
            f = e["EnvEVSE_Fault"]
            if t - self.tState >= T_SCT:
                if f == 2: self.fail(t, 207)
                elif f == 4: self.fail(t, 208)
                else: self.ready = 1; self.set_state(t, PRE)
        elif st == PRE:
            vb = self.g("EV_BMSBattVoltage", 0.0)
            if not self.g("EV_ChargingEnabled") or self.g("EV_ChargingStopControl") or e["EnvEVSE_UserStop"]:
                self.set_state(t, DSTOP)
            elif self.g("EV_ReqDCCurrent") > 0 and vb < 6553.0:
                self.vOut += max(-100 * dt, min(100 * dt, vb - self.vOut))      # match the battery voltage at 100 V/s
                if abs(self.vOut - vb) < 2.0 and self.ppState == PP_VALID: self.relays, self.status = 1, 1; self.set_state(t, CHG)
        elif st == CHG:
            if not self.g("EV_ChargingEnabled") or self.g("EV_ChargingStopControl"):
                self.set_state(t, DSTOP)
            elif e["EnvEVSE_UserStop"]:
                self.err = 601; e["EnvEVSE_ErrorCode"] = 601; self.set_state(t, DSTOP)
            elif e["EnvEVSE_Fault"] == 1 or self.vOut > self.confVlim:
                self.fail(t, 204)
            elif e["EnvEVSE_Fault"] == 3:
                self.fail(t, 401)
        st = self.state
        if st in (DSTOP, ESTOP):
            self.stopCtl = 1
            if self.iOut <= 0.05 and abs(self.iCmd) < 1e-9:
                self.iOut, self.relays, self.status = 0.0, 0, 0
                if st == DSTOP: self.stopCtl = 0
                if self.vOut < V_UNLATCH:
                    self.safe, self.unlockReq = 1, 1
                    if st == DSTOP: self.ready, self.disable = 0, 1; self.set_state(t, DSAFE)
                    else: self.set_state(t, EHOLD)
        if self.state in (DSAFE, EHOLD):
            if not self.g("EV_ChargingEnabled"): self.disable = 0
            if self.safe and not self.g("EV_ConnectorLatchStatus"): self.unlockReq = 0
        # ---- power stage
        self.pMax = self.power_limit()
        vref = max(self.vOut, 30.0)
        if self.state == CHG:
            iNow = min(I_RATED, self.pMax / vref)
            if abs(iNow - self.iAdv) > 0.5 and t - self.tAdv >= T_ADV_MIN:
                self.iAdv, self.tAdv = round(iNow, 1), t
            self.iCmd = max(0.0, min(self.g("EV_ReqDCCurrent"), self.iAdv, self.pMax / vref))
        else:
            self.iCmd = 0.0
        if self.relays:
            up, dn = RAMP_UP * dt, (RAMP_ERR if self.state == ESTOP else RAMP_DN) * dt
            self.iOut += max(-dn, min(up, self.iCmd - self.iOut))
            self.iOut = max(0.0, min(self.iOut, self.pMax / vref))              # input-current limit acts at once (PFC)
            self.iMeas = self.iOut if e["EnvEV_Contactor"] else 0.0             # EV contactor open: load gone, current collapses
            if self.iOut > 2.0 and self.iMeas < 0.1 * self.iOut:                # HW current-collapse detector (SYS-PRT-018, SF-07)
                if self.tCollapse < 0: self.tCollapse = t
                if t - self.tCollapse >= T_COLLAPSE: self.emergency(t, 308)
            else: self.tCollapse = -1
            if self.relays:
                self.vOut = e["EnvEV_BattVoltage"] + self.iMeas * R_CABLE
                self.energyWh += self.vOut * self.iMeas * dt / 3600.0
        elif self.state not in (PRE,):
            self.iOut = self.iMeas = 0.0
            self.vOut *= math.exp(-dt / 0.15)                                    # output capacitor discharge (R_dis)
            if self.vOut < 0.05: self.vOut = 0.0
        self.outputs()
        self.transmit(t)

    def outputs(self):
        e = self.env
        e["EnvEVSE_OutV"], e["EnvEVSE_OutI"] = round(self.vOut, 2), round(self.iMeas, 3)
        e["EnvEVSE_OutP"], e["EnvEVSE_EnergyWh"] = round(self.vOut * self.iMeas, 1), round(self.energyWh, 2)

    # ---------------------------------------------------------- transmit (4 ms slot counter, 0..249 = 1 s)
    def transmit(self, t):
        c = self.cnt; self.cnt = (self.cnt + 1) % 250
        if self.env["EnvEVSE_Fault"] == 5 or self.state == A: return
        k = c % 25
        if k == 1:
            self.bus.send(t, "EVSE_508_Param1", dict(
                SE_ChargingSysError=self.sysErr, SE_Malfunction=self.malf, SE_EVIncompatibility=self.incompat, SE_WaitForAuth=self.waitAuth,
                SE_EVAuthStatus=self.auth, SE_StopControl=self.stopCtl, SE_Status=self.status, SE_Ready=self.ready,
                SE_ChargingDisable=self.disable, SE_DigitalCommToggle=self.toggle, SE_ReqUnlockLatch=self.unlockReq,
                SE_RatedDCVoltage=V_RATED, SE_AvailDCCurrent=self.iAdv, SE_ConfirmedDCVoltLimit=self.confVlim), self)
        elif k == 3:
            est = self.g("EV_EstChargingTime", 65535)
            self.bus.send(t, "EVSE_509_Param2", dict(
                SE_ControlProtocolNum=1, SE_AvailDCPower=min(12700, int(self.pMax // 50) * 50), SE_DCOutputVoltage=round(self.vOut, 1),
                SE_DCOutputCurrent=round(self.iMeas, 1), SE_RemainingChgTime=est), self)
        elif k == 5:
            self.bus.send(t, "EVSE_510_Param3", dict(SE_VoltageControlOption=0), self)
        elif k == 7:
            self.bus.send(t, "EVSE_50A_Param4", dict(
                SE_ACChargingCapability=0, SE_DCChargingCapability=1, SE_SafeToUnlatch=self.safe, SE_ChargingMode=0,
                SE_RectifierOverload=0, SE_DCOverCurrent=0, SE_DCOverVoltage=self.fOV, SE_DCUnderVoltage=0, SE_OverTemperature=self.fOT,
                SE_CANCommFail=self.fCAN, SE_ShortCircuitFail=self.fSCD, SE_MCBError=0, SE_ACInputOverCurrent=0,
                SE_ACInputOverVoltage=0, SE_ACInputUnderVoltage=0, SE_EarthFault=0), self)
        elif c in (11, 13, 15, 17):
            name, s, first = {11: ("EVSE_584_ID1", EVSE_ID, 1), 13: ("EVSE_585_ID2", EVSE_ID, 9),
                              15: ("EVSE_586_ProtocolID1", EVSE_PROT, 1), 17: ("EVSE_587_ProtocolID2", EVSE_PROT, 9)}[c]
            pre = "SE_ID_C" if "ID" in name and "Protocol" not in name else "SE_ProtID_C"
            self.bus.send(t, name, {pre + k2: v for k2, v in chars(s, first, 8).items()}, self)

# ===================================================================================================== EV (scooter)
class EV:
    def __init__(self, bus, env):
        self.bus, self.env = bus, env
        self.phase = P_OFF; self.rx = {}; self.rxT = {}; self.cnt = 0; self.contactor = 0; self.tUnplug = -1000000

    def on_frame(self, t, fid, data):
        if self.phase == P_OFF: return
        self.rxT[fid] = t
        try: self.rx.update(db.decode_message(fid, data, decode_choices=False))
        except KeyError: pass

    def g(self, name, default=0): return self.rx.get(name, default)

    def start(self, t):
        e = self.env
        self.p = PACKS[e["EnvEV_PackType"]]
        self.soc = e["EnvEV_SoCStart"] / 100.0
        self.vp = 0.0; self.latch = self.enabled = self.stopCtl = self.toggle = self.contactor = 0
        self.reqI, self.cv, self.full, self.err = 0.0, 0, 0, 0
        self.rx, self.rxT = {}, {}
        self.phase, self.tPhase, self.tStart = P_IDLE, t, t
        self.vin = VINS[e["EnvEV_VINSelect"]]

    def set_phase(self, t, p): self.phase, self.tPhase = p, t

    def tick(self, t):
        e = self.env; dt = TICK / 1000.0
        if not e["EnvEV_Plugged"] or e["EnvEVSE_Fault"] == 6:      # scooter PP-Detect: unplugged, or PP-R open reads as not connected
            if self.phase != P_OFF: self.phase, self.tUnplug = P_OFF, t
            dc = self.contactor and t - self.tUnplug < T_DC_BREAK     # PP is the first-break contact: DC pins part 30 ms later
            if not dc: self.contactor = 0; e["EnvEV_BattVoltage"] = 0.0
            e["EnvEV_Contactor"] = 1 if dc else 0
            return
        if self.phase == P_OFF: self.start(t)
        p = self.p
        # ---- battery (time-scaled)
        i = e["EnvEVSE_OutI"] if self.contactor else 0.0
        dtb = dt * e["EnvEV_TimeScale"]
        self.soc = min(1.0, self.soc + i * dtb / 3600.0 / p["Q"])
        self.vp += (i * p["R1"] - self.vp) * min(1.0, dtb / p["tau"])
        o = ocv(p, self.soc)
        vb = o + i * p["R0"] + self.vp
        e["EnvEV_SoC"], e["EnvEV_BattVoltage"] = round(self.soc * 100, 3), round(vb, 3)
        self.err = 1 if e["EnvEV_Fault"] == 1 else 0
        evseLost = (t - self.rxT.get(0x508, t)) > T_CANTO and self.phase >= P_IDLE and 0x508 in self.rxT
        ph = self.phase
        if ph == P_IDLE:
            if self.g("SE_EVAuthStatus") != 1 and self.g("SE_EVIncompatibility", 1) == 0 and 0x508 in self.rxT and \
               (self.g("SE_WaitForAuth", 1) == 0 or self.g("SE_EVAuthStatus") == 2):
                self.set_phase(t, P_LATCH)
        elif ph == P_LATCH:
            if t - self.tPhase >= 300: self.latch = 1
            if t - self.tPhase >= 400: self.enabled = 1; self.set_phase(t, P_WAITREADY)
        elif ph == P_WAITREADY:
            if self.g("SE_Ready"): self.set_phase(t, P_CONTACTOR)
        elif ph == P_CONTACTOR:
            if t - self.tPhase >= 500: self.contactor = 1; self.reqI = p["iBms"]; self.set_phase(t, P_CHARGING)
        elif ph == P_CHARGING:
            if e["EnvEV_Fault"] == 4 and self.contactor: self.contactor = 0      # opens its contactor under load, no CAN stop
            if (t - self.tPhase) % 100 < TICK:                     # BMS control loop every 100 ms
                vNoCurr = o + self.vp
                if not self.cv and vb >= p["vCv"] - 0.05: self.cv = 1
                if self.cv:
                    self.reqI = max(0.0, min(p["iBms"], (p["vCv"] - vNoCurr) / p["R0"]))
                    if self.reqI < p["iTerm"] and i < p["iTerm"] + 0.5: self.full = 1
            if self.full or e["EnvEV_UserStop"] or self.err or evseLost or self.g("SE_StopControl") or \
               self.g("SE_ChargingSysError") or self.g("SE_Malfunction"):
                if self.full or e["EnvEV_UserStop"]: self.stopCtl = 1
                self.reqI = 0.0; self.set_phase(t, P_STOPPING)
        elif ph == P_STOPPING:
            if (i < 0.5 and not self.g("SE_Status")) or evseLost:
                self.contactor = 0; self.stopCtl = 0; self.enabled = 0; self.set_phase(t, P_WAITUNLATCH)
        elif ph == P_WAITUNLATCH:
            if self.g("SE_SafeToUnlatch") or (evseLost and t - self.tPhase > 2000):
                if self.latch and t - self.tPhase >= 300: self.latch = 0; self.toggle = 1; self.set_phase(t, P_DONE)
        if self.phase in (P_IDLE, P_LATCH, P_WAITREADY) and (self.g("SE_ChargingSysError") or self.g("SE_Malfunction")):
            self.enabled = 0
            if self.latch and self.g("SE_SafeToUnlatch"): self.latch = 0
        e["EnvEV_Contactor"] = self.contactor
        self.transmit(t, vb, i)

    def est_min(self, i):
        if self.full: return 0
        cur = i if i > 1 else min(I_RATED, P_RATED / max(self.env["EnvEV_BattVoltage"], 30.0))
        return int(max(0, (0.97 - self.soc) * self.p["Q"] / cur * 60 + (6 if self.soc < 0.995 else 0)))

    def transmit(self, t, vb, i):
        c = self.cnt; self.cnt = (self.cnt + 1) % 250
        e = self.env
        if e["EnvEV_Fault"] in (2, 5): return                          # CAN silent, or standard EV waiting for CP
        k = c % 25; p = self.p
        if k == 0:
            self.bus.send(t, "EV_500_Param1", dict(
                EV_EnergyTransferSysErr=0, EV_BattOvervoltage=0, EV_BattUndervoltage=0, EV_BattCurrentDeviationErr=0, EV_HighBattTemp=self.err,
                EV_BattVoltDeviationErr=0, EV_ChargingEnabled=self.enabled, EV_ChargingPosition=0, EV_ChargingStopControl=self.stopCtl,
                EV_DigitalCommToggle=self.toggle, EV_ReqDCCurrent=round(self.reqI, 1), EV_DCVoltageTarget=p["vCv"], EV_DCVoltageLimit=p["vLim"]), self)
        elif k == 2:
            self.bus.send(t, "EV_501_Param2", dict(EV_ControlProtocolNum=2 if e["EnvEV_Fault"] == 3 else 1,
                EV_BatterySoC=min(100, int(self.soc * 100)), EV_MaxChargingTime=600, EV_EstChargingTime=self.est_min(i)), self)
        elif k == 4:
            self.bus.send(t, "EV_502_Param3", dict(EV_VoltageControlOption=0), self)
        elif k == 6:
            self.bus.send(t, "EV_503_Param4", dict(EV_ReqChargingMode=1, EV_ConnectorLatchStatus=self.latch, EV_ChargingError=0,
                                                   EV_ACVoltageError=0, EV_OBCError=0), self)
        elif k == 8:
            self.bus.send(t, "EV_505_Param6", dict(EV_BMSBattVoltage=round(vb, 1), EV_BMSChargingCurrent=round(i, 1)), self)
        elif k in (10, 12, 14, 16):
            name, s, first, pre = {10: ("EV_580_ID1", p["evId"], 1, "EV_ID_C"), 12: ("EV_581_ID2", p["evId"], 9, "EV_ID_C"),
                                   14: ("EV_582_ProtocolID1", EV_PROT, 1, "EV_ProtID_C"), 16: ("EV_583_ProtocolID2", EV_PROT, 9, "EV_ProtID_C")}[k]
            self.bus.send(t, name, {pre + k2: v for k2, v in chars(s, first, 8).items()}, self)
        elif k in (18, 20, 22) and self.vin and self.g("SE_EVAuthStatus") != 2:
            name, first, n = {18: ("EV_588_VIN1", 1, 3), 20: ("EV_589_VIN2", 4, 6), 22: ("EV_58A_VIN3", 10, 8)}[k]
            self.bus.send(t, name, {"EV_VIN_C" + k2: v for k2, v in chars(self.vin, first, n).items()}, self)

# ===================================================================================================== runner
def run(duration_s, actions, **env_kw):
    """actions: list of (t_ms, env_name, value)."""
    env = Env(**env_kw); bus = Bus(); evse = EVSE(bus, env); ev = EV(bus, env)
    bus.nodes = [evse, ev]
    acts = sorted(actions); ai = 0
    log = []; events = []; last = None
    for t in range(0, int(duration_s * 1000) + 1, TICK):
        while ai < len(acts) and acts[ai][0] <= t:
            env[acts[ai][1]] = acts[ai][2]; ai += 1
        ev.tick(t); evse.tick(t)
        cur = (env["EnvEVSE_State"], env["EnvEVSE_ErrorCode"], env["EnvEVSE_OutI"] == 0, env["EnvEVSE_PPState"])
        if cur != last: events.append(dict(t=t, st=cur[0], err=cur[1], i0=cur[2], pps=cur[3])); last = cur
        if t % 100 == 0:
            log.append(dict(t=t / 1000, st=env["EnvEVSE_State"], ph=ev.phase, v=env["EnvEVSE_OutV"], i=env["EnvEVSE_OutI"], p=env["EnvEVSE_OutP"],
                            soc=env["EnvEV_SoC"], req=ev.reqI if ev.phase else 0, adv=evse.iAdv, pmax=evse.pMax, auth=evse.auth, err=env["EnvEVSE_ErrorCode"],
                            pp=env["EnvEVSE_PP_V"], pps=env["EnvEVSE_PPState"], wh=env["EnvEVSE_EnergyWh"]))
    env["_events"] = events
    return bus.frames, log, env

def write_asc(path, frames, title):
    with open(path, "w", newline="\r\n") as f:
        f.write("date Wed Dec 02 10:00:00.000 am 2026\nbase hex  timestamps absolute\ninternal events logged\n")
        f.write(f"// {title}\n// generated by refmodel.py with LECCS_IS17017-31_V2_V900.dbc\n")
        f.write("Begin Triggerblock Wed Dec 02 10:00:00.000 am 2026\n   0.000000 Start of measurement\n")
        for t, fid, data in frames:
            f.write(f"{t / 1000:11.6f} 1  {fid:X}             Rx   d 8 {' '.join(f'{b:02X}' for b in data)}\n")
        f.write("End TriggerBlock\n")
