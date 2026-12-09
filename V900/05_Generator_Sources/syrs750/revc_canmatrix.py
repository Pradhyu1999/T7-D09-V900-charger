# -*- coding: utf-8 -*-
"""CAN matrix of SE-SyRS-V900-001 Rev C in the customer format: Requirement ID | CAN ID | Message Type | Messages | Signals/Node | Scope | Cycle (ms) | State.
One row per signal, from the CAN database source (can tools spec.py = DBC LECCS_IS17017-31_V2_V900.dbc). Message type from the charger's view (TX = charger sends)."""
import os, re, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(_HERE, "..", "..", "04_CAN", "V900_LECCS_CANoe", "tools"), "/home/claude/t7d/v900/can/tools"):
    if os.path.exists(os.path.join(_p, "spec.py")):
        sys.path.insert(0, _p); break
import spec as CANSPEC  # noqa: E402
import revc_tables as TB  # noqa: E402

# 50AH fault bit -> codes that set it (from the Protection sheet)
BIT_CODES = {}
for _p in TB.PROT:
    b = _p[15].split(" ")[0]
    if b and b != "—": BIT_CODES.setdefault(b, []).append(_p[17])

TOUT = {0x500, 0x501, 0x503, 0x505}           # frames with the 1000 ms timeout (SYS-COM-006)
NOT_USED = {0x504: "rx", 0x50B: "tx"}          # AC-only frames

V900 = {  # signal (or 'id:signal' where the name repeats) -> V900 value / use
 # 508H
 "charging_system_error": "0; 1 while a charger or output fault is active, and for 2 s after a failed handshake, compatibility or latch attempt (E305, E306, E309)",
 "ev_supply_equipment_malfunction": "0; 1 while a supply, temperature or internal fault is active (FLT-003)",
 "ev_incompatibility": "1 from power-up until the compatibility check passes in B2, then 0 (STM-011); back to 1 in standby",
 "wait_for_authentication": "Always 1: every session is authenticated by VIN (CNX-008)",
 "ev_authentication_status": "0 Pending until the VIN arrives, 3 In_Progress, 2 Success; 1 Failed for 2 s (I603)",
 "ev_supply_equipment_stop_control": "0; 1 from the start of any stop or shutdown until the next start",
 "ev_supply_equipment_status": "1 from the first charging current in D2 until the current is below 1 A in D4",
 "ev_supply_equipment_ready": "1 from entering D2 until the output is off in D4",
 "waiting_state_before_charging_start": "Always 0 (COM-016)",
 "evse_charging_disable": "1 in standby; 0 from D2 until the stop",
 "0x508:digital_communication_toggle": "Always 0 (COM-016)",
 "request_to_unlock_latch": "0; 1 only after the 60 s permission timeout in B4 (I604)",
 "rated_dc_output_voltage": "Fixed 120.0 V",
 "available_dc_output_current": "15.0 A in standby (customer, 9 Dec 2026); min(20 A, 750 W ÷ battery_voltage) from B2; lower when derating, at most one change per 20 s; 0 in D4",
 "confirmed_dc_output_voltage_limit": "Not_Available until the compatibility check passes, then the scooter's dc_output_voltage_limit_parameter",
 # 509H
 "0x509:control_protocol_number": "Fixed 1 (Version_2)",
 "available_dc_output_power": "Fixed 15 = 750 W. The DBC comment, the CANoe model and the reference model still use the 900 W variant (18); to be aligned",
 "dc_output_voltage": "Measured output voltage, ≤ 20 ms old (STM-025); 0 in standby",
 "dc_output_current": "Measured output current, ≤ 20 ms old (STM-025); 0 in standby",
 "remaining_charging_time": "Not_Available in standby; updated every cycle in D3 (STM-025)",
 # 510H
 "se_voltage_control_option": "0; 1 only if the scooter sets 502H ev_voltage_control_option = 1 (AC-D3-03)",
 # 50AH
 "ac_charging_capability": "Fixed 0 (COM-005)", "dc_charging_capability": "Fixed 1 (COM-005)", "charging_mode": "Fixed 0 = DC (COM-005)",
 "safe_to_unlatch_connector": "1 in standby; 0 from D2; 1 again once the output is below 1 A and ≤ 60 V (AC-D4-02)",
 # 584H–587H
 "evse_id_low": "Unit serial number, characters 1–8, written at end of line (COM-017)",
 "evse_id_high": "Unit serial number, characters 9–16, written at end of line (COM-017)",
 "evse_protocol_id_low": "'IS17017-' in the models; final protocol identifier to be confirmed (COM-017)",
 "evse_protocol_id_high": "'31V2DC09' in the models; final protocol identifier to be confirmed (COM-017)",
 # 500H
 "energy_transfer_system_error": "1 → error shutdown, E307 (FLT-005)", "battery_overvoltage": "1 → error shutdown, E307 (FLT-005)",
 "battery_undervoltage": "1 → error shutdown, E307 (FLT-005)", "battery_current_deviation_error": "1 → error shutdown, E307 (FLT-005)",
 "high_battery_temperature": "1 → error shutdown, E307 (FLT-005)", "battery_voltage_deviation_error": "1 → error shutdown, E307 (FLT-005)",
 "ev_charging_enabled": "1 = permission to start (B4 → D1, AC-B4-01); 0 → 1 in E1 starts a top-up (AC-E1-03)",
 "ev_charging_position": "1 = the charger waits in B4 (I607)",
 "ev_charging_stop_control": "1 = scooter stop: ramp down at 200 A/s (AC-D3-06)",
 "wait_request_to_delay_energy_transfer": "1 holds the B4 permission timer (V1 signal)",
 "0x500:digital_communication_toggle": "Ignored; 1 is not a fault (COM-016)",
 "requested_dc_output_current": "Current set-point = min(request, available_dc_output_current); values above 20 A are limited and logged (COM-018)",
 "dc_output_voltage_target_parameter": "CV target; must not exceed the limit parameter (AC-B2-01)",
 "dc_output_voltage_limit_parameter": "Must be ≤ 120 V for compatibility (AC-B2-01); copied to confirmed_dc_output_voltage_limit",
 # 501H
 "0x501:control_protocol_number": "Must be 1, else incompatible, E306 (AC-B2-01)",
 "battery_soc": "Logged (LOG-001); 100 % decides end of charge versus pause (AC-D3-08, AC-D4-06, AC-D4-09)",
 "maximum_charging_time": "Received; not used by the charger", "estimated_charging_time": "Received; not used by the charger",
 # 502H, 503H
 "ev_voltage_control_option": "1 → 510H se_voltage_control_option = 1 and voltage control (AC-D3-03)",
 "requested_charging_mode": "Must be 1 = DC, else incompatible, E306 (AC-B2-01)",
 "ev_connector_latch_status": "1 needed within 5 s in B3 (E309); 0 under load → emergency stop, E303",
 "ev_charging_error": "1 → error shutdown, E307 (FLT-005)", "ac_voltage_error": "1 → error shutdown, E307 (FLT-005)",
 "ev_on_board_charger_error": "1 → error shutdown, E307 (FLT-005)",
 # 505H
 "battery_voltage": "Sets available_dc_output_current (750 W ÷ V) and the D2 voltage match (±2 V within 3 s, else E213)",
 "battery_current": "Received; not used by the charger",
 # 580H–583H, 588H–58AH
 "ev_id_low": "Collected in B1 (EC-B1-01); kept in the CAN trace", "ev_id_high": "Collected in B1 (EC-B1-01); kept in the CAN trace",
 "ev_protocol_id_low": "Collected in B1 (EC-B1-01); kept in the CAN trace", "ev_protocol_id_high": "Collected in B1 (EC-B1-01); kept in the CAN trace",
 "ev_vin_wmi": "VIN characters 1–3 for authentication against the paired list (STM-013)",
 "ev_vin_vds": "VIN characters 4–9 for authentication against the paired list (STM-013)",
 "ev_vin_vis": "VIN characters 10–17 for authentication against the paired list (STM-013)",
}

PARENT_MSG = {0x508: "SYS-COM-002, SYS-COM-011, SYS-COM-013", 0x509: "SYS-COM-002, SYS-COM-011, SYS-COM-013", 0x510: "SYS-COM-002, SYS-COM-011, SYS-COM-013",
              0x50A: "SYS-COM-002, SYS-COM-011, SYS-COM-013", 0x50B: "SYS-COM-005", 0x584: "SYS-COM-004, SYS-COM-017", 0x585: "SYS-COM-004, SYS-COM-017",
              0x586: "SYS-COM-004, SYS-COM-017", 0x587: "SYS-COM-004, SYS-COM-017", 0x504: "SYS-COM-003", 0x502: "SYS-COM-003, SYS-DCO-008",
              0x588: "SYS-COM-003, SYS-STM-013, SYS-CNX-008", 0x589: "SYS-COM-003, SYS-STM-013, SYS-CNX-008", 0x58A: "SYS-COM-003, SYS-STM-013, SYS-CNX-008"}
PARENT_SIG = {"ev_incompatibility": "SYS-STM-011, SYS-CHG-013", "wait_for_authentication": "SYS-CNX-008", "ev_authentication_status": "SYS-CNX-008",
              "rated_dc_output_voltage": "SYS-STM-004", "available_dc_output_current": "SYS-STM-011", "confirmed_dc_output_voltage_limit": "SYS-STM-011",
              "charging_system_error": "SYS-COM-009", "ev_supply_equipment_malfunction": "SYS-COM-009", "waiting_state_before_charging_start": "SYS-COM-016",
              "digital_communication_toggle": "SYS-COM-016", "dc_output_voltage": "SYS-STM-025", "dc_output_current": "SYS-STM-025", "remaining_charging_time": "SYS-STM-025",
              "ac_charging_capability": "SYS-COM-005", "dc_charging_capability": "SYS-COM-005", "charging_mode": "SYS-COM-005", "se_voltage_control_option": "SYS-DCO-008",
              "requested_dc_output_current": "SYS-COM-018", "dc_output_voltage_limit_parameter": "SYS-STM-010, SYS-CHG-013", "dc_output_voltage_target_parameter": "SYS-STM-010",
              "requested_charging_mode": "SYS-STM-010, SYS-CHG-013", "battery_voltage": "SYS-STM-011, SYS-STM-021, SYS-STM-022", "battery_soc": "SYS-LOG-001, SYS-STM-028",
              "energy_transfer_system_error": "SYS-FLT-005", "battery_overvoltage": "SYS-FLT-005", "battery_undervoltage": "SYS-FLT-005", "battery_current_deviation_error": "SYS-FLT-005",
              "high_battery_temperature": "SYS-FLT-005", "battery_voltage_deviation_error": "SYS-FLT-005", "ev_charging_error": "SYS-FLT-005", "ac_voltage_error": "SYS-FLT-005",
              "ev_on_board_charger_error": "SYS-FLT-005", "evse_id_low": "SYS-MFG-004", "evse_id_high": "SYS-MFG-004"}

_TOK = {"se": "SE", "ev": "EV", "param": "Param", "id": "ID", "protocol": "Protocol", "low": "Low", "high": "High", "vin": "VIN", "wmi": "WMI", "vds": "VDS", "vis": "VIS"}

def msg_name(m):
    return "IS17017_" + "_".join(_TOK.get(t, t) for t in m["name"].split("_"))

def _fmt_num(x):
    return ("%g" % x) if isinstance(x, float) else str(x)

def values(m, s):
    out = []
    if s.get("ascii") or (s["length"] > 16 and s["factor"] == 1 and not s["values"]):
        return [f"ASCII text, {s['length'] // 8} characters (byte 0 = first character; 0x00 = unused)"]
    rng = re.search(r"Valid range 0\.\.([\d.]+)", s["comment"])
    if s["length"] == 1 or (s["values"] and s["factor"] == 1 and s["unit"] == "" and s["length"] <= 3):
        for k in sorted(s["values"]): out.append(f"0x{k:X} {s['values'][k]}")
        return out
    unit = s["unit"]
    if rng:
        out.append(f"Range 0–{rng.group(1)} {unit}, {_fmt_num(s['factor'])} {unit}/bit".replace("  ", " "))
    elif s["name"] == "battery_soc":
        out.append("Range 0–100 %, 1 %/bit")
    elif s["factor"] != 1:
        mx = s["max"] - s["factor"] if s["values"] else s["max"]
        out.append(f"Range 0–{_fmt_num(round(mx, 4))} {unit}, {_fmt_num(s['factor'])} {unit}/bit")
    elif s["name"] == "control_protocol_number":
        pass
    else:
        out.append(f"Range 0–{s['max']} {unit}".strip())
    for k in sorted(s["values"]):
        out.append(f"0x{k:X} {s['values'][k]}")
    return out

def statement(m, s):
    sig, cyc, mid = s["name"], m["cycle"], m["id"]
    if mid in NOT_USED:
        return (f"The system shall not transmit {sig} (50BH carries AC parameters; the V900 is DC-only, SYS-COM-005)." if NOT_USED[mid] == "tx"
                else f"The system shall ignore {sig} (504H carries AC on-board charger limits; the V900 is DC-only).")
    if m["tx"] == "EVSE":
        return f"The system shall transmit {sig} to the EV over CAN every {cyc} ms."
    t = f"The system shall receive {sig} from the EV over CAN every {cyc} ms"
    if mid in TOUT: t += "; if the frame is not received for 1000 ms during energy transfer it shall perform an error shutdown (E304)"
    return t + "."

def v900(m, s):
    k1, k2 = f"0x{m['id']:03X}:{s['name']}", s["name"]
    if k1 in V900: return V900[k1]
    if k2 in V900: return V900[k2]
    if s["name"] in BIT_CODES:
        c = BIT_CODES[s["name"]]
        return "0; 1 while " + (c[0] if len(c) == 1 else "any of " + ", ".join(c)) + " is active (Protection sheet, COM-009)"
    if m["id"] in NOT_USED: return "Not used"
    raise KeyError(k1)

def parent(m, s):
    ids = []
    if m["tx"] == "EV" and m["id"] not in NOT_USED:
        ids += ["SYS-COM-003"] + (["SYS-COM-006"] if m["id"] in TOUT else []) + ["SYS-COM-012"]
    ids += [x.strip() for x in PARENT_MSG.get(m["id"], "").split(",") if x.strip()]
    if s["name"] in BIT_CODES: ids.append("SYS-COM-009")
    ids += [x.strip() for x in PARENT_SIG.get(s["name"], "").split(",") if x.strip()]
    return ", ".join(dict.fromkeys(ids))

ORDER = [0x508, 0x509, 0x510, 0x50A, 0x584, 0x585, 0x586, 0x587, 0x50B, 0x500, 0x501, 0x502, 0x503, 0x505, 0x580, 0x581, 0x582, 0x583, 0x588, 0x589, 0x58A, 0x504]

def rows():
    by = {m["id"]: m for m in CANSPEC.MESSAGES}
    out, n = [], 0
    for mid in ORDER:
        m = by[mid]
        for s in m["signals"]:
            n += 1
            state = "\n".join([statement(m, s)] + values(m, s) + ["V900: " + v900(m, s)])
            out.append(dict(rid=f"SYS-CAN-{n:03d}", canid=f"0x{mid:03X}", mtype="TX" if m["tx"] == "EVSE" else "RX", msg=msg_name(m), sig=s["name"],
                            scope="Not used" if mid in NOT_USED else "SW", cycle=m["cycle"], state=state, parent=parent(m, s),
                            start=s["start"], length=s["length"], factor=s["factor"], unit=s["unit"], m=m, s=s))
    return out


DUP = {"control_protocol_number", "digital_communication_toggle"}   # same name in an EV and an EVSE frame

def used_in(row_list, m, sname, limit=14):
    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(sname) + r"(?![A-Za-z0-9_])")
    tag = f"{m['id']:03X}H"
    ids = []
    for r in row_list:
        t = r[4] + " " + r[5]
        if pat.search(t) and (sname not in DUP or tag in t):
            ids.append(r[0])
    if not ids: return "—"
    return ", ".join(ids[:limit]) + (f" … (+{len(ids) - limit})" if len(ids) > limit else "")
