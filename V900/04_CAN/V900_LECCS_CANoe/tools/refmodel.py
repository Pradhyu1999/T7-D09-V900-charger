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
# V900: CAN-only detection - no control pilot (deviation D-01) and no PP sense in the charger; SYS-CHG-009/022, SYS-PRT-018
T_COLLAPSE = 5                                      # ms: current-collapse detector (I < 10 % of setpoint)
T_NOEV = 1200                                       # ms: no EV frame with output off -> session over, back to A (SYS-CHG-022)
T_EV_OPEN = 20                                      # ms: IR-01, scooter opens its contactor this long after losing PP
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

def text_sig(msg, s, first, n):
    """ID / protocol ID / VIN frame: one text signal (LECCS repo DBC layout), byte 0 = first character."""
    b = bytes((ord(s[first - 1 + k]) if first - 1 + k < len(s) else 0) for k in range(n))
    return {db.get_message_by_name(msg).signals[0].name: int.from_bytes(b, "little")}

def chars(s, first, n):
    return {f"{first + k:02d}": (ord(s[first - 1 + k]) if first - 1 + k < len(s) else 0) for k in range(n)}

class Env(dict):
    """Environment variables shared by both nodes (same names as V900_SimControl.dbc)."""
    def __init__(self, **kw):
        super().__init__(EnvEV_Plugged=0, EnvEV_PackType=0, EnvEV_SoCStart=20, EnvEV_VINSelect=0, EnvEV_UserStop=0, EnvEV_Fault=0,
                         EnvEV_TimeScale=30, EnvEV_SoC=0.0, EnvEV_BattVoltage=0.0, EnvEVSE_AnyVehicle=0, EnvEVSE_Approve=0,
                         EnvEVSE_UserStop=0, EnvEVSE_SupplyV=230, EnvEVSE_AmbientC=25, EnvEVSE_Fault=0, EnvEVSE_State=0,
                         EnvEVSE_ErrorCode=0, EnvEV_Contactor=0, EnvEVSE_OutV=0.0, EnvEVSE_OutI=0.0, EnvEVSE_OutP=0.0, EnvEVSE_EnergyWh=0.0)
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
        self.lastRx = -1000000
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

    def power_limit(self):
        e = self.env
        vs, ta = e["EnvEVSE_SupplyV"], e["EnvEVSE_AmbientC"]
        p = P_RATED
        p = min(p, 5.0 * vs * 0.98 * 0.924)                 # input current held at 5.0 A below 198.7 V (Calcs B)
        if ta > 40: p = min(p, P_RATED - (ta - 40) * 12.4)  # 714 W at 55 degC (Calcs E)
        return max(0.0, p)

    def ev_error(self):
        return any(self.g(s) for s in ("energy_transfer_system_error", "battery_overvoltage", "battery_undervoltage", "battery_current_deviation_error",
                                       "high_battery_temperature", "battery_voltage_deviation_error")) or self.g("ev_charging_error")

    # ---------------------------------------------------------- 4 ms tick
    def tick(self, t):
        e = self.env; dt = TICK / 1000.0
        # ---- V900: no CP, no PP sense. Detection = first EV frame; end of session = CAN silence with the output off
        if self.state != A and not self.relays and t - self.lastRx > T_NOEV:
            keep = self.err
            self.reset(); self.set_state(t, A); e["EnvEVSE_ErrorCode"] = keep
        if self.state == A:
            if self.rxInA:
                self.reset(); self.set_state(t, B1); self.tB1 = t; e["EnvEVSE_ErrorCode"] = 0
                self.waitAuth = 0 if e["EnvEVSE_AnyVehicle"] else 1
            else:
                self.outputs(); return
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
                vlim = self.g("dc_output_voltage_limit_parameter", 6553.5)
                bad = self.g("control_protocol_number") != 1 or self.g("requested_charging_mode") != 1 or (vlim < 6553.0 and vlim > V_RATED)
                if bad:
                    self.err = 306; e["EnvEVSE_ErrorCode"] = 306; self.incompat = 1; self.set_state(t, EHOLD)
                elif vlim < 6553.0:
                    self.incompat, self.confVlim = 0, vlim
                    self.pMax = self.power_limit(); self.iAdv = round(min(I_RATED, self.pMax / max(self.g("battery_voltage", 30.0), 30.0)), 1)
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
            if self.g("ev_connector_latch_status") and self.g("ev_charging_enabled"):
                self.safe = 0; self.set_state(t, SCT)
        elif st == SCT:
            f = e["EnvEVSE_Fault"]
            if t - self.tState >= T_SCT:
                if f == 2: self.fail(t, 207)
                elif f == 4: self.fail(t, 208)
                else: self.ready = 1; self.set_state(t, PRE)
        elif st == PRE:
            vb = self.g("battery_voltage", 0.0)
            if not self.g("ev_charging_enabled") or self.g("ev_charging_stop_control") or e["EnvEVSE_UserStop"]:
                self.set_state(t, DSTOP)
            elif self.g("requested_dc_output_current") > 0 and vb < 6553.0:
                self.vOut += max(-100 * dt, min(100 * dt, vb - self.vOut))      # match the battery voltage at 100 V/s
                if abs(self.vOut - vb) < 2.0: self.relays, self.status = 1, 1; self.set_state(t, CHG)
        elif st == CHG:
            if not self.g("ev_charging_enabled") or self.g("ev_charging_stop_control"):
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
            if not self.g("ev_charging_enabled"): self.disable = 0
            if self.safe and not self.g("ev_connector_latch_status"): self.unlockReq = 0
        # ---- power stage
        self.pMax = self.power_limit()
        vref = max(self.vOut, 30.0)
        if self.state == CHG:
            iNow = min(I_RATED, self.pMax / vref)
            if abs(iNow - self.iAdv) > 0.5 and t - self.tAdv >= T_ADV_MIN:
                self.iAdv, self.tAdv = round(iNow, 1), t
            self.iCmd = max(0.0, min(self.g("requested_dc_output_current"), self.iAdv, self.pMax / vref))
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
            self.bus.send(t, "se_param_1", dict(
                charging_system_error=self.sysErr, ev_supply_equipment_malfunction=self.malf, ev_incompatibility=self.incompat, wait_for_authentication=self.waitAuth,
                ev_authentication_status=self.auth, ev_supply_equipment_stop_control=self.stopCtl, ev_supply_equipment_status=self.status, ev_supply_equipment_ready=self.ready, waiting_state_before_charging_start=0,
                evse_charging_disable=self.disable, digital_communication_toggle=self.toggle, request_to_unlock_latch=self.unlockReq,
                rated_dc_output_voltage=V_RATED, available_dc_output_current=self.iAdv, confirmed_dc_output_voltage_limit=self.confVlim), self)
        elif k == 3:
            est = self.g("estimated_charging_time", 65535)
            self.bus.send(t, "se_param_2", dict(
                control_protocol_number=1, available_dc_output_power=min(12700, int(self.pMax // 50) * 50), dc_output_voltage=round(self.vOut, 1),
                dc_output_current=round(self.iMeas, 1), remaining_charging_time=est), self)
        elif k == 5:
            self.bus.send(t, "se_param_3", dict(se_voltage_control_option=0), self)
        elif k == 7:
            self.bus.send(t, "se_param_4", dict(
                ac_charging_capability=0, dc_charging_capability=1, safe_to_unlatch_connector=self.safe, charging_mode=0,
                rectifier_overload_alarm=0, dc_over_current=0, dc_over_voltage=self.fOV, dc_under_voltage=0, over_temperature=self.fOT,
                can_comm_fail=self.fCAN, short_circuit_detected=self.fSCD, mcb_error=0, ac_over_current=0,
                ac_over_voltage=0, ac_under_voltage=0, earth_fault=0), self)
        elif c in (11, 13, 15, 17):
            name, s, first = {11: ("se_id_low", EVSE_ID, 1), 13: ("se_id_high", EVSE_ID, 9),
                              15: ("se_protocol_id_low", EVSE_PROT, 1), 17: ("se_protocol_id_high", EVSE_PROT, 9)}[c]
            self.bus.send(t, name, text_sig(name, s, first, 8), self)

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
            dc = self.contactor and t - self.tUnplug < T_EV_OPEN      # IR-01: scooter opens its contactor 20 ms after losing PP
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
            if self.g("ev_authentication_status") != 1 and self.g("ev_incompatibility", 1) == 0 and 0x508 in self.rxT and \
               (self.g("wait_for_authentication", 1) == 0 or self.g("ev_authentication_status") == 2):
                self.set_phase(t, P_LATCH)
        elif ph == P_LATCH:
            if t - self.tPhase >= 300: self.latch = 1
            if t - self.tPhase >= 400: self.enabled = 1; self.set_phase(t, P_WAITREADY)
        elif ph == P_WAITREADY:
            if self.g("ev_supply_equipment_ready"): self.set_phase(t, P_CONTACTOR)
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
            if self.full or e["EnvEV_UserStop"] or self.err or evseLost or self.g("ev_supply_equipment_stop_control") or \
               self.g("charging_system_error") or self.g("ev_supply_equipment_malfunction"):
                if self.full or e["EnvEV_UserStop"]: self.stopCtl = 1
                self.reqI = 0.0; self.set_phase(t, P_STOPPING)
        elif ph == P_STOPPING:
            if (i < 0.5 and not self.g("ev_supply_equipment_status")) or evseLost:
                self.contactor = 0; self.stopCtl = 0; self.enabled = 0; self.set_phase(t, P_WAITUNLATCH)
        elif ph == P_WAITUNLATCH:
            if self.g("safe_to_unlatch_connector") or (evseLost and t - self.tPhase > 2000):
                if self.latch and t - self.tPhase >= 300: self.latch = 0; self.toggle = 1; self.set_phase(t, P_DONE)
        if self.phase in (P_IDLE, P_LATCH, P_WAITREADY) and (self.g("charging_system_error") or self.g("ev_supply_equipment_malfunction")):
            self.enabled = 0
            if self.latch and self.g("safe_to_unlatch_connector"): self.latch = 0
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
            self.bus.send(t, "ev_param_1", dict(
                energy_transfer_system_error=0, battery_overvoltage=0, battery_undervoltage=0, battery_current_deviation_error=0, high_battery_temperature=self.err,
                battery_voltage_deviation_error=0, ev_charging_enabled=self.enabled, ev_charging_position=0, ev_charging_stop_control=self.stopCtl, wait_request_to_delay_energy_transfer=0,
                digital_communication_toggle=self.toggle, requested_dc_output_current=round(self.reqI, 1), dc_output_voltage_target_parameter=p["vCv"], dc_output_voltage_limit_parameter=p["vLim"]), self)
        elif k == 2:
            self.bus.send(t, "ev_param_2", dict(control_protocol_number=2 if e["EnvEV_Fault"] == 3 else 1,
                battery_soc=min(100, int(self.soc * 100)), maximum_charging_time=600, estimated_charging_time=self.est_min(i)), self)
        elif k == 4:
            self.bus.send(t, "ev_param_3", dict(ev_voltage_control_option=0), self)
        elif k == 6:
            self.bus.send(t, "ev_param_4", dict(requested_charging_mode=1, ev_connector_latch_status=self.latch, ev_charging_error=0,
                                                   ac_voltage_error=0, ev_on_board_charger_error=0), self)
        elif k == 8:
            self.bus.send(t, "ev_param_6", dict(battery_voltage=round(vb, 1), battery_current=round(i, 1)), self)
        elif k in (10, 12, 14, 16):
            name, s, first = {10: ("ev_id_low", p["evId"], 1), 12: ("ev_id_high", p["evId"], 9),
                              14: ("ev_protocol_id_low", EV_PROT, 1), 16: ("ev_protocol_id_high", EV_PROT, 9)}[k]
            self.bus.send(t, name, text_sig(name, s, first, 8), self)
        elif k in (18, 20, 22) and self.vin and self.g("ev_authentication_status") != 2:
            name, first, n = {18: ("ev_vin_wmi", 1, 3), 20: ("ev_vin_vds", 4, 6), 22: ("ev_vin_vis", 10, 8)}[k]
            self.bus.send(t, name, text_sig(name, self.vin, first, n), self)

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
        cur = (env["EnvEVSE_State"], env["EnvEVSE_ErrorCode"], env["EnvEVSE_OutI"] == 0, 0)
        if cur != last: events.append(dict(t=t, st=cur[0], err=cur[1], i0=cur[2], pps=cur[3])); last = cur
        if t % 100 == 0:
            log.append(dict(t=t / 1000, st=env["EnvEVSE_State"], ph=ev.phase, v=env["EnvEVSE_OutV"], i=env["EnvEVSE_OutI"], p=env["EnvEVSE_OutP"],
                            soc=env["EnvEV_SoC"], req=ev.reqI if ev.phase else 0, adv=evse.iAdv, pmax=evse.pMax, auth=evse.auth, err=env["EnvEVSE_ErrorCode"],
                            wh=env["EnvEVSE_EnergyWh"]))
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
