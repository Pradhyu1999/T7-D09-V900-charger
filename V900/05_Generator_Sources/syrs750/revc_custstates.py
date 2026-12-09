# -*- coding: utf-8 -*-
"""Customer state requirements (photos of 9 Dec 2026), used strictly as written.
Bifurcated into Entry rows (pre-condition with its action on entry) and Action rows (action while in the state,
each NEXT STATE bullet, each FAULTS bullet). An action tagged '(when entered from X)' is paired with that entry
and the tag removed; untagged entries and untagged entry actions of a state stay together in one Entry row."""

E, W, N, F, FL = "entry", "while", "next", "fault", "faultline"

STATES = [
 dict(label="System State : Standby", name="Standby", rows=[
   (E, ["when Input supply is present"],
       ["transmit 0x508, 0x509, 0x510, 0x50A every 100 ms and 0x584–0x587 every 1 s with the standby values (First frame ≤ 2s after the powered on )"]),
   (E, ["from B1, B2, B2A, B3, B4, D4, fault management : no 0x500 received for 1.2 s or  0x500 ev_charging_stop_control = 1 (After_Transition)"],
       ["standby values in the next cycle; reset the the session record and attempt counter (≤ 100 ms) (when entered from B1, B2, B2A, B3, B4, D4, fault management)"]),
   (E, ["from B1, B2, PAUSE: handshake not complete 6 s after the first 0x500, or  0x508 ev_incompatibility = 1"],
       ["0x508 charging_system_error = 1 (Error) for 2 s (when a value was incompatible), then the standby values; failed-attempt counter + 1; block the connection after the 3rd failed attempt"]),
   (E, ["from B2: authentication failed or 60 s timeout"],
       ["0x508 ev_authentication_status = 1 Failed for 2 s, then 0; block the connection (≤ 100 ms) (when entered from B2)"]),
   (E, ["from B3: no latch 5 s after Success"],
       ["0x508 charging_system_error = 1 (Error) for 2 s , then the standby values; failed-attempt counter + 1 (≤ 100 ms) (when entered from B3)"]),
   (E, ["from PAUSE: resume window expired"], ["close the paused session (when entered from PAUSE)"]),
   (W, "when 0x500 received but the connection is blocked (3 failed attempts or failed authentication): keep the standby values; no new attempt. The block is cleared when the EV is silent for 1.2 s or a power reset"),
   (N, "B1 when valid 0x500 (DLC 8) received and the connection not blocked (≤ 100 ms)"),
   (F, "stay in Standby when supply or temperature fault active and set 0x508 ev_supply_equipment_malfunction = 1 (Error) and the matching 0x50A bit; wait for the fault to clear as per Fault_Management")]),
 dict(label="System State : B1", name="B1", rows=[
   (E, ["from Standby : first valid 500H"], ["start the 6 s handshake timer at the first 500H; collect 500H–503H, 505H, 580H–583H, 588H–58AH"]),
   (E, ["from B4: permission timeout (60 s), then 503H ev_connector_latch_status = 0"], ["request_to_unlock_latch back to 0; one more handshake allowed for this connection (≤ 100 ms) (when entered from B4)"]),
   (N, "B2 when no active fault, system temperature below the start threshold (80 °C) and no input supply fault (≤ 100 ms)"),
   (N, "Standby when 6 s since the first 500H without compatibility (≤ 100 ms): charging_system_error = 1 for 2 s"),
   (N, "Standby  when 500H ev_charging_stop_control = 1, or No 500H received for 1.2 s (≤ 100 ms)"),
   (F, "stay in B1 when temperature at or above the start threshold: set over_temperature = 1 and ev_supply_equipment_malfunction = 1 ; hold the 6 s handshake timer; re-check every 1 s"),
   (F, "stay in B1 when supply fault active: keep the fault flags set; hold the 6 s handshake timer; wait for fault to clear as per fault management")]),
 dict(label="System State : Initialization (B2)", name="B2", rows=[
   (E, ["from B1: readiness confirmed"],
       ["0x508 ev_incompatibility = 1 (kept); start checking every received 0x500, 0x501, 0x503",
        "check: 0x501 control_protocol_number = 1; 0x503 requested_charging_mode = 1 (DC_Charging); 0x500 dc_output_voltage_limit_parameter ≤ 120.0 V ; 0x500 dc_output_voltage_target_parameter ≤ 508H rated_dc_output_voltage within 100ms of first frame received from EV"]),
   (W, "when a status is incompatible, including 0x503 requested_charging_mode = 0 (AC): keep 0x508 ev_incompatibility = 1 (Incompatible), keep checking every cycle; never set 0x508 ev_authentication_status = 1 (Failed) for this reason"),
   (N, "0x508 ev_incompatibility = 0 (Compatible); 0x508 confirmed_dc_output_voltage_limit = 0x500 dc_output_voltage_limit_parameter; 0x508 available_dc_output_current = 15A"),
   (N, "Standby when 6 s since the first 0x500 without compatibility (≤ 100 ms)( if a value was incompatible) and 0x508 charging_system_error = 1 (Error) for 2 s"),
   (N, "Standby when no 0x500 received for 1.2 s (≤ 100 ms)"),
   (N, "if 0x508 ev_incompatibility = 0 (Compatible) then 0x508 wait_for_authentication = 1 (Wait_For_Auth); 0x508 ev_authentication_status = 0 Pending; start the 60 s authentication timer"),
   (N, "when 0x588 ev_vin_wmi, 0x589 ev_vin_vds and 0x58A ev_vin_vis all received: assemble the 17-character VIN; 0x508 ev_authentication_status = 3 In_Progress"),
   (N, "if valid vin_id then  0x508 ev_authentication_status = 2 Success"),
   (N, "Standby when 60 s timeout or without Success (≤ 100 ms): 0x508 ev_authentication_status = 1 Failed")]),
 dict(label="System State : Initialization (B3)", name="B3", rows=[
   (E, ["from B2 when 0x508 ev_authentication_status = 2 Success", "from PAUSE when 0x500 back, compatible, same VIN as the paused session"],
       ["start the 5 s latch timer; 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch)"]),
   (E, ["from B4: 0x503 ev_connector_latch_status = 0 (Unlatched) without an unlock request from EV"], ["start the 5 s latch timer (≤ 100 ms) (when entered from B4)"]),
   (N, "B4 when received 0x503 ev_connector_latch_status = 1 (Latched) (≤ 100 ms)"),
   (N, "Standby when 5 s timeout (≤ 100 ms): 0x508 charging_system_error = 1 (Error) for 2 s (E309)"),
   (N, "Standby when no 0x500 received for 1.2 s (≤ 100 ms)")]),
 dict(label="System State : Initialization (B4)", name="B4", rows=[
   (E, ["from B3: 0x503 ev_connector_latch_status = 1 (Latched)", "from fault management, a 0x500 and a 0x503 with ev_connector_latch_status = 1 received after fault management"],
       ["start the 60 s permission timer and transmit 0x508 System_charging_disable = 1 (Disabled); 0x508 ev_supply_equipment_ready = 0 (Not_Ready)",
        "0x508 charging_system_error = 0 (Error_Free) and fault flags cleared; 0x508 ev_supply_equipment_stop_control = 0 (Operating)"]),
   (W, "when 0x500 ev_charging_position = 1 (Inappropriate_Position): hold the 60s timer"),
   (W, "when 0x500 wait_request_to_delay_energy_transfer = 1: hold the 60s timer"),
   (W, "when 60 s timeout : 0x508 request_to_unlock_latch = 1 (Unlock_Handle) with 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch)"),
   (N, "D1 when received 0x500 ev_charging_enabled = 1 (Enabled), 0x500 ev_charging_stop_control = 0 , 0x500 ev_charging_position = 0 (Appropriate_Position), 0x508 charging_system_error = 0 (Error_Free) within 100ms"),
   (N, "B1 when 0x503 ev_connector_latch_status = 0 (Unlatched) (≤ 100 ms) and transmit 0x508 request_to_unlock_latch = 0 (No_Request)"),
   (N, "Standby when no 0x500 received for 1.2 s (≤ 100 ms): close the attempt or session"),
   (F, "stay in B4 and wait for the fault to clear as per Fault_Management")]),
 dict(label="System State : Initialization (D1)", name="D1", rows=[
   (E, ["from B4: permission present", "from Fault Management: 0x500 ev_charging_enabled = 1 with 0x500 ev_charging_stop_control = 0"],
       [" D1 attempt counter = 1 and transmit 0x508 ev_supply_equipment_ready = 0 (Not_Ready); 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch)",
        "start short-circuit test and check status and if short-circuit test passed transmit : 0x50A scd_fail = 0"]),
   (W, "when a check failed do test voltage off; discharge to 0 V ; repeat the tests (≤ 1 s between attempts) and if failed after 3 attempts transmit 0x50A scd_fail = 1 and 0x508 charging_system_error = 1 and go in to fault management"),
   (N, "D2 when all checks passed and precharge voltage 58.4 Generated"),
   (N, "B4 when received from EV 0x500 ev_charging_enabled = 0 (Disabled) or 0x500 ev_charging_stop_control = 1 (After_Transition) (≤ 100 ms)"),
   (F, "go to fault managemnt when precharge voltage < 58 V"),
   (F, "go to SHUTDOWN when 3rd failed attempt (≤ 100 ms): 0x50A scd_fail = 1 (E207) or 0x508 ev_supply_equipment_malfunction = 1 and 0x508 charging_system_error = 1 (Error)"),
   (F, "go to Fault management when 0x500, 0x501, 0x503 or 0x505 missing for 1000 ms (≤ 100 ms after the timeout) or  0x50A can_comm_fail = 1"),
   (F, "go to Fault management when EV-reported error during the scd test")]),
 dict(label="System State : Initialization (D2)", name="D2", rows=[
   (E, ["from D1: all D1 checks passed"],
       ["same cycle: 0x508 System_charging_disable = 0 (Enabled); 0x508 ev_supply_equipment_ready = 1 (Ready); 0x50A safe_to_unlatch_connector = 0 (Keep_Latched); 0x508 available_dc_output_current = 15A"]),
   (W, "when until the voltage match: regulate the connector voltage to 0x505 BMS_Voltage at 0 A"),
   (N, "D3 when matched and the EV closes its contactor (current starts) and transmit 0x508 ev_supply_equipment_status = 1 (Charging)"),
   (N, "D4 when 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) : normal shutdown ≥ 100 A/s"),
   (F, "go to Fault management when no match in 3 s, no current within 3 s of the match (EV contactor not closed), or 0x505 battery_voltage outside 30–120 V (≤ 100 ms)"),
   (F, "go to D4 when 0x500, 0x501, 0x503 or 0x505 missing for 1000 ms (Start ≤ 100 ms after the timeout) or 0x50A can_comm_fail = 1"),
   (F, "go to SHUTDOWN on a non-recoverable fault: ramp-down in D4 first, then SHUTDOWN")]),
 dict(label="System State : Charging (D3)", name="D3", rows=[
   (E, ["from D2: voltage matched and current requested"],
       ["set status light 'Charging'", "set output current to 0x500 requested_dc_output_current and ramp ≥ 20 A/s up"]),
   (W, "when received from EV 0x502 ev_voltage_control_option = 1 (Voltage_Control_Enabled) then transmit 0x510 se_voltage_control_option = 1 (Voltage_Control_Enabled) and regulate output voltage to the target"),
   (W, "when input supply voltage 180–205 V or temperature derate threshold then reduce 0x508 available_dc_output_current (≤ 1 change per 20 s)"),
   (N, "D4 when 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) ( check if EV again turns off the key return to D1 from D4 )"),
   (N, "D4 when 0x501 battery_soc = 100 % with a EV stop, or < 1 A at 60 V for 1 min"),
   (F, "go to D4 when 0x500, 0x501, 0x503 or 0x505 missing for 1000 ms or 0x50A can_comm_fail = 1"),
   (F, "go to D4 when EV-reported error (0x500 byte 0 flags, 0x503 ev_charging_error, 0x503 ac_voltage_error, 0x503 ev_on_board_charger_error)"),
   (F, "go to D4 when emergency-class fault: DC Over voltage, 0x503 EV_Connector_Latch_Status = 0 under load, output current collapse"),
   (F, "go to D4 when non-recoverable fault (≤ 100 ms): emergency or error shutdown then SHUTDOWN follows from D4")]),
 dict(label="System State : Charging (D4)", name="D4", rows=[
   (E, ["from D2, D3: EV stop: 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled)", "from D2, D3: fault management"],
       ["transmit 0x508 ev_supply_equipment_stop_control = 1 ; 0x508 available_dc_output_current = 0; ramp down current 200 A/s"]),
   (W, "when output current < 1 A at 60v then transmit 0x508 ev_supply_equipment_status = 0 (Standby); 0x508 ev_supply_equipment_ready = 0 (Not_Ready)"),
   (E, [], ["transmit  when output voltage and current = 0 then tranmit 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch)"]),
   (N, "PAUSE when output off after a EV stop, 0x501 battery_soc < 100 %, no EV fault (≤ 100 ms): keep the session"),
   (N, "Standby when output off after a EV stop, then no 0x500 received for 1.2 s, and 0x501 battery_soc = 100 % or an EV fault reported, close the session record and standby values in the next cycle"),
   (F, "go to Fault Mangement when output off after a recoverable fault: hold the fault flags"),
   (F, "go to SHUTDOWN when output off after a non-recoverable fault (≤ 100 ms)")]),
 dict(label="Pause", name="PAUSE", rows=[
   (E, ["from D4: EV stop (0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled)), 0x501 battery_soc < 100 %, no EV fault",
        "from Standby : restart after a supply loss with an interrupted session still inside its resume window"],
       ["keep the session (VIN, authentication)",
        "transmit 0x508 ev_authentication_status = 2 (Success), 0x508 System_charging_disable = 1 (Disabled), 0x508 ev_supply_equipment_status = 0 (Standby); 0x508 ev_supply_equipment_ready = 0 (Not_Ready), 0x508 ev_supply_equipment_stop_control = 0 (Operating), 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch)"]),
   (W, "when 0x500 received again: re-check compatibility (as in B2) and read the VIN (VIN within 5 s)"),
   (N, "B3 when compatible and VIN equal to the paused session's VIN and resume without re-authentication; the D1 tests run again before energy transfer"),
   (N, "B2 when compatible but a different VIN then close the paused session; open a new session"),
   (N, "Standby when values incompatible for 6 s then 0x508 ev_incompatibility = 1 (Incompatible) and close the paused session"),
   (N, "Standby when resume window expired"),
   (FL, "FAULTS: the System shall transition to fault management")]),
]

def rows():
    """(column A text, [(bold label or None, text)], state name).
    Entry rows: one per pre-condition (entry condition). Action rows: one per action on entry, action while in the state,
    next state and fault, in the order of the customer's text."""
    out = []
    for st in STATES:
        nm, lab = st["name"], st["label"]
        pres, acts, rest = [], [], []
        for r in st["rows"]:
            if r[0] == E:
                pres += r[1]; acts += [(E, a) for a in r[2]]
            elif r[0] == W:
                acts.append((W, r[1]))
            else:
                rest.append(r)
        for x in pres:
            out.append((lab + " (Entry)", [("PRE-CONDITION", f": the System shall enter {nm} when"), (None, "• " + x)], nm))
        for k, x in acts:
            head = "ACTION on entry" if k == E else f"ACTION while in {nm}"
            out.append((lab + " (Action)", [(head, ": the System shall"), (None, "• " + x)], nm))
        for r in rest:
            if r[0] == N:
                out.append((lab + " (Action)", [("NEXT STATE", ": the System shall go to"), (None, "• " + r[1])], nm))
            elif r[0] == F:
                out.append((lab + " (Action)", [("FAULTS", ": the System shall"), (None, "• " + r[1])], nm))
            else:
                out.append((lab + " (Action)", [("FAULTS", r[1][len("FAULTS"):])], nm))
    return out
