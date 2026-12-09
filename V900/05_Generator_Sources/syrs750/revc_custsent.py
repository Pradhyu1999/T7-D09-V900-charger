# -*- coding: utf-8 -*-
"""Corrected State_Requirements (C-30): the customer's reworked requirements (9 Dec 2026, revc_custstates.py) rewritten
as one complete sentence per row with one 'shall', same meaning, same CAN IDs and values. Signal and value names as in the
DBC (LECCS_IS17017-31_V2_V900.dbc). Rows are in the order of revc_custstates.rows()."""

S = {
"Standby": [
 "The System shall enter Standby when the input supply is present.",
 "The System shall enter Standby from B1, B2, B2A, B3, B4, D4 or fault management when no 0x500 is received for 1.2 s or 0x500 ev_charging_stop_control = 1 (After_Transition) is received.",
 "The System shall enter Standby from B1, B2 or PAUSE when the handshake is not complete 6 s after the first 0x500, or when 0x508 ev_incompatibility = 1 (Incompatible).",
 "The System shall enter Standby from B2 when authentication fails or the 60 s authentication timer expires.",
 "The System shall enter Standby from B3 when the connector is not latched 5 s after authentication Success.",
 "The System shall enter Standby from PAUSE when the resume window expires.",
 "The System shall transmit 0x508, 0x509, 0x510 and 0x50A every 100 ms and 0x584–0x587 every 1 s with the standby values, the first frame no later than 2 s after power-on.",
 "When entered from B1, B2, B2A, B3, B4, D4 or fault management, the System shall transmit the standby values from the next cycle and reset the session record and the attempt counter within 100 ms.",
 "When entered from B1, B2 or PAUSE after a failed handshake, the System shall transmit 0x508 charging_system_error = 1 (Error) for 2 s if a value was incompatible, then the standby values, increment the failed-attempt counter and block the connection after the 3rd failed attempt.",
 "When entered from B2, the System shall transmit 0x508 ev_authentication_status = 1 (Failed) for 2 s and then 0 (Pending), and block the connection within 100 ms.",
 "When entered from B3, the System shall transmit 0x508 charging_system_error = 1 (Error) for 2 s and then the standby values, and increment the failed-attempt counter within 100 ms.",
 "When entered from PAUSE, the System shall close the paused session.",
 "When 0x500 is received while the connection is blocked (3 failed attempts or failed authentication), the System shall keep the standby values without starting a new attempt until the EV has been silent for 1.2 s or the power has been reset.",
 "The System shall go to B1 within 100 ms when a valid 0x500 (DLC 8) is received and the connection is not blocked.",
 "While a supply or temperature fault is active, the System shall stay in Standby, set 0x508 ev_supply_equipment_malfunction = 1 (Error) and the matching 0x50A bit, and wait for the fault to clear as defined in Fault_Management."],
"B1": [
 "The System shall enter B1 from Standby when the first valid 0x500 is received.",
 "The System shall enter B1 from B4 when the 60 s permission timer has expired and 0x503 ev_connector_latch_status = 0 (Unlatched) is then received.",
 "The System shall start the 6 s handshake timer at the first 0x500 and collect 0x500–0x503, 0x505, 0x580–0x583 and 0x588–0x58A.",
 "When entered from B4, the System shall set 0x508 request_to_unlock_latch back to 0 (No_Request) within 100 ms and allow one more handshake for this connection.",
 "The System shall go to B2 within 100 ms when no fault is active, the system temperature is below the start threshold (80 °C) and there is no input supply fault.",
 "The System shall go to Standby within 100 ms when compatibility is not reached 6 s after the first 0x500, and transmit 0x508 charging_system_error = 1 (Error) for 2 s.",
 "The System shall go to Standby within 100 ms when 0x500 ev_charging_stop_control = 1 (After_Transition) is received or no 0x500 is received for 1.2 s.",
 "While the temperature is at or above the start threshold, the System shall stay in B1, set 0x50A over_temperature = 1 (Error) and 0x508 ev_supply_equipment_malfunction = 1 (Error), hold the 6 s handshake timer and re-check the temperature every 1 s.",
 "While a supply fault is active, the System shall stay in B1, keep the fault flags set, hold the 6 s handshake timer and wait for the fault to clear as defined in Fault_Management."],
"B2": [
 "The System shall enter B2 from B1 when readiness is confirmed.",
 "The System shall keep 0x508 ev_incompatibility = 1 (Incompatible) and start checking every received 0x500, 0x501 and 0x503.",
 "The System shall check, within 100 ms of the first frame received from the EV, that 0x501 control_protocol_number = 1, 0x503 requested_charging_mode = 1 (DC_Charging), 0x500 dc_output_voltage_limit_parameter ≤ 120.0 V and 0x500 dc_output_voltage_target_parameter ≤ 0x508 rated_dc_output_voltage.",
 "When a status is incompatible, including 0x503 requested_charging_mode = 0 (AC_Charging), the System shall keep 0x508 ev_incompatibility = 1 (Incompatible) and keep checking every cycle, without setting 0x508 ev_authentication_status = 1 (Failed) for this reason.",
 "When all checks pass, the System shall transmit 0x508 ev_incompatibility = 0 (Compatible), 0x508 confirmed_dc_output_voltage_limit = 0x500 dc_output_voltage_limit_parameter and 0x508 available_dc_output_current = 15 A.",
 "The System shall go to Standby within 100 ms when compatibility is not reached 6 s after the first 0x500 and, if a value was incompatible, transmit 0x508 charging_system_error = 1 (Error) for 2 s.",
 "The System shall go to Standby within 100 ms when no 0x500 is received for 1.2 s.",
 "When 0x508 ev_incompatibility = 0 (Compatible), the System shall transmit 0x508 wait_for_authentication = 1 (Wait_For_Auth) and 0x508 ev_authentication_status = 0 (Pending), and start the 60 s authentication timer.",
 "When 0x588 ev_vin_wmi, 0x589 ev_vin_vds and 0x58A ev_vin_vis have all been received, the System shall assemble the 17-character VIN and transmit 0x508 ev_authentication_status = 3 (In_Progress).",
 "When the VIN is valid, the System shall transmit 0x508 ev_authentication_status = 2 (Success).",
 "The System shall go to Standby within 100 ms when the 60 s authentication timer expires without Success, and transmit 0x508 ev_authentication_status = 1 (Failed)."],
"B3": [
 "The System shall enter B3 from B2 when 0x508 ev_authentication_status = 2 (Success).",
 "The System shall enter B3 from PAUSE when 0x500 is received again, the values are compatible and the VIN is the same as the paused session's VIN.",
 "The System shall enter B3 from B4 when 0x503 ev_connector_latch_status = 0 (Unlatched) is received without an unlock request from the EV.",
 "The System shall start the 5 s latch timer and transmit 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).",
 "When entered from B4, the System shall start the 5 s latch timer within 100 ms.",
 "The System shall go to B4 within 100 ms when 0x503 ev_connector_latch_status = 1 (Latched) is received.",
 "The System shall go to Standby within 100 ms when the 5 s latch timer expires, and transmit 0x508 charging_system_error = 1 (Error) for 2 s (E309).",
 "The System shall go to Standby within 100 ms when no 0x500 is received for 1.2 s."],
"B4": [
 "The System shall enter B4 from B3 when 0x503 ev_connector_latch_status = 1 (Latched) is received.",
 "The System shall enter B4 from fault management when a 0x500 and a 0x503 with ev_connector_latch_status = 1 (Latched) are received after fault management.",
 "The System shall start the 60 s permission timer and transmit 0x508 evse_charging_disable = 1 (Disabled) and 0x508 ev_supply_equipment_ready = 0 (Not_Ready).",
 "The System shall transmit 0x508 charging_system_error = 0 (Error_Free) with the fault flags cleared and 0x508 ev_supply_equipment_stop_control = 0 (Operating).",
 "While 0x500 ev_charging_position = 1 (Inappropriate_Position), the System shall hold the 60 s permission timer.",
 "While 0x500 wait_request_to_delay_energy_transfer = 1, the System shall hold the 60 s permission timer.",
 "When the 60 s permission timer expires, the System shall transmit 0x508 request_to_unlock_latch = 1 (Unlock_Handle) with 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).",
 "The System shall go to D1 within 100 ms when 0x500 ev_charging_enabled = 1 (Enabled), 0x500 ev_charging_stop_control = 0 (Before_Transition) and 0x500 ev_charging_position = 0 (Appropriate_Position) are received and 0x508 charging_system_error = 0 (Error_Free).",
 "The System shall go to B1 within 100 ms when 0x503 ev_connector_latch_status = 0 (Unlatched) is received, and transmit 0x508 request_to_unlock_latch = 0 (No_Request).",
 "The System shall go to Standby within 100 ms when no 0x500 is received for 1.2 s, and close the attempt or session.",
 "While a fault is active, the System shall stay in B4 and wait for the fault to clear as defined in Fault_Management."],
"D1": [
 "The System shall enter D1 from B4 when permission is present.",
 "The System shall enter D1 from fault management when 0x500 ev_charging_enabled = 1 (Enabled) is received with 0x500 ev_charging_stop_control = 0 (Before_Transition).",
 "The System shall set the D1 attempt counter to 1 and transmit 0x508 ev_supply_equipment_ready = 0 (Not_Ready) and 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).",
 "The System shall run the short-circuit test, check its status and, when the test passes, transmit 0x50A short_circuit_detected = 0 (Error_Free).",
 "When a check fails, the System shall switch the test voltage off, discharge to 0 V and repeat the tests (≤ 1 s between attempts), and after 3 failed attempts transmit 0x50A short_circuit_detected = 1 (Error) and 0x508 charging_system_error = 1 (Error) and go to fault management.",
 "The System shall go to D2 when all checks have passed and the precharge voltage of 58.4 V has been generated.",
 "The System shall go to B4 within 100 ms when 0x500 ev_charging_enabled = 0 (Disabled) or 0x500 ev_charging_stop_control = 1 (After_Transition) is received from the EV.",
 "The System shall go to fault management when the precharge voltage is below 58 V.",
 "The System shall go to SHUTDOWN within 100 ms after the 3rd failed attempt, with 0x50A short_circuit_detected = 1 (Error) (E207) or 0x508 ev_supply_equipment_malfunction = 1 (Error), and 0x508 charging_system_error = 1 (Error).",
 "The System shall go to fault management, within 100 ms after the timeout, when 0x500, 0x501, 0x503 or 0x505 is missing for 1000 ms, or when 0x50A can_comm_fail = 1 (Error).",
 "The System shall go to fault management when the EV reports an error during the short-circuit test."],
"D2": [
 "The System shall enter D2 from D1 when all D1 checks have passed.",
 "In the same cycle, the System shall transmit 0x508 evse_charging_disable = 0 (Enabled), 0x508 ev_supply_equipment_ready = 1 (Ready), 0x50A safe_to_unlatch_connector = 0 (Keep_Latched) and 0x508 available_dc_output_current = 15 A.",
 "Until the voltage matches, the System shall regulate the connector voltage to 0x505 battery_voltage at 0 A.",
 "The System shall go to D3 when the voltage is matched and the EV closes its contactor (current starts), and transmit 0x508 ev_supply_equipment_status = 1 (Charging).",
 "The System shall go to D4 for a normal shutdown at ≥ 100 A/s when 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) is received.",
 "The System shall go to fault management within 100 ms when the voltage does not match within 3 s, no current flows within 3 s of the match (EV contactor not closed), or 0x505 battery_voltage is outside 30–120 V.",
 "The System shall go to D4, starting within 100 ms after the timeout, when 0x500, 0x501, 0x503 or 0x505 is missing for 1000 ms or 0x50A can_comm_fail = 1 (Error).",
 "On a non-recoverable fault, the System shall ramp down in D4 first and then go to SHUTDOWN."],
"D3": [
 "The System shall enter D3 from D2 when the voltage is matched and current is requested.",
 "The System shall set the status light to 'Charging'.",
 "The System shall set the output current to 0x500 requested_dc_output_current, ramping up at ≥ 20 A/s.",
 "When 0x502 ev_voltage_control_option = 1 (Voltage_Control_Enabled) is received from the EV, the System shall transmit 0x510 se_voltage_control_option = 1 (Voltage_Control_Enabled) and regulate the output voltage to the target.",
 "When the input supply voltage is 180–205 V or the temperature reaches the derate threshold, the System shall reduce 0x508 available_dc_output_current, with at most 1 change per 20 s.",
 "The System shall go to D4 when 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) is received (open point: check whether the System returns from D4 to D1 if the EV turns the key off again).",
 "The System shall go to D4 when 0x501 battery_soc = 100 % with an EV stop, or when the output current is below 1 A at 60 V for 1 min.",
 "The System shall go to D4 when 0x500, 0x501, 0x503 or 0x505 is missing for 1000 ms or 0x50A can_comm_fail = 1 (Error).",
 "The System shall go to D4 when the EV reports an error (0x500 byte 0 error flags, 0x503 ev_charging_error, 0x503 ac_voltage_error or 0x503 ev_on_board_charger_error = 1 (Error)).",
 "The System shall go to D4 on an emergency-class fault: DC overvoltage, 0x503 ev_connector_latch_status = 0 (Unlatched) under load, or output current collapse.",
 "The System shall go to D4 within 100 ms on a non-recoverable fault, with an emergency or error shutdown, and then from D4 to SHUTDOWN."],
"D4": [
 "The System shall enter D4 from D2 or D3 on an EV stop, when 0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled) is received.",
 "The System shall enter D4 from D2 or D3 on a fault (fault management).",
 "The System shall transmit 0x508 ev_supply_equipment_stop_control = 1 (Shutdown_Or_Stop) and 0x508 available_dc_output_current = 0 A, and ramp the current down at 200 A/s.",
 "When the output current is below 1 A at 60 V, the System shall transmit 0x508 ev_supply_equipment_status = 0 (Standby) and 0x508 ev_supply_equipment_ready = 0 (Not_Ready).",
 "When the output voltage and current are 0, the System shall transmit 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).",
 "The System shall go to PAUSE within 100 ms when the output is off after an EV stop, 0x501 battery_soc < 100 % and no EV fault is reported, and keep the session.",
 "The System shall go to Standby when the output is off after an EV stop, no 0x500 has been received for 1.2 s, and 0x501 battery_soc = 100 % or an EV fault was reported, then close the session record and transmit the standby values from the next cycle.",
 "The System shall go to fault management when the output is off after a recoverable fault, and hold the fault flags.",
 "The System shall go to SHUTDOWN within 100 ms when the output is off after a non-recoverable fault."],
"PAUSE": [
 "The System shall enter PAUSE from D4 after an EV stop (0x500 ev_charging_stop_control = 1 (After_Transition) or 0x500 ev_charging_enabled = 0 (Disabled)) when 0x501 battery_soc < 100 % and no EV fault is reported.",
 "The System shall enter PAUSE from Standby on a restart after a supply loss when an interrupted session is still inside its resume window.",
 "The System shall keep the session (VIN and authentication).",
 "The System shall transmit 0x508 ev_authentication_status = 2 (Success), 0x508 evse_charging_disable = 1 (Disabled), 0x508 ev_supply_equipment_status = 0 (Standby), 0x508 ev_supply_equipment_ready = 0 (Not_Ready), 0x508 ev_supply_equipment_stop_control = 0 (Operating) and 0x50A safe_to_unlatch_connector = 1 (Safe_To_Unlatch).",
 "When 0x500 is received again, the System shall re-check compatibility (as in B2) and read the VIN within 5 s.",
 "The System shall go to B3 when the values are compatible and the VIN equals the paused session's VIN, and resume without re-authentication; the D1 tests run again before energy transfer.",
 "The System shall go to B2 when the values are compatible but the VIN is different, close the paused session and open a new session.",
 "The System shall go to Standby when the values are incompatible for 6 s, transmit 0x508 ev_incompatibility = 1 (Incompatible) and close the paused session.",
 "The System shall go to Standby when the resume window expires.",
 "On a fault, the System shall transition to fault management."],
}

def rows():
    """(column A text, [(None, sentence)], state name, customer's original wording) in the order of revc_custstates.rows()."""
    import revc_custstates as C
    out, k = [], {}
    for lab, lines, nm in C.rows():
        i = k.get(nm, 0); k[nm] = i + 1
        orig = "\n".join(b for a, b in lines)
        out.append((lab, [(None, S[nm][i])], nm, orig))
    for nm, n in k.items():
        assert n == len(S[nm]), (nm, n, len(S[nm]))
    return out
