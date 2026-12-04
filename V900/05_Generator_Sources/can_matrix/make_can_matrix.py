# -*- coding: utf-8 -*-
"""V900 CAN matrix SE-CAN-V900-001 Rev B (Dec 2026).

Built from the V900 protocol DBC (LECCS_IS17017-31_V2_V900.dbc, message and signal names as in the LECCS repo DBC
IS_17017_31_Updated.dbc) plus the agreed V900 design: 750 W, the charger transmits first, CAN-only detection (no CP,
no PP sense), key-ON pause and resume, connector kept latched after a full charge until key ON.

Usage: python make_can_matrix.py [DBC] [OUT.xlsx]
"""
import ast, os, sys, datetime
import cantools
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.properties import PageSetupProperties

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_V900 = os.path.normpath(os.path.join(HERE, "../.."))
DBC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO_V900, "04_CAN/LECCS_IS17017-31_V2_V900.dbc")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO_V900, "04_CAN/V900_CAN_Matrix_SE-CAN-V900-001_RevB.xlsx")
FLOW = os.path.join(REPO_V900, "05_Generator_Sources/figs/flow_v900.py")       # fault table (F1-F23)
NAMES = os.path.join(REPO_V900, "05_Generator_Sources/can")                      # leccs_names.py
for cand in (FLOW, "/home/claude/t7d/v900/flow/flow_v900.py"):
    if os.path.exists(cand): FLOW = cand; break
for cand in (NAMES, "/home/claude/t7d/v900/can"):
    if os.path.exists(os.path.join(cand, "leccs_names.py")): NAMES = cand; break
sys.path.insert(0, NAMES)
import leccs_names as LN

db = cantools.database.load_file(DBC)
MSGS = sorted(db.messages, key=lambda m: m.frame_id)
assert len(MSGS) == 22   # Bus-sheet formulas use Messages rows 5-26
NODE = {"EV": "BMS (scooter)", "EVSE": "Charger (EVSE)"}
SHORT = {"EV": "BMS", "EVSE": "Charger"}
DOC, REV, DATE = "SE-CAN-V900-001", "B", "04-Dec-2026"

# ----------------------------------------------------------------------------------------------- V900 design notes
NOT_SENT = {0x504: "No: AC only, not expected from the scooter", 0x50B: "No: AC only, never sent by V900 (DC only)"}
MSG_V900 = {
    0x500: ("PP-Detect of the scooter (plug-in); again after key OFF", "unplug, or key ON (pause)"),
    0x501: ("as 500H", "as 500H"), 0x502: ("as 500H", "as 500H"), 0x503: ("as 500H", "as 500H"), 0x505: ("as 500H", "as 500H"),
    0x580: ("as 500H", "as 500H"), 0x581: ("as 500H", "as 500H"), 0x582: ("as 500H", "as 500H"), 0x583: ("as 500H", "as 500H"),
    0x588: ("as 500H", "authentication success (again after key OFF until the VIN is checked)"),
    0x589: ("as 588H", "as 588H"), 0x58A: ("as 588H", "as 588H"),
    0x508: ("charger power ON (the charger transmits first)", "power OFF only"), 0x509: ("as 508H", "as 508H"),
    0x50A: ("as 508H", "as 508H"), 0x510: ("as 508H", "as 508H"),
    0x584: ("charger power ON, every 1 s", "power OFF only"), 0x585: ("as 584H", "as 584H"), 0x586: ("as 584H", "as 584H"), 0x587: ("as 584H", "as 584H"),
}
EVF = "EV fault flag. 1 -> charger fault F13: error ramp >= 200 A/s, state E3."
N = {  # (frame id, signal) -> (used in V900, V900 use / value)
    (0x500, "energy_transfer_system_error"): ("Yes", EVF), (0x500, "battery_overvoltage"): ("Yes", EVF),
    (0x500, "battery_undervoltage"): ("Yes", EVF), (0x500, "battery_current_deviation_error"): ("Yes", EVF),
    (0x500, "high_battery_temperature"): ("Yes", EVF), (0x500, "battery_voltage_deviation_error"): ("Yes", EVF),
    (0x500, "ev_charging_enabled"): ("Yes", "Permission (B4). The charger starts D1 only when this is 1 and charging_system_error = 0. 1 -> 0 while charging ends the session (D4). "
                                           "V900 proposal: wait up to 60 s after latch (TBC), then request unlock and go to B1."),
    (0x500, "ev_charging_position"): ("Yes", "Must be 0. 1 -> the charger does not start and keeps waiting (F20)."),
    (0x500, "ev_charging_stop_control"): ("Yes", "1 = scooter stop: key ON (ramp 200 A/s, pause) or end of charge / BMS stop (ramp >= 100 A/s, D4). Stays 1 until key ON after a full charge."),
    (0x500, "wait_request_to_delay_energy_transfer"): ("No (V1, sent as 0)", "V1 signal of the original LECCS DBC; not in V2. Ignored. Option: hold the B4 permission timer while 1."),
    (0x500, "digital_communication_toggle"): ("Optional", "Scooter may set 1 before it stops CAN (key-ON pause). The charger does not rely on it."),
    (0x500, "requested_dc_output_current"): ("Yes", "Current request (CC / CV). Output <= min(request, available_dc_output_current, 750 W / V). 0 in D1 and D2; -> 0 on stop."),
    (0x500, "dc_output_voltage_target_parameter"): ("Yes", "CV target. Error shutdown if the output exceeds it by 1 % for 1 s (draft 6.4.9)."),
    (0x500, "dc_output_voltage_limit_parameter"): ("Yes", "Compatibility: must be <= rated_dc_output_voltage (120 V). Echoed in confirmed_dc_output_voltage_limit. "
                                                          "Emergency shutdown if exceeded by 1.5 V or 2 % for 2 s (draft 6.4.9)."),
    (0x501, "control_protocol_number"): ("Yes", "Compatibility: must be 1 (Version_2)."),
    (0x501, "battery_soc"): ("Yes", "Display / app. 100 % with ev_charging_stop_control = 1 = end of charge."),
    (0x501, "maximum_charging_time"): ("Info", "Display only."), (0x501, "estimated_charging_time"): ("Info", "Display / app."),
    (0x502, "ev_voltage_control_option"): ("Yes", "1 = scooter asks for CV control -> charger answers with 510H se_voltage_control_option = 1."),
    (0x503, "requested_charging_mode"): ("Yes", "Compatibility: must be 1 (DC_Charging). 0 -> ev_incompatibility = 1."),
    (0x503, "ev_connector_latch_status"): ("Yes", "B3: must become 1 within 5 s of authentication success, else charging_system_error and B1 (F17). "
                                                  "0 while charging -> emergency stop <= 30 ms (F22). The scooter drives the latch; it unlatches on key ON after a full charge."),
    (0x503, "ev_charging_error"): ("Yes", EVF), (0x503, "ac_voltage_error"): ("Yes", "AC-side EV error; treated as EV fault F13."),
    (0x503, "ev_on_board_charger_error"): ("Yes", "On-board charger error; treated as EV fault F13."),
    (0x505, "battery_voltage"): ("Yes", "D2: the charger matches its output to this before switching on (tolerance TBC). Plausibility against dc_output_voltage."),
    (0x505, "battery_current"): ("Yes", "Plausibility against dc_output_current."),
    (0x580, "ev_id_low"): ("Info", "EV ID, ASCII (logging)."), (0x581, "ev_id_high"): ("Info", "EV ID, ASCII (logging)."),
    (0x582, "ev_protocol_id_low"): ("Info", "EV protocol ID, ASCII."), (0x583, "ev_protocol_id_high"): ("Info", "EV protocol ID, ASCII."),
    (0x588, "ev_vin_wmi"): ("Yes", "Authentication: VIN in the paired list, or app approval. Same VIN after key OFF -> resume without re-authentication."),
    (0x589, "ev_vin_vds"): ("Yes", "As ev_vin_wmi."), (0x58A, "ev_vin_vis"): ("Yes", "As ev_vin_wmi."),
    (0x508, "charging_system_error"): ("Yes", "Charger-side fault (F6-F9, F12-F19, F21-F22), handshake timeout (E305) and latch timeout. Stays 1 until restart after a failed safety check."),
    (0x508, "ev_supply_equipment_malfunction"): ("Yes", "Supply-side fault: AC over / under-voltage, AC over-current, earth fault, over-temperature, rectifier overload."),
    (0x508, "ev_incompatibility"): ("Yes", "1 from power ON (initial value); 0 when the compatibility check passes; 1 again in idle."),
    (0x508, "wait_for_authentication"): ("Yes", "Always 1: V900 authenticates every scooter."),
    (0x508, "ev_authentication_status"): ("Yes", "0 Pending (idle) -> 3 In_Progress (after compatibility) -> 2 Success, or 1 Failed after 60 s. Stays 2 through a key-ON pause."),
    (0x508, "ev_supply_equipment_stop_control"): ("Yes", "1 = charger stop: app stop (I601), fault, or answer to a scooter stop. Back to 0 at E1 and after the pause."),
    (0x508, "ev_supply_equipment_status"): ("Yes", "1 only while the output is on (D3). 0 when the output is off."),
    (0x508, "ev_supply_equipment_ready"): ("Yes", "1 from D2 (after the D1 safety check) until the output is off."),
    (0x508, "waiting_state_before_charging_start"): ("No (V1, sent as 0)", "V1 signal of the original LECCS DBC; not in V2. Sent as 0. The V2 happy-flow PCAN trace shows a charger setting it in standby."),
    (0x508, "evse_charging_disable"): ("Yes", "1 from power ON; 0 at D2; 1 again at E1 and in the key-ON pause."),
    (0x508, "digital_communication_toggle"): ("No (sent as 0)", "Not used by V900."),
    (0x508, "request_to_unlock_latch"): ("Yes", "0 in every normal flow: after a full charge the connector stays latched until key ON. 1 only after the B4 permission timeout (TBC)."),
    (0x508, "rated_dc_output_voltage"): ("Yes", "120.0 V (constant)."),
    (0x508, "available_dc_output_current"): ("Yes", "20.0 A in idle; from compatibility min(20 A, 750 W / battery voltage). Reduced on derating, at most once per 20 s (draft EE.5)."),
    (0x508, "confirmed_dc_output_voltage_limit"): ("Yes", "Not_Available (0xFFFF) in idle; echo of dc_output_voltage_limit_parameter after compatibility."),
    (0x509, "control_protocol_number"): ("Yes", "1 (Version_2)."),
    (0x509, "available_dc_output_power"): ("Yes", "15 = 750 W (50 W/bit). The DBC comment still says 18 = 900 W (to be corrected in the DBC Rev C)."),
    (0x509, "dc_output_voltage"): ("Yes", "Measured output voltage (from the DC-DC module, TBC-28). 58.4 V during the D1 test."),
    (0x509, "dc_output_current"): ("Yes", "Measured output current."),
    (0x509, "remaining_charging_time"): ("Yes", "Minutes while charging; 0xFFFF (Not_Available) otherwise."),
    (0x510, "se_voltage_control_option"): ("Yes", "Answer to 502H ev_voltage_control_option (1 = CV control enabled)."),
    (0x50A, "ac_charging_capability"): ("Yes", "0: no AC charging."), (0x50A, "dc_charging_capability"): ("Yes", "1: DC charging."),
    (0x50A, "safe_to_unlatch_connector"): ("Yes", "1 in idle and up to D1; 0 from D2; 1 again when I < 1 A and the output is <= 60 V (level TBC). Does not unlock anything by itself."),
    (0x50A, "charging_mode"): ("Yes", "0 = DC."),
    (0x50A, "rectifier_overload_alarm"): ("Yes", "F10."), (0x50A, "dc_over_current"): ("Yes", "F8."), (0x50A, "dc_over_voltage"): ("Yes", "F6, F7."),
    (0x50A, "dc_under_voltage"): ("Yes", "F9."), (0x50A, "over_temperature"): ("Yes", "F11."), (0x50A, "can_comm_fail"): ("Yes", "F12."),
    (0x50A, "short_circuit_detected"): ("Yes", "F18 (D1 test failed 3 times)."), (0x50A, "mcb_error"): ("Yes", "F4 (if still powered)."),
    (0x50A, "ac_over_current"): ("Yes", "F3."), (0x50A, "ac_over_voltage"): ("Yes", "F1."), (0x50A, "ac_under_voltage"): ("Yes", "F2."),
    (0x50A, "earth_fault"): ("Yes", "F5 (PE check TBC-29)."),
    (0x584, "evse_id_low"): ("Info", "Charger ID, ASCII."), (0x585, "evse_id_high"): ("Info", "Charger ID, ASCII."),
    (0x586, "evse_protocol_id_low"): ("Info", "Charger protocol ID, ASCII."), (0x587, "evse_protocol_id_high"): ("Info", "Charger protocol ID, ASCII."),
}
for fid in (0x504, 0x50B):
    for s in db.get_message_by_frame_id(fid).signals: N[(fid, s.name)] = ("No (AC only)", "AC only; frame not used by V900.")

# ----------------------------------------------------------------------------------------------- styles
AR = "Arial"
F_T = Font(name=AR, size=14, bold=True, color="1F3864"); F_H = Font(name=AR, size=10, bold=True, color="FFFFFF")
F_B = Font(name=AR, size=10); F_BB = Font(name=AR, size=10, bold=True); F_N = Font(name=AR, size=9, italic=True, color="595959")
F_M = Font(name="Consolas", size=10)
FILL_H = PatternFill("solid", fgColor="1F3864")
FILL_EV = PatternFill("solid", fgColor="DDEBF7"); FILL_SE = PatternFill("solid", fgColor="E2EFDA")
FILL_NO = PatternFill("solid", fgColor="EDEDED"); FILL_V1 = PatternFill("solid", fgColor="FFF2CC"); FILL_SEC = PatternFill("solid", fgColor="D9E1F2")
THIN = Side(style="thin", color="BFBFBF"); BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top"); CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)

wb = Workbook()
def sheet(name, title, note=None):
    ws = wb.create_sheet(name); ws["A1"] = title; ws["A1"].font = F_T
    if note: ws["A2"] = note; ws["A2"].font = F_N
    ws.sheet_view.showGridLines = False
    return ws
def header(ws, r, cols, widths=None):
    for j, c in enumerate(cols, 1):
        x = ws.cell(r, j, c); x.font = F_H; x.fill = FILL_H; x.alignment = CEN; x.border = BOX
    if widths:
        for j, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(j)].width = w
def row(ws, r, vals, fill=None, fonts=None, align=WRAP):
    for j, v in enumerate(vals, 1):
        x = ws.cell(r, j, v); x.font = (fonts or {}).get(j, F_B); x.alignment = align; x.border = BOX
        if fill: x.fill = fill
def table(ws, ref, name):
    t = Table(displayName=name, ref=ref); t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False); ws.add_table(t)
H = lambda fid: f"{fid:03X}H"
def raw_init(s):
    v = getattr(s, "raw_initial", None)
    if v is None: v = s.initial if isinstance(s.initial, (int, float)) else 0
    return int(v) if float(v).is_integer() else v
def vtab(s):
    return "; ".join(f"{int(k)} = {v}" for k, v in s.choices.items()) if s.choices else ""
def phys(s, raw):
    if s.choices and raw in s.choices: return str(s.choices[raw])
    v = raw * s.scale + s.offset; return (f"{v:g}" + (f" {s.unit}" if s.unit else ""))
fill_of = lambda m: FILL_NO if m.frame_id in NOT_SENT else (FILL_EV if "EV" in m.senders else FILL_SE)

# ----------------------------------------------------------------------------------------------- Cover
ws = wb.active; ws.title = "Cover"; ws.sheet_view.showGridLines = False
ws["A1"] = "V900 CAN communication matrix - LECCS V2 (Draft IS 17017-31 Version 2, Annex FF)"; ws["A1"].font = F_T
info = [("Document", f"{DOC}  Rev {REV}"), ("Date", DATE), ("Classification", "Public"),
        ("Product", "V900 home charger for LECCS scooters, 750 W DC (Type 7 connector)"),
        ("Protocol basis", "Draft IS 17017-31 Version 2: Annex EE (DC charging sequence), Annex FF (CAN frames, Tables FF.2 / FF.3), from github.com/chargeforbharat/LECCS"),
        ("Database", f"{os.path.basename(DBC)} (version {db.version or '-'}): {len(MSGS)} frames, {sum(len(m.signals) for m in MSGS)} signals"),
        ("Names", "Message and signal names as in the LECCS repo DBC IS_17017_31_Updated.dbc. digital_communication_toggle (500H, 508H) and "
                  "control_protocol_number (501H, 509H) are used in two messages: always name the message with them."),
        ("Design baseline", "750 W (available_dc_output_power = 15). The charger transmits first (508H-510H from power ON). No CP and no PP sense: "
                            "the charger detects the scooter on its first 500H. Key ON pauses the session; key OFF with the same VIN resumes without "
                            "re-authentication. After a full charge the connector stays latched until key ON."),
        ("Nodes", "BMS (scooter) = DBC node EV. Charger = DBC node EVSE. Two nodes on one 500 kbit/s bus, 120 ohm at each end.")]
for i, (k, v) in enumerate(info, 3):
    ws.cell(i, 1, k).font = F_BB; ws.cell(i, 2, v).font = F_B; ws.cell(i, 2).alignment = WRAP
r = 3 + len(info) + 1
ws.cell(r, 1, "Sheets").font = F_BB; r += 1
SHEETS = [("Bus", "Bus parameters and bus load (formulas)"), ("Messages", "Frames: ID, sender, cycle, when sent in V900"),
          ("Signals", "All signals: position, scaling, range, start value, value table, DBC comment, V900 use"),
          ("Signal_Node", "Signals against nodes (Tx / Rx), in your signal-list layout"), ("Byte_Layout", "Bit map of every frame"),
          ("Value_Tables", "Value names of every enumerated signal"), ("State_Values", "Every state: entry and exit, time limits, outputs, frames, signal values; failure paths"),
          ("Timing", "Cycle times, timeouts and ramp rates"), ("Faults", "Fault management: faults F1-F23 and the CAN flags they set"),
          ("Name_Mapping", "Earlier names -> LECCS names"), ("Open_Items", "Points to confirm")]
for k, v in SHEETS:
    c = ws.cell(r, 1, k); c.font = Font(name=AR, size=10, color="0563C1", underline="single"); c.hyperlink = f"#'{k}'!A1"
    ws.cell(r, 2, v).font = F_B; r += 1
r += 1; ws.cell(r, 1, "Legend").font = F_BB; r += 1
for fill, txt in ((FILL_EV, "Sent by the BMS (scooter)"), (FILL_SE, "Sent by the charger"), (FILL_NO, "AC only: not used by V900"),
                  (FILL_V1, "V1 signal kept from the original LECCS DBC (sent as 0)")):
    ws.cell(r, 1).fill = fill; ws.cell(r, 1).border = BOX; ws.cell(r, 2, txt).font = F_B; r += 1
r += 1; ws.cell(r, 1, "Revision").font = F_BB; r += 1
header(ws, r, ["Rev", "Change"]); r += 1
for rv, ch in (("A", "CAN matrix of the V900 CANoe package (Rev B model: 900 W, charger silent until the first EV frame)."),
               ("B", "LECCS repo DBC names; V1 signals at byte 1 bit 4 of 500H and 508H; one text signal per ID / VIN frame; current V900 design "
                     "(750 W, charger transmits first, key-ON pause and resume, latched until key ON); state values, timing, faults and open items added.")):
    row(ws, r, [rv, ch]); r += 1
ws.column_dimensions["A"].width = 18; ws.column_dimensions["B"].width = 130

# ----------------------------------------------------------------------------------------------- Bus
ws = sheet("Bus", "1. Bus parameters and bus load", "Blue values are inputs. Bus load is calculated from the Messages sheet (worst-case bit stuffing).")
header(ws, 4, ["Parameter", "Value", "Unit / note"], [34, 18, 90])
BUS = [("Bit rate", 500000, "bit/s"), ("Frame format", "Classical CAN 2.0A", "11-bit identifiers, data frames only"),
       ("Byte order", "Intel (little-endian)", "all multi-byte signals"), ("Value type", "Unsigned", "all signals"),
       ("Data length", 8, "bytes, every frame (unused bytes = 0x00)"), ("Termination", "120 ohm at each end", "charger and scooter"),
       ("Sample point", "87.5 %", "recommended (CiA 301); not set by the draft"),
       ("Nodes", "BMS (scooter), Charger", "DBC nodes EV and EVSE")]
for i, (k, v, u) in enumerate(BUS, 5):
    row(ws, i, [k, v, u]);
ws["B5"].font = Font(name=AR, size=10, color="0000FF"); ws["B5"].number_format = "#,##0"
r = 5 + len(BUS) + 1
row(ws, r, ["Bus load, all V900 frames (worst case)", "=SUM(Messages!N5:N26)", "VIN frames counted although they stop after authentication"], fonts={1: F_BB})
ws.cell(r, 2).number_format = "0.0%"; BL = r
row(ws, r + 1, ["Frames per second (V900)", '=SUMPRODUCT((Messages!J5:J26="Yes")*1000/Messages!H5:H26)', "frames/s"])
ws.cell(r + 1, 2).number_format = "0"
row(ws, r + 2, ["Worst-case frame length (8 data bytes)", "=Messages!M5", "bits incl. stuff bits and 3-bit interframe space"])

# ----------------------------------------------------------------------------------------------- Messages
ws = sheet("Messages", "2. Messages", "Cycle times from Tables FF.2 / FF.3. 'When sent' and 'Stops' follow the V900 design. Columns K-N are formulas.")
cols = ["ID", "ID (dec)", "Message name", "Content", "Sender", "Receiver", "DLC", "Cycle (ms)", "Send type", "Sent by V900", "When sent (V900)",
        "Stops", "Frame bits (worst case)", "Bus load"]
header(ws, 4, cols, [8, 9, 21, 56, 16, 16, 6, 10, 10, 30, 40, 40, 12, 10])
for i, m in enumerate(MSGS, 5):
    snd = m.senders[0]; rcv = "EVSE" if snd == "EV" else "EV"
    sent = NOT_SENT.get(m.frame_id, "Yes"); st = MSG_V900.get(m.frame_id, ("-", "-"))
    content = (m.comment or "").split(". ")[0].replace(" (Table FF.2", " (FF.2").replace(" (Table FF.3", " (FF.3")
    row(ws, i, [H(m.frame_id), m.frame_id, m.name, content, NODE[snd], NODE[rcv], m.length, m.cycle_time, m.send_type or "Cyclic", sent, st[0], st[1],
                f"=47+8*G{i}+INT((34+8*G{i}-1)/4)", f'=IF(J{i}="Yes",M{i}*1000/H{i}/Bus!$B$5,0)'], fill=fill_of(m), fonts={1: F_M, 3: F_M})
    ws.cell(i, 14).number_format = "0.00%"
n_last = 4 + len(MSGS)
row(ws, n_last + 1, ["Total", "", "", "", "", "", "", "", "", f'=COUNTIF(J5:J{n_last},"Yes")&" frames"', "", "", "", f"=SUM(N5:N{n_last})"], fonts={1: F_BB, 14: F_BB})
ws.cell(n_last + 1, 14).number_format = "0.00%"
ws.freeze_panes = "D5"; ws.auto_filter.ref = f"A4:N{n_last}"

# ----------------------------------------------------------------------------------------------- Signals
ws = sheet("Signals", "3. Signals (Intel byte order, unsigned)", "Start bit = DBC start bit (Intel). Byte.bit = byte number and bit within the byte (bit 0 = LSB). "
           "Start value is the raw value. Description = DBC comment (from Tables FF.2 / FF.3).")
cols = ["ID", "Message", "Sender", "Receiver", "Signal name", "Byte.bit", "Start bit", "Length (bit)", "Factor", "Offset", "Min", "Max", "Unit",
        "Start value (raw)", "Start value", "Value table", "Description (DBC comment)", "Used by V900", "V900 use / value"]
header(ws, 4, cols, [7, 18, 9, 9, 36, 9, 8, 8, 7, 7, 7, 12, 6, 10, 16, 40, 70, 16, 70])
r = 5
for m in MSGS:
    snd = m.senders[0]; rcv = "EVSE" if snd == "EV" else "EV"
    for s in sorted(m.signals, key=lambda s: s.start):
        used, note = N.get((m.frame_id, s.name), ("?", ""))
        b0, bi = divmod(s.start, 8)
        pos = f"B{b0}.{bi}" if s.length < 8 else (f"B{b0}" if s.length == 8 else f"B{b0}-B{b0 + s.length // 8 - 1}")
        ri = raw_init(s)
        fill = FILL_V1 if used.startswith("No (V1") else (FILL_NO if used.startswith("No (AC") else None)
        mx = s.maximum if s.maximum is not None else ((1 << s.length) - 1) * s.scale
        row(ws, r, [H(m.frame_id), m.name, SHORT[snd], SHORT[rcv], s.name, pos, s.start, s.length, s.scale, s.offset,
                    s.minimum if s.minimum is not None else 0, mx if s.length < 64 else str(int(mx)), s.unit or "", ri, phys(s, ri) if s.length <= 16 else "0 (empty)",
                    vtab(s), s.comment or "", used, note], fill=fill, fonts={1: F_M, 2: F_M, 5: F_M})
        r += 1
S_LAST = r - 1
ws.freeze_panes = "F5"; ws.auto_filter.ref = f"A4:S{S_LAST}"
missing = [ws.cell(i, 5).value for i in range(5, r) if ws.cell(i, 18).value == "?"]
assert not missing, missing

# ----------------------------------------------------------------------------------------------- Signal_Node (user's layout)
ws = sheet("Signal_Node", "4. Signals / node matrix", "Tx = node sends the signal, Rx = node receives and uses it. Same layout as your signal list (Signals/Node, BMS ...).")
header(ws, 4, ["Signals/Node", "BMS", "Charger", "ID", "Message"], [40, 10, 10, 8, 22])
r = 5
for m in MSGS:
    snd = m.senders[0]
    for s in sorted(m.signals, key=lambda s: s.start):
        used = N[(m.frame_id, s.name)][0]
        rx = "-" if used.startswith("No") else "Rx"
        vals = [s.name, "Tx" if snd == "EV" else rx, "Tx" if snd == "EVSE" else rx, H(m.frame_id), m.name]
        row(ws, r, vals, fill=FILL_V1 if "V1" in used else (FILL_NO if "AC" in used else None), fonts={1: F_M, 5: F_M})
        for j in (2, 3, 4): ws.cell(r, j).alignment = CEN
        r += 1
ws.freeze_panes = "B5"; ws.auto_filter.ref = f"A4:E{r - 1}"

# ----------------------------------------------------------------------------------------------- Byte_Layout
ws = sheet("Byte_Layout", "5. Byte layout of every frame", "Rows = data bytes 0-7, columns = bits 7 (MSB) to 0 (LSB). 16-bit values: low byte first (Intel). Empty = reserved (send 0).")
for j, w in enumerate([10] + [17] * 8, 1): ws.column_dimensions[get_column_letter(j)].width = w
r = 4
for m in MSGS:
    snd = m.senders[0]
    c = ws.cell(r, 1, f"{H(m.frame_id)}  {m.name}  ({NODE[snd]} -> {NODE['EVSE' if snd == 'EV' else 'EV']}, {m.cycle_time} ms)"); c.font = F_BB
    r += 1
    header(ws, r, ["Byte"] + [f"bit {b}" for b in range(7, -1, -1)]); r += 1
    grid = {}
    for s in m.signals:
        nb = max(1, s.length // 8)
        for k in range(s.length):
            bit = s.start + k; by, bi = divmod(bit, 8)
            part = "" if s.length <= 8 else (f" [{['LSB', 'MSB'][by - s.start // 8]}]" if s.length == 16 else f" [char {by - s.start // 8 + 1}]")
            grid[(by, bi)] = (s.name + part, s.name)
    for by in range(8):
        ws.cell(r + by, 1, f"Byte {by}").font = F_BB; ws.cell(r + by, 1).border = BOX; ws.cell(r + by, 1).alignment = CEN
        bi = 7
        while bi >= 0:
            lab = grid.get((by, bi)); j0 = 2 + (7 - bi); span = 1
            while lab and bi - span >= 0 and grid.get((by, bi - span)) == lab: span += 1
            cell = ws.cell(r + by, j0, lab[0] if lab else "")
            used = N.get((m.frame_id, lab[1]), ("",))[0] if lab else ""
            cell.fill = (FILL_V1 if "V1" in used else FILL_NO if (not lab or "AC" in used) else (FILL_EV if snd == "EV" else FILL_SE))
            cell.font = Font(name="Consolas", size=8); cell.alignment = CEN
            for jj in range(j0, j0 + span): ws.cell(r + by, jj).border = BOX
            if span > 1: ws.merge_cells(start_row=r + by, start_column=j0, end_row=r + by, end_column=j0 + span - 1)
            bi -= span
        ws.row_dimensions[r + by].height = 24
    r += 9

# ----------------------------------------------------------------------------------------------- Value_Tables
ws = sheet("Value_Tables", "6. Value tables", "Value names from the DBC (VAL_). Raw value on the bus.")
header(ws, 4, ["ID", "Message", "Signal name", "Raw value", "Value name"], [7, 20, 38, 10, 34])
r = 5
for m in MSGS:
    for s in sorted(m.signals, key=lambda s: s.start):
        if not s.choices: continue
        for k, v in s.choices.items():
            row(ws, r, [H(m.frame_id), m.name, s.name, int(k), str(v)], fill=FILL_EV if "EV" in m.senders else FILL_SE, fonts={1: F_M, 2: F_M, 3: F_M}); r += 1
ws.freeze_panes = "A5"; ws.auto_filter.ref = f"A4:E{r - 1}"

# ----------------------------------------------------------------------------------------------- State_Values
ws = sheet("State_Values", "7. Every state of a session: conditions, outputs, frames and signal values (V900 design)",
           "Table A = fault-free session incl. key-ON pause and resume. Table B = failure paths. '->' = changes during the state. "
           "'-' = frame not on the bus (scooter CAN off). Values are raw unless a unit or value name is given.")
ST = ["A idle (charger only)", "B1 EV detected", "B2 compatibility", "B2 authentication", "B3 latch", "B4 permission", "D1 safety check", "D2 start",
      "D3 charging CC", "D3 charging CV", "Key ON: pause (scooter CAN off)", "Key OFF: resume (B3 -> D2 again)", "D4 ramp-down (end of charge)",
      "E1 complete (latched)", "Key ON: unlatched", "Unplugged: A idle again"]
NS = len(ST)
def rep(v): return [v] * NS
def ev(v, pause="- (CAN off)"):           # scooter signal: not on the bus in A, in the pause and after unplug
    l = rep(v); l[0] = l[-1] = "-"; l[10] = pause; return l
CTX = [  # (label, values) context rows
    ("Enter when", ["charger power ON, self-test OK", "first 500H received (the scooter's PP-Detect started its CAN)", "charger temperature OK",
                    "compatible: control_protocol_number = 1, requested_charging_mode = 1, dc_output_voltage_limit_parameter <= 120 V",
                    "ev_authentication_status = 2 Success", "ev_connector_latch_status = 1", "ev_charging_enabled = 1 and charging_system_error = 0",
                    "58.4 V test passed (no current, no short circuit)", "output matched to battery_voltage and switched on",
                    "terminal voltage reaches dc_output_voltage_target_parameter", "key ON: ev_charging_stop_control = 1",
                    "key OFF: scooter CAN back with the same VIN (within the resume window, TBC)",
                    "battery full (CV current < C/20), ev_charging_stop_control = 1, < 1 A for 1 min, or app stop",
                    "I < 1 A, scooter contactor open, output <= 60 V", "user turns the key ON", "no 500H for 1.2 s"]),
    ("Next state", ["first 500H -> B1", "temperature OK -> B2 (high: wait, over_temperature = 1)", "compatible -> authentication",
                    "Success -> B3", "latched -> B4", "enabled -> D1", "passed -> D2", "output on -> D3", "CV reached -> CV; key ON -> pause; stop -> D4",
                    "BMS stop -> D4; key ON -> pause", "same VIN -> resume; other VIN or window expired -> new session", "output on -> D3",
                    "I < 1 A -> E1", "key ON -> unlatched", "unplug -> A after 1.2 s", "-"]),
    ("Time limit -> failure", ["-", "-", "6 s -> charging_system_error (E305)", "60 s -> ev_authentication_status = 1 (I603)",
                               "5 s -> charging_system_error (F17)", "60 s (TBC) -> request_to_unlock_latch = 1", "3 tries -> short_circuit_detected (E207)",
                               "match tolerance TBC", "faults: see table B", "faults: see table B", "resume window TBC", "as B3 - D2 (5 s, 60 s, 3 tries)",
                               "start <= 1 s, ramp >= 100 A/s", "none: stays latched until key ON", "-", "-"]),
    ("Charger output", ["off"] * 6 + ["58.4 V no-load test (1 s)", "off -> matched to battery V -> on", "on, CC (<= 20 A, <= 750 W)", "on, CV",
                       "ramp 200 A/s -> off", "off -> 58.4 V test -> on", "ramp >= 100 A/s -> off", "off (<= 60 V)", "off", "off"]),
    ("Scooter contactor", ["-", "open", "open", "open", "open", "open", "open", "open -> closed (after ev_supply_equipment_ready = 1)", "closed", "closed",
                          "closed -> open", "open -> closed at D2", "closed -> open", "open", "open", "-"]),
    ("Connector latch (driven by the scooter)", ["-", "open", "open", "open", "open -> latched", "latched", "latched", "latched", "latched", "latched",
                                                 "latched", "latched", "latched", "latched", "latched -> open", "-"]),
    ("Charger frames on the bus", ["508H, 509H, 510H, 50AH every 100 ms; 584H-587H every 1 s"] + rep("same")[1:]),
    ("Scooter frames on the bus", ["none", "500H-503H, 505H, 580H-583H, 588H-58AH", "same", "same; 588H-58AH stop after Success", "500H-503H, 505H, 580H-583H",
                                   "same", "same", "same", "same", "same", "none (CAN off)", "all again; 588H-58AH until the VIN is checked",
                                   "500H-503H, 505H, 580H-583H", "same", "same", "none"]),
    ("Internal: Charger_OpReq (proposed, ID TBC)", ["0x02 disable"] * 6 + ["0x01 enable (test)", "0x01 enable", "0x01 enable", "0x01 enable", "-> 0x02 disable",
                                                    "0x01 enable from D1", "-> 0x02 disable", "0x02 disable", "0x02 disable", "0x02 disable"]),
    ("Internal: Charger_CtrlMode (proposed, ID TBC)", ["-"] * 8 + ["0x01 CC", "0x02 CV", "-", "0x01 CC", "-", "0x03 charge complete", "-", "-"]),
]
SV = [  # (section, [(frame, signal, values)])
    ("508H se_param_1 - charger status", [
        ("508H", "charging_system_error", rep("0")), ("508H", "ev_supply_equipment_malfunction", rep("0")),
        ("508H", "ev_incompatibility", ["1", "1", "1 -> 0"] + ["0"] * 12 + ["1"]),
        ("508H", "wait_for_authentication", rep("1")),
        ("508H", "ev_authentication_status", ["0 Pending", "0", "0 -> 3 In_Progress", "3 -> 2 Success"] + ["2"] * 6 + ["2 (kept)", "2 (no re-authentication)"] + ["2"] * 3 + ["0"]),
        ("508H", "ev_supply_equipment_stop_control", ["0"] * 10 + ["1 -> 0", "0", "1", "0"] + ["0"] * 2),
        ("508H", "ev_supply_equipment_status", ["0"] * 7 + ["0 -> 1", "1", "1", "1 -> 0", "0 -> 1 at D2", "1 -> 0", "0", "0", "0"]),
        ("508H", "ev_supply_equipment_ready", ["0"] * 7 + ["0 -> 1", "1", "1", "1 -> 0", "0 -> 1 at D2", "1 -> 0", "0", "0", "0"]),
        ("508H", "waiting_state_before_charging_start (V1)", rep("0")),
        ("508H", "evse_charging_disable", ["1"] * 7 + ["1 -> 0", "0", "0", "0 -> 1", "1 -> 0 at D2", "0", "1", "1", "1"]),
        ("508H", "digital_communication_toggle", rep("0")), ("508H", "request_to_unlock_latch", rep("0")),
        ("508H", "rated_dc_output_voltage", rep("120.0 V")),
        ("508H", "available_dc_output_current", ["20.0 A", "20.0 A", "-> min(20 A, 750 W / V)"] + ["kept"] * 12 + ["20.0 A"]),
        ("508H", "confirmed_dc_output_voltage_limit", ["Not_Available", "Not_Available", "-> EV limit"] + ["EV limit"] * 12 + ["Not_Available"])]),
    ("509H se_param_2 - charger output", [
        ("509H", "control_protocol_number", rep("1 Version_2")), ("509H", "available_dc_output_power", rep("15 (750 W)")),
        ("509H", "dc_output_voltage", ["0"] * 6 + ["58.4 V (test)", "-> battery V", "measured", "measured (CV)", "-> 0", "58.4 V test, then battery V", "-> 0", "0 (<= 60 V)", "0", "0"]),
        ("509H", "dc_output_current", ["0"] * 8 + ["measured", "tapering", "-> 0 (200 A/s)", "0 -> measured", "-> 0 (>= 100 A/s)", "0", "0", "0"]),
        ("509H", "remaining_charging_time", ["Not_Available"] * 8 + ["minutes", "minutes", "-> Not_Available", "Not_Available -> minutes", "-> Not_Available"] + ["Not_Available"] * 3)]),
    ("510H se_param_3 / 50AH se_param_4 - charger options and faults", [
        ("510H", "se_voltage_control_option", ["0"] * 9 + ["0 -> 1 if 502H asks", "-> 0", "0"] + ["0"] * 4),
        ("50AH", "ac_charging_capability", rep("0")), ("50AH", "dc_charging_capability", rep("1")), ("50AH", "charging_mode", rep("0 DC")),
        ("50AH", "safe_to_unlatch_connector", ["1"] * 7 + ["1 -> 0", "0", "0", "0 -> 1", "1 -> 0 at D2", "0 -> 1", "1", "1", "1"]),
        ("50AH", "fault bits (B1.0-B1.6, B2.0-B2.4)", rep("0"))]),
    ("500H ev_param_1 - scooter status and request", [
        ("500H", "EV error flags (B0.0-B0.5)", ev("0")),
        ("500H", "ev_charging_enabled", ["-", "0", "0", "0", "0", "0 -> 1", "1", "1", "1", "1", "1 -> 0, then CAN off", "0 -> 1 in B4", "1 -> 0", "0", "0", "-"]),
        ("500H", "ev_charging_position", ev("0")),
        ("500H", "ev_charging_stop_control", ["-"] + ["0"] * 9 + ["0 -> 1, then CAN off", "0", "0 -> 1", "1", "1 -> 0", "-"]),
        ("500H", "wait_request_to_delay_energy_transfer (V1)", ev("0")),
        ("500H", "digital_communication_toggle", ev("0", "optional 1 before CAN off")),
        ("500H", "requested_dc_output_current", ["-"] + ["0"] * 7 + ["CC request", "tapering", "-> 0", "0 -> request at D3", "-> 0", "0", "0", "-"]),
        ("500H", "dc_output_voltage_target_parameter", ev("pack CV voltage")), ("500H", "dc_output_voltage_limit_parameter", ev("pack limit (checked in B2)"))]),
    ("501H - 505H - scooter data", [
        ("501H", "control_protocol_number", ev("1 (checked in B2)")),
        ("501H", "battery_soc", ["-"] + ["SoC <= 99 %"] * 7 + ["rising", "rising", "-", "SoC", "100 %", "100 %", "100 %", "-"]),
        ("501H", "estimated_charging_time", ev("minutes")),
        ("502H", "ev_voltage_control_option", ["-"] + ["0"] * 8 + ["0 -> 1 (optional)", "-", "0"] + ["0"] * 3 + ["-"]),
        ("503H", "requested_charging_mode", ev("1 DC (checked in B2)")),
        ("503H", "ev_connector_latch_status", ["-", "0", "0", "0", "0 -> 1", "1", "1", "1", "1", "1", "1 (CAN off)", "1", "1", "1", "1 -> 0", "-"]),
        ("503H", "ev_charging_error / ac_voltage_error / ev_on_board_charger_error", ev("0")),
        ("505H", "battery_voltage", ev("pack voltage (D2 match)")),
        ("505H", "battery_current", ["-"] + ["0"] * 7 + ["same as dc_output_current", "tapering", "-> 0, then CAN off", "0 -> current", "-> 0", "0", "0", "-"])]),
    ("ID and VIN frames", [
        ("580H-583H", "ev_id_low / high, ev_protocol_id_low / high", ev("sent")),
        ("588H-58AH", "ev_vin_wmi / ev_vin_vds / ev_vin_vis", ["-", "sent", "sent", "sent until Success"] + ["-"] * 6 + ["- (CAN off)", "sent until the VIN is checked"] + ["-"] * 4),
        ("584H-587H", "evse_id_low / high, evse_protocol_id_low / high", rep("sent (1 s)"))]),
]
EVFR = ("500H", "501H", "502H", "503H", "505H", "580H", "588H")
r = 4
ws.cell(r, 1, "A. Fault-free session (with a key-ON pause and resume)").font = F_BB; r += 1
header(ws, r, ["ID", "Signal / item"] + ST, [11, 40] + [21] * NS); r += 1
def sec(title):
    global r
    c = ws.cell(r, 1, title); c.font = F_BB
    for j in range(1, NS + 3): ws.cell(r, j).fill = FILL_SEC; ws.cell(r, j).border = BOX
    r += 1
sec("Conditions, outputs and frames")
for lab, vals in CTX:
    assert len(vals) == NS, lab
    row(ws, r, ["", lab] + vals, fonts={2: F_BB}); r += 1
for title, rows in SV:
    sec(title)
    for fid, sg, vals in rows:
        assert len(vals) == NS, sg
        fill = FILL_V1 if "(V1)" in sg else (FILL_EV if fid.startswith(EVFR) else FILL_SE)
        row(ws, r, [fid, sg] + vals, fill=fill, fonts={1: F_M, 2: F_M})
        for j in range(3, 3 + NS): ws.cell(r, j).alignment = CEN
        r += 1
ws.freeze_panes = "C6"
r += 1
for t in ("Key-ON pause: the scooter's CAN stops; the charger keeps transmitting and keeps the session. Key OFF with the same VIN re-enters at B3, then B4, D1, D2, D3 (no re-authentication).",
          "End of charge: after E1 the connector stays latched until the user turns the key ON; the scooter then unlatches itself (the charger never sends request_to_unlock_latch = 1).",
          "D3 CV: the scooter may ask for voltage control with 502H ev_voltage_control_option = 1; the charger answers with 510H se_voltage_control_option = 1 (your flow). Without it the scooter tapers requested_dc_output_current itself.",
          "Internal rows: your Charger_OpReq (0x01 enable, 0x02 disable, 0x03 shutdown) and Charger_CtrlMode (0x01 CC, 0x02 CV, 0x03 charge complete) mapped to the states as a proposal; CAN IDs not known."):
    ws.cell(r, 1, t).font = F_N; r += 1

# ---- B. failure paths
r += 1
ws.cell(r, 1, "B. Failure paths (values set by the charger; see the Faults sheet for every fault)").font = F_BB; r += 1
FP = ["Incompatible scooter", "Handshake timeout", "Authentication failed", "Latch timeout", "No permission (B4)", "Safety check failed (D1)",
      "Error shutdown while charging", "Emergency stop", "Supply / charger fault", "Stop from the app"]
header(ws, r, ["ID", "Item"] + FP); r += 1
FR = [
    ("", "Trigger", ["control_protocol_number <> 1, requested_charging_mode <> 1, or dc_output_voltage_limit_parameter > 120 V", "no compatible handshake within 6 s",
                     "VIN not paired and no app approval within 60 s", "no ev_connector_latch_status = 1 within 5 s", "no ev_charging_enabled = 1 within 60 s (TBC)",
                     "58.4 V test: current flows (short circuit) 3 times, or insulation fault", "DC over / under-voltage, DC over-current, EV fault flag, CAN lost 1 s",
                     "latch opened or connector pulled under load, current collapse, > 150 V for 30 ms", "AC over / under-voltage, AC over-current, over-temperature, rectifier overload, earth fault",
                     "IoT stop command"]),
    ("", "Detected in", ["B2", "B2", "B2 authentication", "B3", "B4", "D1", "D2, D3", "D3", "any state", "D3"]),
    ("", "Output reaction", ["never on", "never on", "never on", "never on", "never on", "test voltage off", "start <= 100 ms, ramp >= 200 A/s", "off <= 30 ms; <= 60 V within 1 s",
                             "derate first (AC low, overload), then ramp >= 200 A/s", "within 1 s, ramp >= 100 A/s"]),
    ("508H", "charging_system_error", ["0", "1", "0", "1", "0", "1 (until restart)", "1", "1", "0", "0"]),
    ("508H", "ev_supply_equipment_malfunction", ["0", "0", "0", "0", "0", "1 if insulation (E208)", "0", "0", "1", "0"]),
    ("508H", "ev_incompatibility", ["stays 1", "1", "0", "0", "0", "0", "0", "0", "unchanged", "0"]),
    ("508H", "ev_authentication_status", ["0 Pending (not 1: that means auth failed)", "0", "1 Failed", "2", "2", "2", "2", "2", "unchanged", "2"]),
    ("508H", "ev_supply_equipment_stop_control", ["0", "0", "0", "0", "0", "0", "1", "1", "1 if charging", "1"]),
    ("508H", "ev_supply_equipment_status / ready", ["0 / 0", "0 / 0", "0 / 0", "0 / 0", "0 / 0", "0 / 0", "-> 0 / 0", "-> 0 / 0", "-> 0 / 0", "-> 0 / 0"]),
    ("508H", "evse_charging_disable", ["1", "1", "1", "1", "1", "1", "-> 1", "-> 1", "-> 1", "-> 1 at E1"]),
    ("508H", "request_to_unlock_latch", ["0", "0", "0", "0", "0 -> 1", "0", "0", "0", "0", "0"]),
    ("50AH", "fault bit", ["-", "-", "-", "-", "-", "short_circuit_detected (E207)", "dc_over_voltage / dc_over_current / dc_under_voltage / can_comm_fail",
                           "dc_over_voltage (> 150 V)", "ac_over_voltage / ac_under_voltage / ac_over_current / over_temperature / rectifier_overload_alarm / earth_fault", "-"]),
    ("50AH", "safe_to_unlatch_connector", ["1", "1", "1", "1", "1", "1 when <= 60 V", "1 when I < 1 A and <= 60 V", "1 when <= 60 V", "1 when I < 1 A and <= 60 V", "1 after output off"]),
    ("", "Code", ["E306", "E305", "I603", "F17", "new info code (TBC)", "E207 / E208", "E204, E304, E307 ...", "E205, E308", "E101, E103, E401 ...", "I601"]),
    ("", "Next state", ["B2 keeps checking; B1 after 6 s", "B1 (standby)", "B1", "B1", "B1 when ev_connector_latch_status = 0", "failed (E3) until restart", "E3",
                        "E3", "E3 (before start: stay in standby)", "D4 -> E1"]),
    ("", "Recovery", ["the scooter may change its parameters (draft EE.3.2)", "new session after unplug", "retry is the charger's choice; app approval",
                      "new session", "retry the handshake once, then wait for unplug", "charger restart", "E3 -> B4 when the fault is gone, 500H received and latch = 1",
                      "as error shutdown; scooter gone -> idle after 1.2 s", "when mains / temperature is OK", "connector stays latched until key ON"]),
]
for fid, lab, vals in FR:
    assert len(vals) == len(FP), lab
    row(ws, r, [fid, lab] + vals, fill=FILL_SE if fid else None, fonts={1: F_M, 2: F_BB if not fid else F_M})
    for j in range(3, 3 + len(FP)): ws.cell(r, j).alignment = CEN
    r += 1

# ----------------------------------------------------------------------------------------------- Timing
ws = sheet("Timing", "8. Timing, timeouts and ramp rates")
header(ws, 4, ["Item", "Value", "Source", "Action / note"], [42, 22, 34, 90])
TM = [("508H, 509H, 510H, 50AH cycle", "100 ms", "Table FF.3", "From charger power ON (V900: the charger transmits first)."),
      ("584H-587H cycle", "1000 ms", "Table FF.3", "From charger power ON."),
      ("500H-505H, 580H-583H cycle", "100 ms", "Table FF.2", "From the scooter's PP-Detect (plug-in) and after key OFF."),
      ("588H-58AH (VIN) cycle", "100 ms", "Table FF.2", "Until authentication success; again after key OFF until the charger has checked the VIN."),
      ("CAN reception loss while charging", "1 s", "Draft Table 2, No. 2", "Error shutdown: start reducing within 100 ms, ramp >= 200 A/s; can_comm_fail, E3 (F12)."),
      ("End of session (no 500H)", "1.2 s", "V900 design", "No PP sense: the charger returns to idle; its own frames continue."),
      ("Handshake (compatibility)", "6 s", "Draft EE.3.2", "-> B1, charging_system_error (E305)."),
      ("Authentication", "60 s", "Draft EE.3.2", "ev_authentication_status = 1 Failed -> B1 (I603). Retry is the charger's choice."),
      ("Latching", "5 s", "Draft EE.2.1 (B3 -> B1)", "No ev_connector_latch_status = 1 -> B1, charging_system_error (F17)."),
      ("Permission (B4)", "60 s (TBC)", "V900 proposal; the draft sets no limit", "No ev_charging_enabled = 1 -> request_to_unlock_latch = 1, scooter unlatches -> B1; retry once. Not a fault."),
      ("D1 short-circuit test", "up to 3 tries", "V900 design", "58.4 V no-load test (TBC for packs other than 16S LFP). Failed 3 times -> short_circuit_detected (E207)."),
      ("Normal shutdown response", "<= 1 s, >= 100 A/s", "Draft Table 1", "Scooter stop, app stop, end of charge."),
      ("Key-ON ramp-down", "200 A/s", "V900 design (your flow)", "Then output off, scooter CAN off, session kept."),
      ("Error shutdown ramp", ">= 200 A/s", "Draft Table 2", ""),
      ("Emergency stop", "<= 30 ms", "Draft 6.4.10.4", "Latch opened or connector pulled under load, current collapse (F21, F22), > 150 V (F7)."),
      ("Output <= 60 V after emergency stop", "<= 1 s", "Draft 6.4.10.4", ""),
      ("Over-voltage against target", "> 1 % for 1 s", "Draft 6.4.9", "Error shutdown."),
      ("Over-voltage against EV limit", "> 1.5 V or 2 % for 2 s; > 150 V for 30 ms", "Draft 6.4.9", "Emergency shutdown."),
      ("Change of available_dc_output_current", ">= 20 s apart", "Draft EE.5", "Derating."),
      ("End of charge by low current", "< 1 A at 60 V for 1 min", "Your flow", "Normal shutdown (D4)."),
      ("Resume window after key ON", "TBC", "V900 design", "Same VIN within the window -> resume at B3; otherwise a new session.")]
for i, v in enumerate(TM, 5): row(ws, i, list(v))
ws.freeze_panes = "A5"

# ----------------------------------------------------------------------------------------------- Faults (from the charging-flow generator)
src = open(FLOW, encoding="utf-8").read()
FAULTS = next(ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FAULTS")
ws = sheet("Faults", "9. Fault management", FAULTS[0] + ". Same table as the charging-flow diagram.")
header(ws, 4, FAULTS[1], [6, 30, 44, 52, 34, 28])
for i, v in enumerate(FAULTS[2], 5): row(ws, i, list(v), fonts={4: F_M})
ws.freeze_panes = "A5"

# ----------------------------------------------------------------------------------------------- Name_Mapping
ws = sheet("Name_Mapping", "10. Earlier names -> LECCS names", "Used to rename the V900 DBC, CANoe package, simulator and diagrams (Dec 2026).")
header(ws, 4, ["Kind", "ID", "Earlier name", "LECCS name"], [10, 8, 34, 40])
r = 5
idx = {m.name: m.frame_id for m in MSGS}
for old, new in LN.MSG.items(): row(ws, r, ["Message", H(idx[new]), old, new], fonts={3: F_M, 4: F_M}); r += 1
sig_id = {}
for m in MSGS:
    for s in m.signals: sig_id.setdefault(s.name, []).append(H(m.frame_id))
for old, new in LN.SIG.items():
    fid = old[:2] == "EV" and [x for x in sig_id[new] if x < "508H"] or [x for x in sig_id[new] if x >= "508H"] or sig_id[new]
    row(ws, r, ["Signal", fid[0], old, new], fonts={3: F_M, 4: F_M}); r += 1
for fid, (nm, nb) in LN.TEXT.items(): row(ws, r, ["Signal", H(fid), "per-character signals (C01...)", nm], fonts={4: F_M}); r += 1
for fid, nm in LN.NEW_V1.items(): row(ws, r, ["Signal", H(fid), "(new: V1 signal, byte 1 bit 4)", nm], fill=FILL_V1, fonts={4: F_M}); r += 1
ws.freeze_panes = "A5"; ws.auto_filter.ref = f"A4:D{r - 1}"
r += 1
for t in ("Not copied from IS_17017_31_Updated.dbc: 587H signal named evse_protocol_id_low there (named evse_protocol_id_high here); "
          "rated_on_board_charger_current / _power listed in 505H there (504H only here); battery_current unit V there (A here); byte order @4- of the text signals (Intel here).",
          "Your signal list differs from the LECCS DBC in: wait_for_auth (wait_for_authentication), ev_auth_status (ev_authentication_status), "
          "EVSE_Digital_Communication_Toggl (digital_communication_toggle), and upper / lower case (Charging_system_error, EV_Supply_equipment_Malfunction ...)."):
    ws.cell(r, 1, t).font = F_N; r += 1

# ----------------------------------------------------------------------------------------------- Open_Items
ws = sheet("Open_Items", "11. Open items")
header(ws, 4, ["#", "Item", "Current assumption", "Owner"], [5, 52, 80, 16])
OI = [("Permission timeout in B4", "60 s, then request unlock and go to B1 (the draft sets no limit).", "V900 team"),
      ("Resume window after key ON", "Not set. Same VIN within the window resumes at B3 without re-authentication.", "V900 team"),
      ("D2 voltage-match tolerance", "Not set (output matched to battery_voltage before switching on).", "V900 team"),
      ("D1 test voltage", "58.4 V suits a 16S LFP pack only; other packs need their own value.", "V900 team"),
      ("Level for safe_to_unlatch_connector = 1", "<= 60 V in the flow diagram; the simulator uses <= 10 V. Choose one.", "V900 team"),
      ("DBC and CANoe model Rev C", "DBC comment still says available_dc_output_power 18 = 900 W; the CANoe model keeps the charger silent until the first EV frame and has "
       "no key-ON pause, latch timeout or permission timeout. This matrix already shows the current design.", "Claude / V900 team"),
      ("waiting_state_before_charging_start (508H byte 1 bit 4)", "Sent as 0. The V2 happy-flow PCAN trace shows a charger setting it in standby: confirm its meaning.", "V900 team"),
      ("Internal charger frames (Charger_OpReq, Charger_CtrlMode)", "Not in this matrix: their CAN IDs are not known.", "V900 team"),
      ("Module AC input range", "Your Idle state says > 85 V to < 265 V; the flow uses 205 V (derate) and 180 V (cut-off); the V900 documents say 176-276 V.", "V900 team"),
      ("Your signal list", "Align the spellings with the LECCS DBC (see Name_Mapping).", "V900 team"),
      ("Internal commands per state", "Charger_OpReq / Charger_CtrlMode values per state in State_Values are a proposal; confirm them and give the CAN IDs.", "V900 team"),
      ("CV handshake 502H / 510H", "Does the scooter set ev_voltage_control_option = 1 for CV, or does it only taper requested_dc_output_current?", "Scooter team")]
for i, (a, b, c) in enumerate(OI, 5): row(ws, i, [i - 4, a, b, c])
ws.freeze_panes = "A5"

for w in wb.worksheets:
    w.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    w.page_setup.orientation = "landscape"; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0
    w.oddFooter.center.text = f"{DOC} Rev {REV} · Public · page &P of &N"
wb.save(OUT)
print("saved", OUT, "signals", S_LAST - 4)
