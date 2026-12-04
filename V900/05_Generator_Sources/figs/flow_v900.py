# -*- coding: utf-8 -*-
"""V900 charging flow (750 W, CAN-only detection, key-ON resume), redrawn from the team's 'charging Flow.png'.
One node / edge list -> Graphviz PNG + editable draw.io file (positions taken from the Graphviz layout).
Usage: flow_v900.py OUTDIR"""
import json, os, subprocess, sys
from xml.sax.saxutils import escape
def attr(s): return escape(s, {'"': "&quot;"})

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
# actor colours follow the original swimlane legend
COL = {"EVSE": ("#FFF2CC", "#D6B656"), "EV": ("#DAE8FC", "#6C8EBF"), "IOT": ("#D5E8D4", "#82B366"), "USER": ("#E1D5E7", "#9673A6"),
       "DEC": ("#F5F5F5", "#666666"), "ERR": ("#F8CECC", "#B85450"), "END": ("#E1D5E7", "#9673A6"), "LOOP": ("#D5E8D4", "#82B366"), "CON": ("#FFFFFF", "#2E8B2E")}
N = []   # (id, kind, actor, text, changed-tag)
E = []   # (src, dst, label, style)

def n(i, kind, actor, text, tag=""): N.append((i, kind, actor, text, tag))
def e(a, b, lab="", st="n"): E.append((a, b, lab, st))

# ------------------------------------------------------------------ follows the team's flow box by box; Δ = changed, ? = to confirm
n("S0", "dec", "DEC", "AC power\nis available?")
n("P11", "box", "EVSE", "1.1 Standby (before EV detection) / power ON  [state A]\n"
  "EVSE transmits from power ON: 508 / 509 / 510 / 50A every 100 ms, 584-587 every 1 s\n"
  "§508 se_param_1: charging_system_error=0 (B0.0) · ev_incompatibility=0 (B0.2)\n"
  "§   wait_for_authentication=1 (B0.3) · ev_authentication_status=000 (B0.4-6)\n"
  "§   ev_supply_equipment_stop_control=0 (B1.0) · ev_supply_equipment_status=0 (B1.1)\n"
  "§   ev_supply_equipment_ready=0 (B1.3) · evse_charging_disable=1 (B1.5) · request_to_unlock_latch=0 (B1.7)\n"
  "§509 se_param_2: control_protocol_number=1 (B0) · available_dc_output_power=15 x 50 W = 750 W (B1)\n"
  "§510 se_param_3: se_voltage_control_option=0 (B0.1)\n"
  "§50A se_param_4: ac_charging_capability=0 (B0.0) · dc_charging_capability=1 (B0.1)\n"
  "§   safe_to_unlatch_connector=1 (B0.2, your 'Unlatch=1') · charging_mode=0 DC (B0.3)\n"
  "§   all fault bits B1.0-B1.6, B2.0-B2.4 = 0", "Δ2 ?a ?g ?i")
n("P12", "box", "EV", "1.2 EV detected - CAN ID 500 detection (no CP)  [state B1]\n"
  "§501 ev_param_2: control_protocol_number=1 (B0) · battery_soc (B1)\n"
  "§503 ev_param_4: requested_charging_mode=1 DC (B0.0) · ev_connector_latch_status=0 (B0.1)\n"
  "§500 ev_param_1: ev_charging_enabled=0 (B1.0) · dc_output_voltage_limit_parameter (B6-7)\n"
  "§505 ev_param_6: battery_voltage (B0-1)\n"
  "§588-58A ev_vin_wmi / ev_vin_vds / ev_vin_vis: VIN, 17 ASCII chars\n"
  "§580-583 ev_id_low / ev_id_high / ev_protocol_id_low / ev_protocol_id_high", "Δ1")
n("DTEMP", "dec", "DEC", "Charger temp\n< threshold?")
n("ETEMP", "box", "ERR", "Error - high temp  [F11 / E401]\n§50A over_temperature=1 (B1.4) · 508 ev_supply_equipment_malfunction=1 (B0.1)")
n("WTEMP", "box", "DEC", "Wait 1 s")
n("P13", "box", "EVSE", "1.3 Compatibility and authentication logic  [state B2]\n"
  "compatible if protocol V2, DC mode, EV V limit <= EVSE rated V\n"
  "§check 501 control_protocol_number = 1 · 503 requested_charging_mode = 1\n"
  "§      500 dc_output_voltage_limit_parameter <= 508 rated_dc_output_voltage\n"
  "§508: ev_authentication_status = 011 in progress (B0.4-6)\n"
  "§508: confirmed_dc_output_voltage_limit (B6-7)")
n("DCOMP", "dec", "DEC", "Compatibility\nin 6 s?")
n("ECOMP", "box", "ERR", "Auth = 001, Incompatible = 1  [F14 / F15]\n§508: ev_incompatibility=1 (B0.2) -> E306\n§no handshake in 6 s: 508 charging_system_error=1 (B0.0) -> E305", "?b")
n("DAUTH", "dec", "DEC", "Auth success\nin 60 s?")
n("EAUTH", "box", "ERR", "Auth = 001  [F16 / I603]\n§508: ev_authentication_status = 001 failed (B0.4-6)")
n("P21", "box", "EV", "2.1 Latching  [state B3 -> B4]\nAuth updates to 010 (success)\n"
  "§508: ev_authentication_status = 010 (B0.4-6)\n§503: ev_connector_latch_status = 1 (B0.1)   500: ev_charging_enabled = 1 (B1.0)")
n("DLATCH", "dec", "DEC", "Latch successful\nin 5 s?")
n("ELATCH", "box", "ERR", "Charging system error = 1  [F17]\n§508: charging_system_error=1 (B0.0)")
n("P22", "box", "EVSE", "2.2 Safety checks  [state D1]\nTurn on voltage 58.4 V (no-load voltage)\nStart safety checks\n"
  "§500: requested_dc_output_current = 0 A (B2-3)\n§50A: safe_to_unlatch_connector = 1 until ev_supply_equipment_ready = 1", "?c")
n("DSAFE", "dec", "DEC", "Safety checks\npass?")
n("ESAFE", "box", "ERR", "FAILURE  [F18 / F19]\nturn off voltage · time-out to battery voltage 2 s\n"
  "§short circuit: 50A short_circuit_detected=1 (B1.6) + 508 charging_system_error=1 (B0.0) -> E207\n"
  "§insulation: 508 charging_system_error=1 (B0.0) + ev_supply_equipment_malfunction=1 (B0.1) -> E208")
n("DRETRY", "dec", "DEC", "Retries < 3?")
n("EFAIL", "box", "ERR", "Charging failed\n§508 charging_system_error stays 1 until restart")
n("P23", "box", "IOT", "Start  [state D2]\nEV 500: Req DC current = 0 A\nEVSE 508: Disable = 0, Ready = 1 -> EVSE status = 1 (charging)\n"
  "§500: requested_dc_output_current=0 (B2-3)\n"
  "§508: evse_charging_disable=0 (B1.5) · ev_supply_equipment_ready=1 (B1.3) · ev_supply_equipment_status=1 (B1.1)\n"
  "§50A: safe_to_unlatch_connector = 0 (B0.2)")
n("P31", "box", "EVSE", "3.1 Power flow (high voltage active)  [state D3]\nEV requests current and voltage target; EVSE supplies and reports actuals (<= 750 W)\n"
  "§500: requested_dc_output_current (B2-3, 0.1 A) · dc_output_voltage_target_parameter (B4-5, 0.1 V)\n"
  "§505: battery_voltage (B0-1) · battery_current (B2-3)   501: battery_soc (B1)\n"
  "§509: dc_output_voltage (B2-3) · dc_output_current (B4-5) · available_dc_output_power 15 (B1)\n"
  "§509: remaining_charging_time (B6-7)   508: available_dc_output_current (B4-5)", "Δ2")
n("P32", "box", "IOT", "3.2 Charging starts\nIoT and EV continuously monitor for interrupts, faults or completion\nThis charging session to be remembered")
n("LOOP", "ell", "LOOP", "while (Active_Charging_Session)\nstart event polling cycle")
n("CF", "dec", "DEC", "if (fault while\ncharging)\nsee fault table", "Δ5")
n("AF", "box", "ERR", "Fault reaction per fault table F1-F23\nemergency: output off <= 30 ms\nerror: ramp-down >= 200 A/s, then off\n"
  "§508: charging_system_error=1 (B0.0) and / or ev_supply_equipment_malfunction=1 (B0.1)\n§50A: matching fault bit (B1 / B2)   -> state E3", "Δ5")
n("CAC", "dec", "DEC", "if (AC voltage\ndropped)")
n("C205", "dec", "DEC", "AC dropped\nbelow 205 V?", "?e")
n("ADER", "box", "IOT", "Derate the charger DC output\n§508 available_dc_output_current (B4-5) ↓ · 509 available_dc_output_power (B1) ↓")
n("C180", "dec", "DEC", "AC dropped\nbelow 180 V?", "?e")
n("ACUT", "box", "IOT", "Cut off charging  [F2 / E103]\n§50A ac_under_voltage=1 (B2.3) · 508 ev_supply_equipment_malfunction=1 (B0.1)")
n("CCV", "dec", "DEC", "if (EV request\nfor CV)\nev_voltage_control_\noption = 1 (502)", "?d")
n("ACV", "box", "IOT", "Enable charger CV mode\nEV charging stop = 0\n§510: se_voltage_control_option = 1 (B0.1)   500: ev_charging_stop_control = 0 (B1.3)")
n("CKEY", "dec", "DEC", "if (Key ON /\nEV stop)\nev_charging_stop_\ncontrol = 1 (500)")
n("K1", "box", "EV", "Target user turns key ON\nEV sets Stop Control = 1 (ID 500)\nEV charge ramp-down 200 A/s\n"
  "§500: ev_charging_stop_control=1 (B1.3) · requested_dc_output_current -> 0 · ev_charging_enabled=0 (B1.0)\n"
  "§508: ev_supply_equipment_stop_control=1 (B1.0) · ev_supply_equipment_status=0 (B1.1) · ev_supply_equipment_ready=0 (B1.3)\n"
  "§optional: 500 digital_communication_toggle=1 (B1.5) before the EV stops CAN", "?h")
n("K2", "dec", "DEC", "if (user action\n== Key OFF)")
n("K3", "box", "EV", "Key OFF\nresume POST-AUTH (state B1)\nsession kept, no re-authentication\n§508 ev_authentication_status stays 010 · EVSE keeps transmitting", "Δ4")
n("K4", "dec", "DEC", "if (EV CAN back\nin bus?)\n500 ev_param_1\nreceived")
n("K5", "dec", "DEC", "Same VIN as the\npaused session?\nev_vin_wmi / vds / vis", "Δ4")
n("KEND", "ell", "END", "Resume window expired (TBC):\nsession closed, record saved\n-> idle", "Δ4")
n("CEND", "dec", "DEC", "if (End charge triggered)\nbattery_soc = 100 % / EV stop\nor < 1 A at 60 V for 1 min")
n("E1A", "box", "EVSE", "Charge ramps down current (min rate 100 A/s)  [state D4]\n§508: ev_supply_equipment_stop_control=1 (B1.0) · available_dc_output_current -> 0 (B4-5)", "Δ3")
n("E1B", "box", "EVSE", "END CHARGING SESSION\nopen element (state D4), EVSE status = 0\n§508: ev_supply_equipment_status=0 (B1.1) · ev_supply_equipment_ready=0 (B1.3)", "Δ3")
n("E1C", "box", "EVSE", "Charge complete - connector stays latched  [state E1]\n"
  "§508: evse_charging_disable=1 (B1.5) · request_to_unlock_latch=0 (B1.7): the charger never asks to unlock\n"
  "§50A: safe_to_unlatch_connector=1 (B0.2) once I < 1 A and V <= 60 V\nsession record closed (kWh final) · standby frames continue", "Δ3 Δ6")
n("KON", "dec", "DEC", "Key ON?\n(user, at the\nscooter)", "Δ6")
n("E1D", "box", "EV", "Scooter unlatches (it drives the latch)\n§503: ev_connector_latch_status = 0 (B0.1) · 500: ev_charging_enabled = 0 (B1.0)\nuser unplugs -> EV CAN stops", "Δ6")
n("ENDN", "ell", "END", "System returns to\nLOCKED CHARGER STATE (IDLE)\n(break loop; standby frames continue)")
n("WAIT", "box", "DEC", "Wait 50 ms (yield)")

# edges: n normal, y success/true, f fail, b back/loop, t true branch
GO = {"S0": "go to\nAC power", "P11": "go to 1.1\nStandby", "LOOP": "go to\nloop", "P21": "go to 2.1\nLatching"}
_k = [0]
def go(a, target, l="", st="b2"):
    _k[0] += 1; i = f"G{_k[0]}"
    n(i, "con", "CON", GO[target]); e(a, i, l, st)
e("S0", "P11", "yes", "y"); e("S0", "S0", "no: wait", "b")
e("P11", "P12", "EV connected:\nEV starts sending 500-503", "n")
e("P12", "DTEMP"); e("DTEMP", "P13", "yes", "y"); e("DTEMP", "ETEMP", "no", "f"); e("ETEMP", "WTEMP", "", "f"); go("WTEMP", "P11")
e("P13", "DCOMP"); e("DCOMP", "DAUTH", "yes", "y"); e("DCOMP", "ECOMP", "FAIL", "f"); go("ECOMP", "P11")
e("DAUTH", "P21", "SUCCESS", "y"); e("DAUTH", "EAUTH", "FAIL", "f"); go("EAUTH", "P11")
e("P21", "DLATCH"); e("DLATCH", "P22", "yes", "y"); e("DLATCH", "ELATCH", "fail", "f"); go("ELATCH", "P11")
e("P22", "DSAFE"); e("DSAFE", "P23", "SUCCESS", "y"); e("DSAFE", "ESAFE", "FAILURE", "f")
e("ESAFE", "DRETRY", "", "f"); e("DRETRY", "P22", "yes: retry", "b"); e("DRETRY", "EFAIL", "no", "f"); go("EFAIL", "S0", "charging failed")
e("P23", "P31"); e("P31", "P32"); e("P32", "LOOP")
e("LOOP", "CF"); e("CF", "AF", "TRUE", "t"); e("CF", "CAC", "FALSE", "n"); go("AF", "P11", "after unplug")
e("CAC", "C205", "TRUE", "t"); e("CAC", "CCV", "FALSE", "n")
e("C205", "ADER", "yes", "n"); e("C205", "C180", "", "n"); e("C180", "ACUT", "yes", "n"); go("ADER", "LOOP", "continue"); go("ACUT", "LOOP", "continue")
e("CCV", "ACV", "TRUE", "t"); e("CCV", "CKEY", "FALSE", "n"); go("ACV", "LOOP", "continue")
e("CKEY", "K1", "TRUE", "t"); e("CKEY", "CEND", "FALSE", "n")
e("K1", "K2"); e("K2", "K3", "YES", "y"); e("K2", "K2", "no: wait", "b")
e("K3", "K4"); e("K4", "K5", "YES", "y"); e("K4", "K4", "NO: wait", "b"); e("K4", "KEND", "window expired", "f")
go("K5", "P21", "YES: resume\n(skip 1.3 auth)", "b2"); go("K5", "P11", "NO: new session", "b2")
e("CEND", "E1A", "TRUE", "t"); e("CEND", "WAIT", "FALSE", "n"); e("E1A", "E1B"); e("E1B", "E1C"); e("E1C", "KON"); e("KON", "KON", "no: stay latched", "b"); e("KON", "E1D", "YES", "y"); e("E1D", "ENDN")
go("WAIT", "LOOP", "continue")

SAME = [("DTEMP", "ETEMP"), ("DCOMP", "ECOMP"), ("DAUTH", "EAUTH"), ("DLATCH", "ELATCH"), ("DSAFE", "ESAFE"), ("ESAFE", "DRETRY"),
        ("CF", "AF"), ("CAC", "C205"), ("CCV", "ACV"), ("CKEY", "K1")]
EST = {"n": ("#404040", "solid", 1.2), "y": ("#2E8B2E", "solid", 1.6), "f": ("#C00000", "solid", 1.6),
       "b": ("#2E8B2E", "dashed", 1.3), "b2": ("#2E8B2E", "dashed", 1.3), "t": ("#1F4FD8", "solid", 1.6)}

CHANGES = [
    ("Δ1", "No CP: the EV is detected by CAN ID 500 only. The EVSE transmits its standby frames from power ON, as in your flow."),
    ("Δ2", "Power 750 W: 509 Power = 750 W (was 3000 W)."),
    ("Δ3", "End of charge: ramp down and open the output first; set disable and the unlatch request only when I < 1 A and V <= 60 V "
           "(was: unlatch request before the ramp)."),
    ("Δ4", "Key-ON resume without PP sense: when CAN comes back, check it is the same VIN (a different scooter starts a new session); "
           "the pause ends after a resume window (TBC). Resume re-enters at 2.1 latching, then permission, safety check and start, "
           "without re-authentication (as on your State Machine page)."),
    ("Δ6", "After a full charge the connector stays latched until the user turns the key ON: the charger only allows unlatching "
           "(safe_to_unlatch_connector = 1) and never requests it (request_to_unlock_latch = 0); the scooter unlatches at key ON. Key ON while still charging = pause (Δ4)."),
    ("Δ5", "Added fault check in the loop: without CP or PP sense a connector pull is only seen as a current collapse. "
           "CAN loss counts only while charging, so the key-ON pause is not an error."),
]
CHECKS = [
    ("?a", "Standby values: the public LECCS V2 reference trace starts with ev_incompatibility = 1 (cleared when the handshake passes) "
           "and evse_charging_disable = 0 (set only after the stop). Your flow has ev_incompatibility = 0, evse_charging_disable = 1."),
    ("?b", "Compatibility fail sets ev_authentication_status = 001; in V2, 001 means authentication failed. ev_incompatibility = 1 alone may be enough."),
    ("?c", "58.4 V no-load suits a 16-cell LFP pack only; the V900 Rev B documents assume a short-circuit (R3) and insulation test. "
           "Which does the 750 W hardware do?"),
    ("?d", "'EV request for CV' mapped to ev_voltage_control_option = 1 (502 B0.0); the EVSE answers with se_voltage_control_option (510 B0.1). Confirm the scooter uses this bit."),
    ("?e", "AC limits 205 / 180 V; the V900 documents use 207 / 176 V (1 s) and 276 V over-voltage."),
    ("?g", "EVSE transmitting with nothing plugged in: no other node ACKs its frames, so the CAN controller goes error-passive and "
           "keeps retransmitting. Use one-shot mode (no auto-retransmit) in standby, or accept error-passive; it recovers when the scooter connects."),
    ("?h", "Key ON: the draft has digital_communication_toggle (500 B1.5 EV, 508 B1.6 EVSE) to request a planned CAN stop. "
           "Should the scooter set it before it stops CAN at key ON?"),
    ("?i", "'Unlatch=1' in your 508 list: 508 has only request_to_unlock_latch (B1.7). safe_to_unlatch_connector is 50A B0.2, so it is mapped there."),
]
OPEN = []

FRAMES = ("CAN frames - Draft IS 17017-31 V2 Annex FF (500 kbit/s, 11-bit IDs, Intel byte order, 100 ms unless noted); names as in the LECCS repo DBC IS_17017_31_Updated.dbc",
          ["ID / message", "From", "Signals (byte.bit)"], [
    ("500 ev_param_1", "EV", "B0.0-5 energy_transfer_system_error, battery_overvoltage, battery_undervoltage, battery_current_deviation_error, high_battery_temperature, "
                             "battery_voltage_deviation_error · B1.0 ev_charging_enabled · B1.2 ev_charging_position · B1.3 ev_charging_stop_control · "
                             "B1.4 wait_request_to_delay_energy_transfer (V1) · B1.5 digital_communication_toggle · B2-3 requested_dc_output_current (0.1 A) · "
                             "B4-5 dc_output_voltage_target_parameter · B6-7 dc_output_voltage_limit_parameter"),
    ("501 ev_param_2", "EV", "B0 control_protocol_number (1 = V2) · B1 battery_soc (%) · B2-3 maximum_charging_time · B4-5 estimated_charging_time"),
    ("502 ev_param_3", "EV", "B0.0 ev_voltage_control_option (CV request)"),
    ("503 ev_param_4", "EV", "B0.0 requested_charging_mode (1 = DC) · B0.1 ev_connector_latch_status · B0.2 ev_charging_error · B0.3 ac_voltage_error · "
                             "B0.4 ev_on_board_charger_error"),
    ("504 ev_param_5", "EV", "AC / OBC limits (AC only, not used)"),
    ("505 ev_param_6", "EV", "B0-1 battery_voltage · B2-3 battery_current"),
    ("508 se_param_1", "EVSE", "B0.0 charging_system_error · B0.1 ev_supply_equipment_malfunction · B0.2 ev_incompatibility · B0.3 wait_for_authentication · "
                               "B0.4-6 ev_authentication_status · B1.0 ev_supply_equipment_stop_control · B1.1 ev_supply_equipment_status · "
                               "B1.3 ev_supply_equipment_ready · B1.4 waiting_state_before_charging_start (V1) · B1.5 evse_charging_disable · "
                               "B1.6 digital_communication_toggle · B1.7 request_to_unlock_latch · B2-3 rated_dc_output_voltage · "
                               "B4-5 available_dc_output_current · B6-7 confirmed_dc_output_voltage_limit"),
    ("509 se_param_2", "EVSE", "B0 control_protocol_number · B1 available_dc_output_power (50 W/bit, 15 = 750 W) · B2-3 dc_output_voltage · "
                               "B4-5 dc_output_current · B6-7 remaining_charging_time"),
    ("50A se_param_4", "EVSE", "B0.0 ac_charging_capability · B0.1 dc_charging_capability · B0.2 safe_to_unlatch_connector · B0.3 charging_mode (0 = DC) · "
                               "B1.0-6 and B2.0-4 fault bits (fault table)"),
    ("50B se_param_5", "EVSE", "AC output data (AC only, not used)"),
    ("510 se_param_3", "EVSE", "B0.1 se_voltage_control_option (CV answer)"),
    ("580-583 ev_id_low, ev_id_high, ev_protocol_id_low, ev_protocol_id_high", "EV", "EV ID and protocol ID, ASCII (one text signal per frame)"),
    ("584-587 se_id_low, se_id_high, se_protocol_id_low, se_protocol_id_high", "EVSE", "EVSE ID and protocol ID, ASCII, every 1000 ms"),
    ("588-58A ev_vin_wmi, ev_vin_vds, ev_vin_vis", "EV", "VIN, 17 ASCII characters (588 B0-2, 589 B0-5, 58A B0-7)"),
])
FAULTS = ("Fault management - faults mapped to the draft's CAN flags (codes from the V2 / V900 documents)",
          ["#", "Fault", "Detected by / threshold", "CAN flags set", "Reaction", "Then"], [
    ("F1", "AC over-voltage", "> 276 V for 1 s (V900 docs)", "50A ac_over_voltage · 508 ev_supply_equipment_malfunction", "error ramp >= 200 A/s (E101)", "E3, retry when mains OK"),
    ("F2", "AC under-voltage", "your flow: derate < 205 V, cut off < 180 V", "50A ac_under_voltage · 508 ev_supply_equipment_malfunction", "cut off (E103)", "your flow: continue loop"),
    ("F3", "AC input over-current", "input current limit", "50A ac_over_current · 508 ev_supply_equipment_malfunction", "error ramp", "E3"),
    ("F4", "MCB / RCD trip", "supply lost", "50A mcb_error (if still powered)", "output off", "restart at power ON"),
    ("F5", "Earth fault / PE missing", "PE check (TBC-29, not in hardware)", "50A earth_fault · 508 ev_supply_equipment_malfunction", "do not start / stop", "E3"),
    ("F6", "DC over-voltage", "> 508 confirmed_dc_output_voltage_limit", "50A dc_over_voltage · 508 charging_system_error", "error ramp (E204)", "E3"),
    ("F7", "DC absolute over-voltage", "> 150 V", "50A dc_over_voltage · 508 charging_system_error", "emergency <= 30 ms (E205)", "E3"),
    ("F8", "DC over-current", "> request + margin", "50A dc_over_current · 508 charging_system_error", "error ramp", "E3"),
    ("F9", "DC under-voltage", "output below battery V", "50A dc_under_voltage · 508 charging_system_error", "error ramp", "E3"),
    ("F10", "Rectifier overload", "module limit", "50A rectifier_overload_alarm · 508 ev_supply_equipment_malfunction", "derate, then stop", "E3 if persists"),
    ("F11", "Over-temperature", "charger temp > threshold", "50A over_temperature · 508 ev_supply_equipment_malfunction", "your flow: do not start, wait 1 s (E401)", "standby"),
    ("F12", "CAN lost while charging", "no EV frame 1 s, current > 0", "50A can_comm_fail · 508 charging_system_error", "error ramp (E304)", "E3 (not in key-ON pause)"),
    ("F13", "EV error", "500 error flags (B0.0-5) or 503 ev_charging_error / ac_voltage_error / ev_on_board_charger_error = 1", "508 charging_system_error", "error ramp (E307)", "E3"),
    ("F14", "Handshake timeout", "no valid handshake in 6 s", "508 charging_system_error", "never energised (E305)", "standby"),
    ("F15", "EV incompatible", "protocol / mode / V limit", "508 ev_incompatibility = 1", "never energised (E306)", "standby"),
    ("F16", "Authentication failed", "not done in 60 s", "508 ev_authentication_status = 001", "never energised (I603)", "standby"),
    ("F17", "Latch not reported", "503 ev_connector_latch_status not 1 in 5 s", "508 charging_system_error", "never energised", "standby"),
    ("F18", "Short-circuit check failed", "2.2 safety check", "50A short_circuit_detected · 508 charging_system_error", "output off (E207)", "retry < 3, then failed"),
    ("F19", "Insulation check failed", "2.2 safety check", "508 charging_system_error + ev_supply_equipment_malfunction", "output off (E208)", "retry < 3, then failed"),
    ("F20", "EV in wrong position", "500 ev_charging_position = 1", "-", "do not start", "wait"),
    ("F21", "Current collapse / pull under load", "I < 10 % of setpoint for 5 ms", "508 charging_system_error", "emergency <= 30 ms (E308)", "E3"),
    ("F22", "Latch opened under load", "503 ev_connector_latch_status = 0 while charging", "508 charging_system_error", "emergency <= 30 ms", "E3"),
    ("F23", "Stop from app / charger", "IoT command", "508 ev_supply_equipment_stop_control = 1", "normal ramp >= 100 A/s (I601)", "E1, unlatch"),
])
TIMING = ("Timing - draft Annex EE values as used in the V2 documents, and your flow",
          ["Item", "Value"], [
    ("CAN cycle", "100 ms (ID frames 584-587: 1000 ms)"),
    ("CAN timeout while charging", "1 s"),
    ("Compatibility handshake", "6 s"),
    ("Authentication", "60 s"),
    ("Latch confirmation", "5 s (TBC)"),
    ("Normal stop ramp", ">= 100 A/s"),
    ("Error stop ramp", ">= 200 A/s"),
    ("Emergency stop", "output off <= 30 ms"),
    ("Safe to unlatch", "I < 1 A and V <= 60 V"),
    ("End of charge (your flow)", "< 1 A at 60 V for 1 min"),
    ("Polling loop (your flow)", "50 ms"),
])


def _ln(x):
    if x.startswith("§"):
        return f'<font face="Liberation Mono" point-size="8" color="#1F4FD8">{escape(x[1:])}</font>'
    return escape(x)


def lab(t):  # graphviz HTML-safe label with line breaks
    return "<" + "<br/>".join(_ln(x) for x in t.split("\n")) + ">"


def _wrap(s, n=100):
    """Break long panel text at ' · ' or ', ' so the tables stay readable (DBC names are long)."""
    if len(s) <= n: return [s]
    out, cur = [], ""
    for part in s.replace(", ", ",\u0000").replace(" · ", " ·\u0000").split("\u0000"):
        if cur and len(cur) + len(part) + 1 > n: out.append(cur.rstrip()); cur = ""
        cur += part + " "
    return out + [cur.rstrip()]


def _cell(s, bold=False, bg=None, mono=False):
    v = '<br align="left"/>'.join(escape(x) for x in _wrap(s, 100 if mono else 60))
    if mono: v = f'<font face="Liberation Mono" point-size="8">{v}</font>'
    if bold: v = f"<b>{v}</b>"
    return f'<td align="left" valign="top"{(" bgcolor=" + chr(34) + bg + chr(34)) if bg else ""}>{v}</td>'


def panel_dot(pid, spec, mono_cols=()):
    title, head, rows = spec
    h = "".join(_cell(x, True, "#D9D9D9") for x in head)
    body = "".join("<tr>" + "".join(_cell(x, j == 0, "#FFFFFF" if r % 2 else "#F7F7F7", j in mono_cols) for j, x in enumerate(row)) + "</tr>"
                   for r, row in enumerate(rows))
    return (f' {pid} [shape=plaintext, fontsize=9, label=<<table border="1" color="#999999" cellborder="1" cellspacing="0" cellpadding="3">'
            f'<tr><td colspan="{len(head)}" align="left" bgcolor="#1F3864"><font color="white"><b>{escape(title)}</b></font></td></tr>'
            f'<tr>{h}</tr>{body}</table>>];')


def panel_html(spec):
    title, head, rows = spec
    h = "".join(f'<th style="background:#D9D9D9;text-align:left;padding:2px 4px;border:1px solid #999">{escape(x)}</th>' for x in head)
    body = "".join("<tr>" + "".join(f'<td style="padding:2px 4px;border:1px solid #BBB;vertical-align:top">{"<b>" if j == 0 else ""}{escape(x)}{"</b>" if j == 0 else ""}</td>'
                                    for j, x in enumerate(row)) + "</tr>" for row in rows)
    return (f'<div style="background:#1F3864;color:#fff;font-weight:bold;padding:3px 4px">{escape(title)}</div>'
            f'<table style="border-collapse:collapse;width:100%;font-size:9px">{"<tr>" + h + "</tr>"}{body}</table>')


def dot_src():
    L = ['digraph F {',
         ' graph [fontname="Liberation Sans", rankdir=TB, newrank=true, nodesep=0.45, ranksep=0.42, pad=0.4, bgcolor="white", splines=spline, '
         'labelloc=t, labeljust=l, label=<<font point-size="22" color="#1F3864"><b>V900 charging flow - 750 W, CAN-only detection, key-ON resume, with Draft IS 17017-31 V2 CAN mapping and fault management</b></font>'
         '<br align="left"/><font point-size="11" color="#595959">Your charging Flow.png, box by box, for V900 (no CP, no PP sense) · '
         'Δ = changed, ? = to confirm (see list) · Draft IS 17017-31 V2 Annex EE / FF</font><br align="left"/> >];',
         ' node [fontname="Liberation Sans", fontsize=10, penwidth=1.3];',
         ' edge [fontname="Liberation Sans", fontsize=9, arrowsize=0.7];']
    for i, kind, actor, text, tag in N:
        fc, ec = COL[actor]
        shape = {"box": "box", "dec": "diamond", "ell": "ellipse", "con": "ellipse"}[kind]
        t = text + (("\n[" + tag + "]") if tag else "")
        extra = ', style="filled", fixedsize=false, margin="0.02,0.02", fontsize=9' if kind == "dec" else (', style="filled,dashed", margin="0.04,0.02", fontsize=8.5, fontcolor="#2E8B2E"' if kind == "con" else ', style="filled", margin="0.18,0.08"')
        pen = (', color="#C00000", penwidth=2.2' if "Δ" in tag else (', color="#ED7D31", penwidth=2.2' if tag else f', color="{ec}"'))
        L.append(f' {i} [shape={shape}, fillcolor="{fc}"{pen}{extra}, label={lab(t)}];')
    for a, b, l, st in E:
        c, s, w = EST[st]
        cons = ", constraint=false" if st == "b" else ""
        L.append(f' {a} -> {b} [color="{c}", fontcolor="{c}", style={s}, penwidth={w}{cons}' + (f', label={lab(" " + l + " ")}' if l else "") + '];')
    for a, b in SAME:
        L.append(f' {{rank=same; {a}; {b}}}')
    L.append('}')
    return "\n".join(L)


def panels_src():
    L = ['digraph P {', ' graph [fontname="Liberation Sans", rankdir=TB, nodesep=0.3, ranksep=0.35, pad=0.2, bgcolor="white"];',
         ' node [fontname="Liberation Sans", fontsize=9.5];']
    leg = "".join(f'<tr><td align="left" valign="top"><font color="#C00000"><b>{k}</b></font></td><td align="left">{escape(v)}</td></tr>' for k, v in CHANGES)
    opn = "".join(f'<tr><td align="left" valign="top"><font color="#ED7D31"><b>{k}</b></font></td><td align="left">{escape(v)}</td></tr>' for k, v in CHECKS)
    sw = "".join(f'<td bgcolor="{COL[k][0]}" border="1" color="{COL[k][1]}">&nbsp;{t}&nbsp;</td>' for k, t in
                 (("USER", "User / physical"), ("EV", "2W EV (vehicle / BMS)"), ("IOT", "IoT controller"), ("EVSE", "EVSE (750 W charger)"), ("ERR", "Error / stop")))
    L.append(' LEG [shape=plaintext, fontsize=9.5, label=<<table border="1" color="#999999" cellborder="0" cellspacing="3" cellpadding="3">'
             f'<tr><td colspan="2" align="left"><b>Swimlanes / entities</b></td></tr><tr><td colspan="2"><table border="0" cellspacing="3"><tr>{sw}</tr></table></td></tr>'
             f'<tr><td colspan="2" align="left"><b>Changed from your flow</b> (red border). Everything else is as in your flow.</td></tr>{leg}'
             f'<tr><td colspan="2" align="left"><b>To confirm</b> (orange border, not changed)</td></tr>{opn}</table>>];')
    L.append(panel_dot("FRAMES", FRAMES, (2,)))
    L.append(panel_dot("TIMINGP", TIMING))
    L.append(panel_dot("FAULTS", FAULTS))
    L.append(' LEG -> FRAMES -> FAULTS -> TIMINGP [style=invis];')
    L.append('}')
    return "\n".join(L)


src = dot_src(); psrc = panels_src()
open(os.path.join(OUT, "V900_Charging_Flow.dot"), "w", encoding="utf-8").write(src + "\n// ---- panels\n" + psrc)
import tempfile
from PIL import Image
with tempfile.TemporaryDirectory() as td:
    fa, fb = os.path.join(td, "a.png"), os.path.join(td, "b.png")
    subprocess.run(["dot", "-Tpng", "-Gdpi=110", "-o", fa], input=src.encode(), check=True)
    subprocess.run(["dot", "-Tpng", "-Gdpi=110", "-o", fb], input=psrc.encode(), check=True)
    A, B = Image.open(fa).convert("RGB"), Image.open(fb).convert("RGB")
    top = 110   # leave the flow title visible above the panel column
    W_ = A.width + B.width + 40; H_ = max(A.height, B.height + top)
    C = Image.new("RGB", (W_, H_), "white"); C.paste(A, (0, 0)); C.paste(B, (A.width + 20, top))
    C.save(os.path.join(OUT, "V900_Charging_Flow.png"))
js = json.loads(subprocess.run(["dot", "-Tjson"], input=src.encode(), capture_output=True, check=True).stdout)
pjs = json.loads(subprocess.run(["dot", "-Tjson"], input=psrc.encode(), capture_output=True, check=True).stdout)
FW = float(js["bb"].split(",")[2]); PH = float(pjs["bb"].split(",")[3])

# ------------------------------------------------------------------ draw.io export
H = float(js["bb"].split(",")[3])
gid = {}
cells = []
STY = {"box": "rounded=0;whiteSpace=wrap;html=1;", "dec": "rhombus;whiteSpace=wrap;html=1;", "ell": "ellipse;whiteSpace=wrap;html=1;", "con": "ellipse;whiteSpace=wrap;html=1;dashed=1;fontColor=#2E8B2E;fontStyle=1;"}
meta = {i: (kind, actor, text, tag) for i, kind, actor, text, tag in N}
for o in js["objects"]:
    nm = o["name"]; gid[o["_gvid"]] = nm
    if nm not in meta: continue
    kind, actor, text, tag = meta[nm]
    x, y = map(float, o["pos"].split(",")); w = float(o["width"]) * 72; h = float(o["height"]) * 72
    fc, ec = COL[actor]
    tc = "#C00000" if "Δ" in tag else "#ED7D31"
    stroke = f"strokeColor={tc};strokeWidth=2;" if tag else f"strokeColor={ec};"
    val = "<br>".join((f'<font face="Courier New" color="#1F4FD8" style="font-size:8px">{escape(x[1:])}</font>' if x.startswith("§") else escape(x))
                      for x in text.split("\n")) + (f'<br><font color="{tc}"><b>[{escape(tag)}]</b></font>' if tag else "")
    fs = 9 if kind == "dec" else 10
    cells.append(f'<mxCell id="{nm}" value="{attr(val)}" style="{STY[kind]}fillColor={fc};{stroke}fontSize={fs};fontFamily=Helvetica;" vertex="1" parent="1">'
                 f'<mxGeometry x="{x - w / 2:.0f}" y="{H - y - h / 2:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
# legend as a text block
leg_html = "<b>Changed from your flow</b> (red border). Everything else is as in your flow.<br>" + "<br>".join(f'<font color="#C00000"><b>{k}</b></font> {escape(v)}' for k, v in CHANGES) \
           + "<br><br><b>To confirm</b> (orange border, not changed)<br>" + "<br>".join(f'<font color="#ED7D31"><b>{k}</b></font> {escape(v)}' for k, v in CHECKS)
lo = next(o for o in pjs["objects"] if o["name"] == "LEG"); lx, ly = map(float, lo["pos"].split(",")); lw = float(lo["width"]) * 72; lh = float(lo["height"]) * 72
lx += FW + 40; ly = H - (PH - ly) - 0   # map panel-graph y to flow page coordinates (top aligned)
cells.append(f'<mxCell id="LEG" value="{attr(leg_html)}" style="text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=10;strokeColor=#999999;fillColor=#FFFFFF;spacing=6;" vertex="1" parent="1">'
             f'<mxGeometry x="{lx - lw / 2:.0f}" y="{H - ly - lh / 2:.0f}" width="{lw:.0f}" height="{lh:.0f}" as="geometry"/></mxCell>')
cells.append('<mxCell id="TITLE" value="&lt;b&gt;V900 charging flow - 750 W, CAN-only detection, key-ON resume, with Draft IS 17017-31 V2 CAN mapping and fault management&lt;/b&gt;" style="text;html=1;fontSize=20;fontColor=#1F3864;" vertex="1" parent="1">'
             '<mxGeometry x="20" y="-60" width="900" height="34" as="geometry"/></mxCell>')
for pid, spec in (("FRAMES", FRAMES), ("TIMINGP", TIMING), ("FAULTS", FAULTS)):
    po = next(o for o in pjs["objects"] if o["name"] == pid); px_, py_ = map(float, po["pos"].split(",")); pw = float(po["width"]) * 72; ph = float(po["height"]) * 72
    px_ += FW + 40; py_ = H - (PH - py_)
    cells.append(f'<mxCell id="{pid}" value="{attr(panel_html(spec))}" style="text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=9;strokeColor=#999999;fillColor=#FFFFFF;spacing=2;overflow=fill;" vertex="1" parent="1">'
                 f'<mxGeometry x="{px_ - pw / 2:.0f}" y="{H - py_ - ph / 2:.0f}" width="{pw:.0f}" height="{ph:.0f}" as="geometry"/></mxCell>')
for k, ed in enumerate(js.get("edges", [])):
    a, b = gid[ed["tail"]], gid[ed["head"]]
    if {"LEG", "FRAMES", "TIMINGP", "FAULTS"} & {a, b}: continue
    l = next((x[2] for x in E if x[0] == a and x[1] == b), "")
    st = next((x[3] for x in E if x[0] == a and x[1] == b), "n")
    c, s, w = EST[st]
    pts = []
    for op in ed.get("_draw_", []):
        if op["op"] == "b": pts = op["points"]
    way = "".join(f'<mxPoint x="{p[0]:.0f}" y="{H - p[1]:.0f}"/>' for p in pts[3:-3:3]) if len(pts) > 6 else ""
    style = f"endArrow=block;endFill=1;html=1;curved=1;strokeColor={c};fontColor={c};strokeWidth={w};" + ("dashed=1;" if s == "dashed" else "") + "fontSize=9;labelBackgroundColor=#FFFFFF;"
    cells.append(f'<mxCell id="e{k}" value="{attr(l)}" style="{style}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry">'
                 + (f'<Array as="points">{way}</Array>' if way else "") + '</mxGeometry></mxCell>')
doc = ('<mxfile host="app.diagrams.net"><diagram name="V900 charging flow" id="v900flow"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')
open(os.path.join(OUT, "V900_Charging_Flow.drawio"), "w", encoding="utf-8").write(doc)
print("ok", len(N), "nodes", len(E), "edges")
