# -*- coding: utf-8 -*-
"""State_Requirements (C-30 to C-33): the customer's reworked requirements (9 Dec 2026, revc_custstates.py) as one sentence
per row starting 'The System shall', then the action, then the condition. C-31: every transition defined once on both sides,
exit priorities, Fault Management and SHUTDOWN as states. C-33: every condition and action that has a CAN signal is written as
CAN ID, signal name and value (no generic wording such as 'EV stop', 'output is off', 'no fault', 'standby values'); each
condition is defined once below and reused, so an exit row and the matching entry row use the same words. Values from the
Parameters sheet (PAR-nnn); signal and value names as in the DBC (0x571 from the customer's LED requirement, not in the DBC).
Row tuples: (kind, sentence, index of the customer row or None, change note or None, sources | destination)."""

FM, SD = "Fault Management", "SHUTDOWN"
def E(t, o, src, n=None): return ("Entry", t, o, n, tuple(src))
def A(t, o, dst=None, n=None): return ("Action", t, o, n, dst)

# ---------------------------------------------------------------- conditions (one definition each)
EVSTOP   = "0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) is received"
STOP1    = "0x500 ev_charging_stop_control = 1 (After_Transition) is received"
SILENT   = "no 0x500 is received for 1.2 s"
OUTOFF   = "0x509 dc_output_current < 1.0 A"
NOFAULT  = "0x508 charging_system_error = 0 (Error_Free) and 0x508 ev_supply_equipment_malfunction = 0 (Error_Free)"
FAULTON  = "0x508 charging_system_error = 1 (Error) or 0x508 ev_supply_equipment_malfunction = 1 (Error)"
SUPPLYB  = "0x50A ac_over_voltage, ac_under_voltage, ac_over_current or earth_fault = 1 (Error)"
EVERR    = ("0x500 energy_transfer_system_error, battery_overvoltage, battery_undervoltage, battery_current_deviation_error, "
            "high_battery_temperature or battery_voltage_deviation_error = 1 (Error), or 0x503 ev_charging_error, ac_voltage_error or "
            "ev_on_board_charger_error = 1 (Error)")
NONREC   = ("a fault classed non-recoverable in the Fault_Management sheet (0x508 charging_system_error = 1 (Error) or "
            "0x508 ev_supply_equipment_malfunction = 1 (Error) with its 0x50A bit = 1 (Error))")
REC      = ("a fault classed recoverable in the Fault_Management sheet (0x508 charging_system_error = 1 (Error) or "
            "0x508 ev_supply_equipment_malfunction = 1 (Error) with its 0x50A bit = 1 (Error))")
MISSING  = "0x500, 0x501, 0x503 or 0x505 is missing for 1000 ms or 0x50A can_comm_fail = 1 (Error)"
INCOMP6  = "0x508 ev_incompatibility = 1 (Incompatible) 6 s after the first 0x500"
CHECKS   = ("0x501 control_protocol_number = 1 (Version_2), 0x503 requested_charging_mode = 1 (DC_Charging), "
            "0x500 dc_output_voltage_limit_parameter ≤ 120.0 V and 0x500 dc_output_voltage_target_parameter ≤ 0x508 rated_dc_output_voltage")
BADCHECK = ("0x501 control_protocol_number ≠ 1 (Version_2), 0x503 requested_charging_mode = 0 (AC_Charging), "
            "0x500 dc_output_voltage_limit_parameter > 120.0 V or 0x500 dc_output_voltage_target_parameter > 0x508 rated_dc_output_voltage")
AUTHFAIL = ("0x508 ev_authentication_status = 1 (Failed), or 0x508 ev_authentication_status ≠ 2 (Success) 60 s after "
            "0x508 wait_for_authentication = 1 (Wait_For_Auth)")
NOLATCH5 = "0x503 ev_connector_latch_status = 0 (Unlatched) 5 s after 0x508 ev_authentication_status = 2 (Success)"
SUCCESS  = "0x508 ev_authentication_status = 2 (Success) has been transmitted"
LATCHED  = "0x503 ev_connector_latch_status = 1 (Latched) is received"
B1B2     = ("0x508 charging_system_error = 0 (Error_Free), 0x508 ev_supply_equipment_malfunction = 0 (Error_Free) and "
            "0x50A over_temperature = 0 (Error_Free) with the system temperature below the 80 °C start threshold")
SB_B1    = f"a valid 0x500 (DLC 8) is received, the connection is not blocked, {NOFAULT} and no session is waiting to resume"
B4D1     = ("0x500 ev_charging_enabled = 1 (Enabled), 0x500 ev_charging_stop_control = 0 (Before_Transition) and "
            f"0x500 ev_charging_position = 0 (Appropriate_Position) are received with {NOFAULT}")
B4B1     = ("0x503 ev_connector_latch_status = 0 (Unlatched) is received after the 60 s permission timer has expired and "
            "0x508 request_to_unlock_latch = 1 (Unlock_Handle) was sent")
B4B3     = ("0x503 ev_connector_latch_status = 0 (Unlatched) is received while 0x508 request_to_unlock_latch = 0 (No_Request), "
            "before the 60 s permission timer has expired")
PRECH_OK = ("0x50A short_circuit_detected = 0 (Error_Free) and 0x509 dc_output_voltage ≥ 58.0 V (target 58.4 V) at the end of the precharge")
PRECH_LO = "0x509 dc_output_voltage < 58.0 V at the end of the precharge"
MATCH    = ("|0x509 dc_output_voltage − 0x505 battery_voltage| ≤ 2.0 V (PAR-040) and 0x500 requested_dc_output_current > 0.0 A "
            "(EV contactor closed)")
NOMATCH  = ("|0x509 dc_output_voltage − 0x505 battery_voltage| > 2.0 V 3 s after entering D2, 0x500 requested_dc_output_current = 0.0 A "
            "3 s after the match (EV contactor not closed), or 0x505 battery_voltage < 30.0 V or > 120.0 V")
EOC      = "0x509 dc_output_current < 1.0 A for 1 min with |0x509 dc_output_voltage − 0x500 dc_output_voltage_target_parameter| ≤ 2.0 V"
EMERG    = ("0x50A dc_over_voltage = 1 (Error), 0x503 ev_connector_latch_status = 0 (Unlatched) with 0x509 dc_output_current ≥ 1.0 A, "
            "or 0x509 dc_output_current falling from ≥ 1.0 A to < 1.0 A while 0x500 requested_dc_output_current ≥ 1.0 A (output current collapse)")
D4_SD    = f"{OUTOFF} after {NONREC}"
D4_FM    = f"{OUTOFF} after {REC}, including an EV error ({EVERR})"
D4_SB    = (f"{OUTOFF} after 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) "
            f"with 0x501 battery_soc = 100 %, or after the end of charge ({EOC})")
D4_PA    = (f"{OUTOFF} after 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) "
            f"with 0x501 battery_soc < 100 % and {NOFAULT}")
PA_B3    = ("0x500 is received again with 0x508 ev_incompatibility = 0 (Compatible) and a VIN from 0x588–0x58A equal to the paused session's VIN")
PA_B2    = ("0x500 is received again with 0x508 ev_incompatibility = 0 (Compatible) and a VIN from 0x588–0x58A different from the paused session's VIN")
CLEARED  = "the recovery condition of the fault in the Fault_Management sheet is met, fewer than 3 recoveries (PAR-049) have been made in the session"
FM_D1    = (f"{CLEARED}, and 0x500 ev_charging_enabled = 1 (Enabled), 0x500 ev_charging_stop_control = 0 (Before_Transition) and "
            "0x503 ev_connector_latch_status = 1 (Latched) are received")
FM_B4    = (f"{CLEARED}, a 0x500 and a 0x503 with ev_connector_latch_status = 1 (Latched) have been received after entering Fault Management, "
            "and 0x500 ev_charging_enabled = 0 (Disabled)")
FM_FROM_D1 = (f"0x50A short_circuit_detected = 1 (Error) in the 3rd short-circuit test attempt, {PRECH_LO}, {MISSING}, "
              f"or {EVERR} during the short-circuit test")
D4_FAULTS = (f"{MISSING}; from D2 {NOMATCH}; from D3 {EVERR}, or {EMERG}; or {NONREC}")
SB_VALUES = ("0x508 charging_system_error = 0 (Error_Free), 0x508 ev_supply_equipment_malfunction = 0 (Error_Free), 0x508 ev_incompatibility = 1 (Incompatible), "
             "0x508 wait_for_authentication = 1 (Wait_For_Auth), 0x508 ev_authentication_status = 0 (Pending), 0x508 ev_supply_equipment_stop_control = 0 (Operating), "
             "0x508 ev_supply_equipment_status = 0 (Standby), 0x508 ev_supply_equipment_ready = 0 (Not_Ready), 0x508 evse_charging_disable = 1 (Disabled), "
             "0x508 request_to_unlock_latch = 0 (No_Request), 0x509 dc_output_voltage = 0.0 V, 0x509 dc_output_current = 0.0 A and "
             "0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch)")
SB_ALL    = ("0x508 charging_system_error = 0 (Error_Free), 0x508 ev_supply_equipment_malfunction = 0 (Error_Free), 0x508 ev_incompatibility = 1 (Incompatible), "
             "0x508 wait_for_authentication = 1 (Wait_For_Auth), 0x508 ev_authentication_status = 0 (Pending), 0x508 ev_supply_equipment_stop_control = 0 (Operating), "
             "0x508 ev_supply_equipment_status = 0 (Standby), 0x508 ev_supply_equipment_ready = 0 (Not_Ready), 0x508 evse_charging_disable = 1 (Disabled), "
             "0x508 request_to_unlock_latch = 0 (No_Request), 0x508 rated_dc_output_voltage = 120.0 V, 0x508 available_dc_output_current = 15.0 A, "
             "0x508 confirmed_dc_output_voltage_limit = 0xFFFF (Not_Available); 0x509 control_protocol_number = 1 (Version_2), 0x509 available_dc_output_power = 15 (750 W), "
             "0x509 dc_output_voltage = 0.0 V, 0x509 dc_output_current = 0.0 A, 0x509 remaining_charging_time = 0xFFFF (Not_Available); "
             "0x510 se_voltage_control_option = 0 (No_Voltage_Control); 0x50A ac_charging_capability = 0 (Unsupported), 0x50A dc_charging_capability = 1 (Supported), "
             "0x50A charging_mode = 0 (DC_Charging), 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch) and every 0x50A fault bit = 0 (Error_Free) while its fault is not detected; "
             "0x584 evse_id_low, 0x585 evse_id_high, 0x586 evse_protocol_id_low and 0x587 evse_protocol_id_high")
LEDTXT = {1: '1) Set LED to Solid RED after initial checks and transmit all signals over 0x571 Led Color : 0x04 , Led Pattern 0x00 , Led Rate 0x00 - Standby State', 2: '2) Set LED to Green Blinking (500 ms - 1hz) and transmit CAN message LED_color =0x02 , LED_Pattern =0x01 ,LED_Rate = 0x02 - Charging State', 3: '3) set the LED To solid Green and transmit CAN message LED_color =0x02 , LED_Pattern =0x00 ,LED_Rate = 0x00  - Charging Completed', 4: '4) Set the led to blinking red and transmit CAN message LED_color = 0x04 , LED pattern = 0x3 , Led Rate 0x3  - Error State / Fault Mangement'}
STOPSIL = f"{STOP1} or {SILENT}"
ACFAULT = "the AC input voltage is outside 180–265 V (PAR-008, PAR-009), or an AC overcurrent or earth fault is detected"
PRIO = "when more than one exit condition is met"
SDROW = lambda st: A(f"The System shall go to SHUTDOWN within 100 ms (PAR-050) on {NONREC}; this exit has priority over all other exits of {st}.", None, SD,
                     "C-31: exit added to match the SHUTDOWN entry row.")

STATES = [
("System State : Standby", "Standby", [
 E("The System shall enter Standby when the AC input voltage is within 180–265 V (PAR-008, PAR-009) at power-on, including a restart from SHUTDOWN with a passing self-test.", 0, ["power-on", "SHUTDOWN"],
   "C-31: restart from SHUTDOWN named to match the SHUTDOWN exit row. C-33: input supply range from PAR-008 and PAR-009."),
 E(f"The System shall enter Standby from B1, B2, B3, B4, D4 or Fault Management when {SILENT} (from D4 with {OUTOFF}).", 1, ["B1", "B2", "B3", "B4", "D4", FM],
   "C-31: split from the stop_control entry; B2A removed (not a state in this sheet)."),
 E(f"The System shall enter Standby from B1, B2, B3 or Fault Management when {STOP1}.", 1, ["B1", "B2", "B3", FM],
   "C-31: B4 and D4 removed (B4 waits for its permission timer; D4 goes to PAUSE or Standby by its own exit rows)."),
 E(f"The System shall enter Standby from B1, B2 or PAUSE when {INCOMP6}.", 2, ["B1", "B2", "PAUSE"],
   "C-31: 'or 0x508 ev_incompatibility = 1' as a separate condition removed (it is 1 throughout B1 and B2 until the checks pass)."),
 E(f"The System shall enter Standby from B2 when {AUTHFAIL}.", 3, ["B2"]),
 E(f"The System shall enter Standby from B3 when {NOLATCH5}.", 4, ["B3"]),
 E("The System shall enter Standby from PAUSE when the 10 min resume window (PAR-047) expires.", 5, ["PAUSE"]),
 E(f"The System shall enter Standby from D4 when {D4_SB}.", None, ["D4"],
   "C-31 (customer decision): at 100 % the System goes to Standby; end of charge added so D4 always has an exit."),
 A(f"The System shall transmit 0x508, 0x509, 0x510 and 0x50A every 100 ms and 0x584–0x587 every 1 s, the first frame no later than 2 s after power-on, with {SB_ALL}.", 6, None,
   "C-33: the standby values listed (State_Overview, state A)."),
 A("The System shall transmit 0x571 LED_color = 0x04, LED_Pattern = 0x00 and LED_Rate = 0x00 (solid red) in Standby after the power-on self-test has passed, except during the charging-completed indication.",
   "Customer LED requirement (9 Dec 2026):\n" + LEDTXT[1], None, "C-34: LED value for Standby; 0x571 is not in the DBC yet."),
 A(f"The System shall transmit 0x571 LED_color = 0x02, LED_Pattern = 0x00 and LED_Rate = 0x00 (solid green, charging completed) on entering Standby from D4 after {D4_SB}, until {SILENT}.",
   "Customer LED requirement (9 Dec 2026):\n" + LEDTXT[3], None, "C-34: charging completed shown in Standby, because D4 goes to Standby at 100 % (customer decision); it ends when the EV goes silent. To be confirmed."),
 A(f"The System shall transmit, from the next cycle, {SB_VALUES}, and reset the session record and the attempt counter within 100 ms on entering Standby after {STOP1}, {SILENT}, or from D4 after {D4_SB}.", 7, None,
   "C-31: tied to the cause of entry so it does not reset the counter after a failed handshake."),
 A(f"The System shall transmit 0x508 charging_system_error = 1 (Error) for 2 s and then 0x508 charging_system_error = 0 (Error_Free) if {BADCHECK}, increment the failed-attempt counter and block the connection after the 3rd failed attempt, on entering Standby after {INCOMP6}.", 8),
 A(f"The System shall transmit 0x508 ev_authentication_status = 1 (Failed) for 2 s and then 0x508 ev_authentication_status = 0 (Pending), and block the connection within 100 ms, on entering Standby from B2 after {AUTHFAIL}.", 9),
 A(f"The System shall transmit 0x508 charging_system_error = 1 (Error) for 2 s and then 0x508 charging_system_error = 0 (Error_Free), and increment the failed-attempt counter within 100 ms, on entering Standby from B3 after {NOLATCH5}.", 10),
 A("The System shall close the paused session on entering Standby from PAUSE.", 11),
 A(f"The System shall keep 0x508 ev_incompatibility = 1 (Incompatible), 0x508 ev_authentication_status = 0 (Pending) and 0x508 ev_supply_equipment_ready = 0 (Not_Ready) without starting a new attempt when 0x500 is received while the connection is blocked (3 failed attempts or 0x508 ev_authentication_status = 1 (Failed)), until {SILENT} or the power has been reset.", 12),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, PAUSE, B1 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 SDROW("Standby"),
 A("The System shall go to PAUSE within 100 ms after a restart following an AC input supply loss (AC input voltage < 180 V, PAR-008) when an interrupted session is still inside its 10 min resume window (PAR-047); this exit has priority over B1.", None, "PAUSE",
   "C-31: exit added to match the PAUSE entry row; priority over B1 so the System is in one state."),
 A(f"The System shall go to B1 within 100 ms when {SB_B1}.", 13, "B1",
   "C-31: no fault and no session waiting to resume added (otherwise Standby and B1, or PAUSE and B1, would both apply)."),
 A(f"The System shall stay in Standby, transmit 0x508 ev_supply_equipment_malfunction = 1 (Error) with the 0x50A bit of the fault ({SUPPLYB}, or 0x50A over_temperature = 1 (Error)), and wait for the recovery condition in the Fault_Management sheet while {ACFAULT}, or the system temperature is at or above a trip limit (PAR-070 to PAR-073).", 14,
   None, "C-33: fault written as its detection limits (Parameters sheet) and its CAN flags."),
]),
("System State : B1", "B1", [
 E(f"The System shall enter B1 from Standby when {SB_B1}.", 0, ["Standby"], "C-31: same condition as the Standby exit row."),
 E(f"The System shall enter B1 from B4 when {B4B1}.", 1, ["B4"], "C-31: same condition as the B4 exit row."),
 A("The System shall start the 6 s handshake timer at the first 0x500 and collect 0x500–0x503, 0x505, 0x580–0x583 and 0x588–0x58A.", 2),
 A("The System shall transmit 0x508 request_to_unlock_latch = 0 (No_Request) within 100 ms and allow one more handshake for this connection on entering B1 from B4.", 3),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Standby, B2 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to B2 within 100 ms when {B1B2}.", 4, "B2"),
 SDROW("B1"),
 A(f"The System shall go to Standby within 100 ms when {INCOMP6}, and transmit 0x508 charging_system_error = 1 (Error) for 2 s.", 5, "Standby"),
 A(f"The System shall go to Standby within 100 ms when {STOPSIL}, also while {FAULTON}.", 6, "Standby",
   "C-31: also while a fault is active, so this exit has priority over staying in B1."),
 A("The System shall stay in B1, transmit 0x50A over_temperature = 1 (Error) and 0x508 ev_supply_equipment_malfunction = 1 (Error), hold the 6 s handshake timer and re-check the temperature every 1 s while the system temperature is at or above the 80 °C start threshold.", 7),
 A(f"The System shall stay in B1, transmit 0x508 ev_supply_equipment_malfunction = 1 (Error) with the 0x50A bit of the fault ({SUPPLYB}), hold the 6 s handshake timer and wait for the recovery condition in the Fault_Management sheet while {ACFAULT}.", 8,
   None, "C-33: fault written as its detection limits (Parameters sheet) and its CAN flags."),
]),
("System State : Initialization (B2)", "B2", [
 E(f"The System shall enter B2 from B1 when {B1B2}.", 0, ["B1"], "C-31: 'readiness is confirmed' replaced by the B1 exit condition."),
 E(f"The System shall enter B2 from PAUSE when {PA_B2}.", None, ["PAUSE"], "C-31: entry added to match the PAUSE exit row."),
 A("The System shall keep 0x508 ev_incompatibility = 1 (Incompatible) and start checking every received 0x500, 0x501 and 0x503.", 1),
 A(f"The System shall check, within 100 ms of the first frame received from the EV, that {CHECKS}.", 2),
 A(f"The System shall keep 0x508 ev_incompatibility = 1 (Incompatible) and keep checking every cycle, without transmitting 0x508 ev_authentication_status = 1 (Failed) for this reason, when {BADCHECK}.", 3),
 A(f"The System shall transmit 0x508 ev_incompatibility = 0 (Compatible), 0x508 confirmed_dc_output_voltage_limit = 0x500 dc_output_voltage_limit_parameter and 0x508 available_dc_output_current = 15.0 A when {CHECKS}.", 4),
 A("The System shall transmit 0x508 wait_for_authentication = 1 (Wait_For_Auth) and 0x508 ev_authentication_status = 0 (Pending), and start the 60 s authentication timer, when 0x508 ev_incompatibility = 0 (Compatible).", 7),
 A("The System shall assemble the 17-character VIN and transmit 0x508 ev_authentication_status = 3 (In_Progress) when 0x588 ev_vin_wmi, 0x589 ev_vin_vds and 0x58A ev_vin_vis have all been received.", 8),
 A("The System shall transmit 0x508 ev_authentication_status = 2 (Success) when the 17-character VIN from 0x588 ev_vin_wmi, 0x589 ev_vin_vds and 0x58A ev_vin_vis is valid.", 9),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Standby, B3 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to B3 within 100 ms when {SUCCESS}.", None, "B3", "C-31: exit added to match the B3 entry row."),
 SDROW("B2"),
 A(f"The System shall go to Standby within 100 ms when {INCOMP6} and, if {BADCHECK}, transmit 0x508 charging_system_error = 1 (Error) for 2 s.", 5, "Standby"),
 A(f"The System shall go to Standby within 100 ms when {AUTHFAIL}, and transmit 0x508 ev_authentication_status = 1 (Failed).", 10, "Standby"),
 A(f"The System shall go to Standby within 100 ms when {STOPSIL}.", 6, "Standby", "C-31: stop_control added to match the Standby entry row."),
]),
("System State : Initialization (B3)", "B3", [
 E(f"The System shall enter B3 from B2 when {SUCCESS}.", 0, ["B2"]),
 E(f"The System shall enter B3 from PAUSE when {PA_B3}.", 1, ["PAUSE"]),
 E(f"The System shall enter B3 from B4 when {B4B3}.", 2, ["B4"], "C-31: 'before the 60 s permission timer has expired' added so B3 and B1 do not both apply."),
 A("The System shall start the 5 s latch timer and transmit 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).", 3),
 A("The System shall start the 5 s latch timer within 100 ms on entering B3 from B4.", 4),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Standby, B4 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to B4 within 100 ms when {LATCHED}.", 5, "B4"),
 SDROW("B3"),
 A(f"The System shall go to Standby within 100 ms when {NOLATCH5}, and transmit 0x508 charging_system_error = 1 (Error) for 2 s (E309).", 6, "Standby"),
 A(f"The System shall go to Standby within 100 ms when {STOPSIL}.", 7, "Standby", "C-31: stop_control added to match the Standby entry row."),
]),
("System State : Initialization (B4)", "B4", [
 E(f"The System shall enter B4 from B3 when {LATCHED}.", 0, ["B3"]),
 E(f"The System shall enter B4 from D1 when {EVSTOP}.", None, ["D1"], "C-31: entry added to match the D1 exit row."),
 E(f"The System shall enter B4 from Fault Management when {FM_B4}.", 1, [FM], "C-31: same condition and priority as the Fault Management exit rows."),
 A("The System shall start the 60 s permission timer and transmit 0x508 evse_charging_disable = 1 (Disabled) and 0x508 ev_supply_equipment_ready = 0 (Not_Ready).", 2),
 A("The System shall transmit 0x508 charging_system_error = 0 (Error_Free), 0x508 ev_supply_equipment_malfunction = 0 (Error_Free), every 0x50A fault bit = 0 (Error_Free) and 0x508 ev_supply_equipment_stop_control = 0 (Operating).", 3,
   None, "C-33: 'fault flags cleared' written as the CAN signals."),
 A("The System shall hold the 60 s permission timer while 0x500 ev_charging_position = 1 (Inappropriate_Position).", 4),
 A("The System shall hold the 60 s permission timer while 0x500 wait_request_to_delay_energy_transfer = 1.", 5),
 A("The System shall transmit 0x508 request_to_unlock_latch = 1 (Unlock_Handle) with 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch) when the 60 s permission timer expires.", 6),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Standby, B1, B3, D1 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to D1 within 100 ms when {B4D1}.", 7, "D1", "C-31: no fault added (otherwise D1 and staying in B4 for a fault could both apply)."),
 A(f"The System shall go to B1 within 100 ms when {B4B1}, and transmit 0x508 request_to_unlock_latch = 0 (No_Request).", 8, "B1",
   "C-31: limited to the unlatch after the timeout and unlock request (otherwise B1 and B3 both apply)."),
 A(f"The System shall go to B3 within 100 ms when {B4B3}.", None, "B3", "C-31: exit added to match the B3 entry row."),
 SDROW("B4"),
 A(f"The System shall go to Standby within 100 ms when {SILENT}, also while {FAULTON}, and close the attempt or session.", 9, "Standby",
   "C-31: also while a fault is active, so this exit has priority over staying in B4."),
 A(f"The System shall stay in B4 and wait for the recovery condition in the Fault_Management sheet while {FAULTON}.", 10),
]),
("System State : Initialization (D1)", "D1", [
 E(f"The System shall enter D1 from B4 when {B4D1}.", 0, ["B4"], "C-31: 'permission is present' replaced by the B4 exit condition."),
 E(f"The System shall enter D1 from Fault Management when {FM_D1}.", 1, [FM], "C-31: same condition as the Fault Management exit row."),
 A("The System shall set the D1 attempt counter to 1 and transmit 0x508 ev_supply_equipment_ready = 0 (Not_Ready) and 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).", 2),
 A("The System shall run the short-circuit test and transmit 0x50A short_circuit_detected = 0 (Error_Free) when no short circuit is detected.", 3),
 A("The System shall switch the test voltage off, discharge 0x509 dc_output_voltage to 0.0 V and repeat the short-circuit test (≤ 1 s between attempts) when a short circuit is detected in attempt 1 or 2.", 4,
   None, "C-31: the 3rd failure is handled in one row only (go to Fault Management)."),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Fault Management, B4, D2 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to D2 when {PRECH_OK}.", 5, "D2", "C-31: pass and fail limits made complementary (≥ 58 V pass, < 58 V fail)."),
 A(f"The System shall go to B4 within 100 ms when {EVSTOP}.", 6, "B4"),
 SDROW("D1"),
 A("The System shall go to Fault Management within 100 ms when a short circuit is detected in the 3rd short-circuit test attempt, and transmit 0x50A short_circuit_detected = 1 (Error) (E207) and 0x508 charging_system_error = 1 (Error).", 8, FM,
   "C-31 (customer decision): the 3rd failed attempt goes to Fault Management, not SHUTDOWN."),
 A(f"The System shall go to Fault Management when {PRECH_LO}.", 7, FM),
 A(f"The System shall go to Fault Management within 100 ms after the timeout when {MISSING}.", 9, FM),
 A(f"The System shall go to Fault Management when {EVERR} is received during the short-circuit test.", 10, FM),
]),
("System State : Initialization (D2)", "D2", [
 E(f"The System shall enter D2 from D1 when {PRECH_OK}.", 0, ["D1"], "C-31: same condition as the D1 exit row."),
 A("The System shall transmit 0x508 evse_charging_disable = 0 (Enabled), 0x508 ev_supply_equipment_ready = 1 (Ready), 0x50A safe_to_unlatch_connector = 0 (Keep_Latched) and 0x508 available_dc_output_current = 15.0 A in the cycle in which it enters D2.", 1),
 A("The System shall regulate 0x509 dc_output_voltage to 0x505 battery_voltage with 0x509 dc_output_current = 0.0 A until |0x509 dc_output_voltage − 0x505 battery_voltage| ≤ 2.0 V (PAR-040).", 2),
 A(f"The System shall take the first applicable exit in the order D4, D3 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to D3 when {MATCH}, and transmit 0x508 ev_supply_equipment_status = 1 (Charging).", 3, "D3", "C-31: match tolerance from PAR-040."),
 A(f"The System shall go to D4 when {EVSTOP}.", 4, "D4", "C-31: ramp rate moved to the D4 action row (PAR-053)."),
 A(f"The System shall go to D4 within 100 ms when {NOMATCH}.", 5, "D4",
   "C-31: goes to D4 (ramp down, output off) instead of directly to Fault Management, as the D4 entry row says."),
 A(f"The System shall go to D4, starting within 100 ms after the timeout, when {MISSING}.", 6, "D4"),
 A(f"The System shall go to D4 within 100 ms on {NONREC}.", 7, "D4", "C-31: one destination per row; D4 goes on to SHUTDOWN by its own exit row."),
]),
("System State : Charging (D3)", "D3", [
 E(f"The System shall enter D3 from D2 when {MATCH}.", 0, ["D2"], "C-31: same condition as the D2 exit row."),
 A("The System shall transmit 0x571 LED_color = 0x02, LED_Pattern = 0x01 and LED_Rate = 0x02 (green blinking, 500 ms, 1 Hz) in D3.", 1, None,
   "C-34: customer LED requirement (9 Dec 2026), item 2: " + LEDTXT[2] + ". 0x571 is not in the DBC yet."),
 A("The System shall regulate 0x509 dc_output_current to 0x500 requested_dc_output_current, ramping up at ≥ 20 A/s (PAR-053).", 2),
 A("The System shall transmit 0x510 se_voltage_control_option = 1 (Voltage_Control_Enabled) and regulate 0x509 dc_output_voltage to 0x500 dc_output_voltage_target_parameter when 0x502 ev_voltage_control_option = 1 (Voltage_Control_Enabled) is received.", 3),
 A("The System shall reduce 0x508 available_dc_output_current, with at most 1 change per 20 s, when the AC input voltage is 180–205 V (PAR-007) or a temperature derate threshold (PAR-070 to PAR-075) is reached.", 4),
 A(f"The System shall go to D4 when {EVSTOP}.", 5, "D4",
   "C-31: the customer's note 'check if EV again turns off the key return to D1 from D4' moved to the open points (no D4 → D1 exit is defined)."),
 A(f"The System shall go to D4 when {EOC} (end of charge).", 6, "D4", "C-31: '0x501 battery_soc = 100 % with an EV stop' covered by the EV-stop row."),
 A(f"The System shall go to D4 when {MISSING}.", 7, "D4"),
 A(f"The System shall go to D4 when {EVERR}.", 8, "D4"),
 A(f"The System shall go to D4 when {EMERG}.", 9, "D4"),
 A(f"The System shall go to D4 within 100 ms on {NONREC}.", 10, "D4", "C-31: one destination per row; D4 goes on to SHUTDOWN by its own exit row."),
]),
("System State : Charging (D4)", "D4", [
 E(f"The System shall enter D4 from D2 or D3 when {EVSTOP}.", 0, ["D2", "D3"]),
 E(f"The System shall enter D4 from D3 when {EOC} (end of charge).", None, ["D3"], "C-31: entry added to match the D3 exit row."),
 E(f"The System shall enter D4 from D2 or D3 when {D4_FAULTS}.", 1, ["D2", "D3"], "C-31: 'fault management' replaced by the list of faults that lead to D4."),
 A("The System shall transmit 0x508 ev_supply_equipment_stop_control = 1 (Shutdown_Or_Stop) and 0x508 available_dc_output_current = 0 A, and ramp 0x509 dc_output_current down at ≥ 100 A/s after 0x500 ev_charging_stop_control = 1 (After_Transition), 0x500 ev_charging_enabled = 0 (Disabled) or the end of charge, and at ≥ 200 A/s after a fault (PAR-053).", 2, None,
   "C-31: ramp rates from PAR-053."),
 A(f"The System shall transmit 0x508 ev_supply_equipment_status = 0 (Standby) and 0x508 ev_supply_equipment_ready = 0 (Not_Ready) when {OUTOFF}.", 3, None, "C-31: 'at 60 V' removed (the status change does not depend on the voltage)."),
 A("The System shall transmit 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch) when 0x509 dc_output_voltage = 0.0 V and 0x509 dc_output_current = 0.0 A.", 4),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Fault Management, Standby, PAUSE when {OUTOFF} and more than one exit condition is met.", None, None,
   "C-31: priority added so the System is in exactly one state."),
 A(f"The System shall go to SHUTDOWN within 100 ms when {D4_SD}.", 8, SD),
 A(f"The System shall go to Fault Management and keep 0x508 charging_system_error = 1 (Error) or 0x508 ev_supply_equipment_malfunction = 1 (Error) with its 0x50A bit = 1 (Error) when {D4_FM}.", 7, FM,
   "C-31: EV-reported error placed here (it previously matched both this row and the Standby row)."),
 A(f"The System shall go to Standby within 100 ms and close the session record when {D4_SB}.", 6, "Standby",
   "C-31 (customer decision): at 100 % go to Standby without waiting for the EV to go silent."),
 A(f"The System shall go to Standby when {OUTOFF} and {SILENT}.", 6, "Standby", "C-31: split from the 100 % row."),
 A(f"The System shall go to PAUSE within 100 ms and keep the session when {D4_PA}.", 5, "PAUSE"),
]),
("Pause", "PAUSE", [
 E(f"The System shall enter PAUSE from D4 when {D4_PA}.", 0, ["D4"]),
 E("The System shall enter PAUSE from Standby within 100 ms after a restart following an AC input supply loss (AC input voltage < 180 V, PAR-008) when an interrupted session is still inside its 10 min resume window (PAR-047).", 1, ["Standby"]),
 A("The System shall keep the session (the VIN from 0x588–0x58A and 0x508 ev_authentication_status = 2 (Success)).", 2),
 A("The System shall transmit 0x508 ev_authentication_status = 2 (Success), 0x508 evse_charging_disable = 1 (Disabled), 0x508 ev_supply_equipment_status = 0 (Standby), 0x508 ev_supply_equipment_ready = 0 (Not_Ready), 0x508 ev_supply_equipment_stop_control = 0 (Operating) and 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).", 3),
 A(f"The System shall re-check {CHECKS} as in B2, and read the VIN from 0x588–0x58A within 5 s, when 0x500 is received again.", 4),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Fault Management, Standby, B3, B2 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to B3 and resume without re-authentication when {PA_B3}; the D1 tests run again before energy transfer.", 5, "B3"),
 A(f"The System shall go to B2, close the paused session and open a new session when {PA_B2}.", 6, "B2"),
 A(f"The System shall go to Standby, transmit 0x508 ev_incompatibility = 1 (Incompatible) and close the paused session when {INCOMP6}.", 7, "Standby"),
 A("The System shall go to Standby when the 10 min resume window (PAR-047) expires.", 8, "Standby"),
 SDROW("PAUSE"),
 A(f"The System shall go to Fault Management within 100 ms on {REC}.", 9, FM, "C-31: 'recoverable' added (a non-recoverable fault goes to SHUTDOWN)."),
]),
("System State : Fault Management", FM, [
 E(f"The System shall enter Fault Management from D1 when {FM_FROM_D1}.", None, ["D1"],
   "C-31 (customer decision): Fault Management is a state; entries match the exit rows of D1, D4 and PAUSE."),
 E(f"The System shall enter Fault Management from D4 when {D4_FM}.", None, ["D4"], "C-31: new state row."),
 E(f"The System shall enter Fault Management from PAUSE within 100 ms on {REC}.", None, ["PAUSE"], "C-31: new state row."),
 A("The System shall keep 0x509 dc_output_voltage = 0.0 V and 0x509 dc_output_current = 0.0 A and hold 0x508 charging_system_error = 1 (Error) for a charger or output fault (0x50A dc_over_current, dc_over_voltage, dc_under_voltage, short_circuit_detected or can_comm_fail = 1 (Error)), or 0x508 ev_supply_equipment_malfunction = 1 (Error) for a supply or internal fault (0x50A ac_over_voltage, ac_under_voltage, ac_over_current, earth_fault, over_temperature or rectifier_overload_alarm = 1 (Error)).", None, None,
   "C-31: new state row, from the States sheet (E3). C-33: fault groups written as 0x50A bits."),
 A("The System shall transmit 0x508 ev_supply_equipment_stop_control = 1 (Shutdown_Or_Stop), 0x508 ev_supply_equipment_status = 0 (Standby), 0x508 ev_supply_equipment_ready = 0 (Not_Ready) and 0x508 evse_charging_disable = 1 (Disabled).", None, None,
   "C-31: new state row, from the States sheet (E3)."),
 A("The System shall transmit 0x571 LED_color = 0x04, LED_Pattern = 0x03 and LED_Rate = 0x03 (blinking red) in Fault Management.",
   "Customer LED requirement (9 Dec 2026):\n" + LEDTXT[4], None, "C-34: LED value for Fault Management; 0x571 is not in the DBC yet."),
 A("The System shall log the fault and increment the recovery counter of the session.", None, None, "C-31: new state row, from the States sheet (E3)."),
 A("The System shall wait for the recovery condition of the fault in the Fault_Management sheet before taking the D1 or B4 exit.", None, None, "C-31: new state row."),
 A(f"The System shall stay in Fault Management after the 3rd recovery in a session (PAR-049) until {STOPSIL}.", None, None,
   "C-31: new state row, from the States sheet (E3); stops a repeating fault from cycling through D1."),
 A(f"The System shall take the first applicable exit in the order SHUTDOWN, Standby, D1, B4 {PRIO}.", None, None, "C-31: exit priority added so the System is in exactly one state."),
 A(f"The System shall go to Standby within 100 ms when {STOPSIL}; this exit has priority over D1 and B4.", None, "Standby", "C-31: same condition as the Standby entry rows; priority added."),
 A(f"The System shall go to D1 when {FM_D1}; this exit has priority over B4.", None, "D1", "C-31: same condition as the D1 entry row; priority added."),
 A(f"The System shall go to B4 when {FM_B4}.", None, "B4", "C-31: same condition as the B4 entry row."),
 A(f"The System shall go to SHUTDOWN within 100 ms (PAR-050) on {NONREC}.", None, SD, "C-31: new state row."),
]),
("System State : SHUTDOWN", SD, [
 E(f"The System shall enter SHUTDOWN from D4 when {D4_SD}.", None, ["D4"], "C-31: SHUTDOWN defined as a state (it was a destination without rows); from the States sheet."),
 E(f"The System shall enter SHUTDOWN within 100 ms (PAR-050) from Standby, B1, B2, B3, B4, D1, PAUSE or Fault Management on {NONREC}.", None, ["Standby", "B1", "B2", "B3", "B4", "D1", "PAUSE", FM],
   "C-31: D2 and D3 reach SHUTDOWN through D4 (ramp down first)."),
 A("The System shall keep 0x509 dc_output_voltage = 0.0 V and 0x509 dc_output_current = 0.0 A, shut the power module down and keep transmitting 0x508 charging_system_error = 1 (Error), 0x508 ev_supply_equipment_stop_control = 1 (Shutdown_Or_Stop), 0x508 ev_supply_equipment_status = 0 (Standby), 0x508 ev_supply_equipment_ready = 0 (Not_Ready) and 0x508 evse_charging_disable = 1 (Disabled) with the 0x50A bit of the fault = 1 (Error).", None, None,
   "C-31: from the States sheet (SHUTDOWN)."),
 A("The System shall transmit 0x571 LED_color = 0x04, LED_Pattern = 0x03 and LED_Rate = 0x03 (blinking red) in SHUTDOWN.",
   "Customer LED requirement (9 Dec 2026):\n" + LEDTXT[4], None, "C-34: 'Error State' applied to SHUTDOWN as well. To be confirmed."),
 A("The System shall store the fault event and CAN trace and send an alert to the app.", None, None, "C-31: from the States sheet (SHUTDOWN)."),
 A("The System shall leave SHUTDOWN to Standby only through a restart with a passing self-test.", None, "Standby", "C-31: from the States sheet (SHUTDOWN)."),
]),
]

def rows():
    """(column A text, [(None, sentence)], state name, comment text) for the State_Requirements sheet."""
    import revc_custstates as C
    orig = {}
    for lab, lines, nm in C.rows():
        bl = [b for a, b in lines if b.startswith("• ")]
        orig.setdefault(nm, []).append("\n".join(bl) if bl else lines[0][1])
    out = []
    for lab, nm, rr in STATES:
        cust = orig.get(nm, [])
        for kind, text, o, note, x in rr:
            if isinstance(o, str): parts = [o]
            else: parts = ["Customer wording (9 Dec 2026):\n" + cust[o] if o is not None else "Not in the customer text (added in C-31)."]
            if note: parts.append(note)
            out.append((f"{lab} ({kind})", [(None, text)], nm, "\n\n".join(parts)))
    return out

def transitions():
    """Exit rows (source, destination) and entry rows (source, destination), for the both-sides check."""
    exits, entries = set(), set()
    for lab, nm, rr in STATES:
        for kind, text, o, note, x in rr:
            if kind == "Action" and x: exits.add((nm, x))
            if kind == "Entry":
                for s in x:
                    if s != "power-on": entries.add((s, nm))
    return exits, entries
