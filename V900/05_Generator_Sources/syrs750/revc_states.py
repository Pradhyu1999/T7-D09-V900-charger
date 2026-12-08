# -*- coding: utf-8 -*-
"""SE-SyRS-V900-001 Rev C: state requirements as entry conditions (EC) and action conditions (AC).
EC-<state>-nn: from which state and on which condition the state is entered, and what the EVSE does on entry (same cycle).
AC-<state>-nn: while in the state, when <condition> the EVSE shall <action> within <timing>, then stays or goes to <next state>.
Signal names: LECCS repo DBC (LECCS_IS17017-31_V2_V900.dbc)."""

ROWS = []          # (id, state, kind, from, condition, action, timing, next, requirement, test case)
_n = {}
def _id(k, st):
    _n[(k, st)] = _n.get((k, st), 0) + 1
    return f"{k}-{st}-{_n[(k, st)]:02d}"
def E(st, frm, cond, act, t="", req="", tc=""):
    ROWS.append((_id("EC", st), st, "Entry condition", frm, cond, act, t, "—", req, tc))
KOVR = {}
def C(st, cond, act, t="", nxt="Stay", req="", tc="", k=None):
    i = _id("AC", st)
    if k: KOVR[i] = k
    ROWS.append((i, st, "Action condition", "—", cond, act, t, nxt, req, tc))

NOSCOOT = "No 500H received for 1.2 s"
STOPV = "ev_supply_equipment_status = 0; ev_supply_equipment_ready = 0"

# ---------------------------------------------------------------- INIT
E("INIT", "Power OFF", "Mains applied and the auxiliary rails within tolerance (≥ 90 % of nominal)",
  "Keep both relay poles open; Charger_OpReq = 0x02; CAN transmission off; status light 'Starting up'; start the 3 s self-test timer", "—", "STM-001, STM-002", "TC-STM-01")
E("INIT", "SHUTDOWN", "Service reset from the owner's app (service causes only)", "As EC-INIT-01; the service-cause flag in NVM is cleared", "—", "STM-031", "TC-STM-10")
E("INIT", "UNAV", "Firmware update finished (reboot) or rolled back", "As EC-INIT-01", "—", "SWF-002", "TC-STM-01")
C("INIT", "Always in INIT", "Run the self-test: relay feedback both poles open; output voltage sensors on both sides of the relays ≤ 10 V and within 2 V of each other; insulation-measurement self-check; temperature sensors within −40…150 °C; a valid power-module report within 50 ms; NVM and calibration CRC; aux rails; watchdog", "≤ 3 s in total", "Stay", "STM-001, SAF-004", "TC-STM-01")
C("INIT", "A CAN frame is received", "Ignore it: no transmission, no state change", "—", "Stay", "STM-002", "TC-STM-01")
C("INIT", "All checks passed and no interrupted session inside its resume window", "Load the paired-VIN list, schedules and counters; start transmitting with the standby values", "≤ 100 ms after the last check", "A", "STM-003", "TC-STM-01")
C("INIT", "All checks passed and an interrupted session (supply loss) is still inside its resume window", "Restore the session (VIN, energy, start time, authentication) as PAUSE context; start transmitting", "≤ 100 ms", "PAUSE", "INP-007, SES-002", "TC-STM-10")
C("INIT", "Any check fails, or the self-test is not finished in 3 s", "Log E502; keep the output off", "≤ 100 ms", "SHUTDOWN", "STM-002", "TC-STM-01")

# ---------------------------------------------------------------- A
E("A", "INIT", "Self-test passed; no session to resume", "Transmit 508H, 509H, 510H, 50AH every 100 ms and 584H–587H every 1 s with the standby values (State_Overview); status light 'Ready'; OCPP Available", "First frame ≤ 100 ms after the self-test", "STM-003, STM-004, COM-002, COM-004", "TC-STM-01")
E("A", "B1, B2, B2A, B3, B4, D4, E1, E3", NOSCOOT + " with the output not energised (not in PAUSE); in B1 also ev_charging_stop_control = 1", "Close the attempt or session record; standby values in the next cycle; reset the connection block and attempt counter", "≤ 100 ms", "CHG-022", "TC-STM-02")
E("A", "B1, B2, B2A, PAUSE", "Handshake not complete 6 s after the first 500H, or the EV values became incompatible (B2A, PAUSE)", "charging_system_error = 1 for 2 s (E305, or E306 when a value was incompatible), then the standby values; failed-attempt counter + 1; block the connection after the 3rd failed attempt; a paused session is closed", "≤ 100 ms", "CHG-010, STM-012", "TC-STM-02")
E("A", "B2A", "Authentication failed: owner refused, or 60 s without Success", "ev_authentication_status = 1 Failed for 2 s (I603), then 0; block the connection", "≤ 100 ms", "STM-014", "TC-STM-03")
E("A", "B3", "No latch 5 s after Success", "charging_system_error = 1 for 2 s (E309), then the standby values; failed-attempt counter + 1", "≤ 100 ms", "STM-015", "TC-STM-04")
E("A", "PAUSE", "Resume window expired", "Close the paused session (end reason 'paused – not resumed')", "—", "SES-003", "TC-SES-01")
E("A", "SLEEP", "Any CAN frame, button press, app connection, schedule due or fault", "Power module on; status light 'Ready'", "≤ 100 ms", "STM-008", "TC-STM-09")
E("A", "UNAV", "Owner enables the charger in the app", "evse_charging_disable stays 1 (standby values)", "≤ 1 s", "SWF-002", "TC-STM-01")
C("A", "Always in A", "Relays open; Charger_OpReq = 0x02; V_OUT ≤ 10 V; transmit the standby values", "Every 100 ms ± 10 ms", "Stay", "STM-004, STM-005, COM-013", "TC-COM-03")
C("A", "Valid 500H (DLC 8) received and the connection not blocked", "Start a new attempt", "≤ 100 ms", "B1", "STM-006", "TC-STM-02")
C("A", "500H received but the connection is blocked (3 failed attempts or failed authentication)", "Keep the standby values; no new attempt. The block is cleared when the scooter is silent for 1.2 s or the owner approves the VIN in the app", "—", "Stay", "CHG-010, STM-014", "TC-STM-02")
C("A", "Supply or temperature fault active (Protection P-01…P-10, P-32…P-37)", "Set ev_supply_equipment_malfunction = 1 and the matching 50AH bit; status light 'Supply fault'; a session start then waits in B1", "Next cycle", "Stay", "FLT-007", "TC-FLT-01")
C("A", "10 min with no CAN frame received, no schedule due within 5 min, no app connection and no pending fault", "Power module off; status light off with a short blink; radio low-power advertising", "—", "SLEEP", "STM-007", "TC-STM-09")
C("A", "Firmware update started or owner disables the charger", "Block sessions", "≤ 1 s", "UNAV", "SWF-002", "TC-STM-01")
C("A", "Non-recoverable fault (FLT-010)", "Output stays off; flags set", "≤ 100 ms", "SHUTDOWN", "FLT-011", "TC-STM-10")

# ---------------------------------------------------------------- SLEEP
E("SLEEP", "A", "10 min with no CAN frame, no schedule due within 5 min, no app connection and no pending fault", "Power module off; status light off except a 50 ms blink every 5 s; radio low-power advertising; CAN transmission continues", "—", "STM-007", "TC-STM-09")
C("SLEEP", "Always in SLEEP", "Transmit the standby values as in A; output off", "Every 100 ms", "Stay", "STM-007", "TC-STM-09")
C("SLEEP", "Any CAN frame received, button press, app connection, schedule due within 5 min, or a fault detected", "Power module on (a 500H is then handled in A)", "≤ 100 ms", "A", "STM-008", "TC-STM-09")

# ---------------------------------------------------------------- UNAV
E("UNAV", "A", "Firmware update started with no scooter on the bus for ≥ 1.2 s, or owner disables the charger", "Standby values with evse_charging_disable = 1; status light 'Updating' or 'Disabled'; OCPP Unavailable", "≤ 1 s", "SWF-002", "TC-STM-01")
C("UNAV", "500H received", "No session; keep evse_charging_disable = 1", "—", "Stay", "SWF-002", "TC-STM-01")
C("UNAV", "Update finished", "Reboot", "—", "INIT", "SWF-002", "TC-STM-01")
C("UNAV", "Update not finished in 10 min or the image check fails", "Roll back to the previous image bank; reboot", "—", "INIT", "SWF-002", "TC-STM-01")
C("UNAV", "Owner enables the charger", "Standby values", "≤ 1 s", "A", "SWF-002", "TC-STM-01")

# ---------------------------------------------------------------- B1
E("B1", "A", "First valid 500H (DLC 8), connection not blocked", "Start the 6 s handshake timer at the first 500H; collect 500H–503H, 505H, 580H–583H, 588H–58AH; open a new attempt (failed attempts are counted on return to A); status light 'Connected'; OCPP Preparing", "≤ 100 ms", "STM-006, CHG-010", "TC-STM-02")
E("B1", "B4", "Permission timeout (60 s), then 503H ev_connector_latch_status = 0", "request_to_unlock_latch back to 0; one more handshake allowed for this connection", "≤ 100 ms", "SES-011", "TC-STM-04")
C("B1", "No active fault, hottest power-stage temperature below the start threshold (80 °C) and no supply fault", "Readiness confirmed", "≤ 100 ms", "B2", "STM-009", "TC-STM-02")
C("B1", "Temperature at or above the start threshold", "Set over_temperature = 1 and ev_supply_equipment_malfunction = 1 (W406); hold the 6 s handshake timer; re-check every 1 s", "—", "Stay", "STM-009", "TC-STM-02")
C("B1", "Supply fault active", "Keep the fault flags set; hold the 6 s handshake timer; wait", "—", "Stay", "FLT-007", "TC-FLT-01")
C("B1", "6 s since the first 500H without compatibility", "E305; charging_system_error = 1 for 2 s", "≤ 100 ms", "A", "CHG-010", "TC-STM-02")
C("B1", "500H ev_charging_stop_control = 1, or " + NOSCOOT, "Close the attempt", "≤ 100 ms", "A", "CHG-022", "TC-STM-02")

# ---------------------------------------------------------------- B2
E("B2", "B1", "Readiness confirmed (AC-B1-01)", "ev_incompatibility stays 1; start checking every received 500H, 501H, 503H", "—", "STM-010", "TC-STM-02")
C("B2", "Every received 500H, 501H, 503H", "Check: 501H control_protocol_number = 1; 503H requested_charging_mode = 1; 500H dc_output_voltage_limit_parameter ≤ 120.0 V and not Not_Available; dc_output_voltage_target_parameter ≤ the limit", "≤ 100 ms", "Stay", "STM-010", "TC-STM-02")
C("B2", "All values compatible", "Same cycle: ev_incompatibility = 0; confirmed_dc_output_voltage_limit = EV limit; available_dc_output_current = min(20 A, 750 W ÷ 505H battery_voltage) rounded down to 0.1 A (battery_voltage Not_Available: use dc_output_voltage_limit_parameter)", "1 cycle", "B2A", "STM-011", "TC-STM-02")
C("B2", "A value is incompatible, including requested_charging_mode = 0 (AC)", "Keep ev_incompatibility = 1; log E306; keep checking every cycle; never set ev_authentication_status = 1 for this reason", "Every cycle", "Stay", "STM-012, CHG-013, FUN-004", "TC-STM-02")
C("B2", "6 s since the first 500H without compatibility", "E305 (E306 if a value was incompatible); charging_system_error = 1 for 2 s", "≤ 100 ms", "A", "CHG-010", "TC-STM-02")
C("B2", NOSCOOT, "Close the attempt", "≤ 100 ms", "A", "CHG-022", "TC-STM-02")

# ---------------------------------------------------------------- B2A
E("B2A", "B2", "All values compatible (AC-B2-02)", "wait_for_authentication = 1; ev_authentication_status = 0 Pending; start the 60 s authentication timer", "1 cycle", "STM-013, CNX-008", "TC-STM-03")
E("B2A", "PAUSE", "500H back, compatible, with a different VIN or no VIN within 5 s", "Close the paused session (I606); open a new session; ev_authentication_status = 0; start the 60 s timer", "≤ 100 ms", "SES-005", "TC-SES-01")
C("B2A", "588H ev_vin_wmi, 589H ev_vin_vds and 58AH ev_vin_vis all received", "Assemble the 17-character VIN; ev_authentication_status = 3 In_Progress; check the ISO 3779 characters and the paired list", "≤ 300 ms", "Stay", "STM-013", "TC-STM-03")
C("B2A", "VIN in the paired list", "ev_authentication_status = 2 Success", "≤ 300 ms after the last VIN frame", "B3", "CNX-008", "TC-STM-03")
C("B2A", "VIN not paired or with invalid characters", "Notify the owner's app; status light 'Waiting for approval'; keep 3 In_Progress", "≤ 1 s", "Stay", "STM-014", "TC-STM-03")
C("B2A", "Owner approves in the app", "ev_authentication_status = 2 Success; add the VIN to the paired list if the owner chooses", "≤ 1 s", "B3", "STM-014", "TC-STM-03")
C("B2A", "Owner refuses, or 60 s without Success", "ev_authentication_status = 1 Failed; I603; block the connection", "≤ 100 ms", "A", "STM-014", "TC-STM-03")
C("B2A", "EV changes a value so that it becomes incompatible", "ev_incompatibility = 1; E306; charging_system_error = 1 for 2 s", "1 cycle", "A", "STM-012", "TC-STM-02")
C("B2A", NOSCOOT, "Close the attempt", "≤ 100 ms", "A", "CHG-022", "TC-STM-03")

# ---------------------------------------------------------------- B3
E("B3", "B2A", "ev_authentication_status = 2 Success", "Start the 5 s latch timer; safe_to_unlatch_connector = 1; output off", "—", "STM-015", "TC-STM-04")
E("B3", "PAUSE", "500H back, compatible, same VIN as the paused session", "ev_authentication_status = 2 without re-authentication; keep the session; start the 5 s latch timer", "VIN + 300 ms", "SES-004", "TC-SES-01")
E("B3", "B4", "503H ev_connector_latch_status = 0 without an unlock request (scooter unlatched by itself)", "Start the 5 s latch timer", "≤ 100 ms", "PRT-012", "TC-STM-04")
C("B3", "503H ev_connector_latch_status = 1", "Latch confirmed", "≤ 100 ms", "B4", "STM-015, PRT-012", "TC-STM-04")
C("B3", "5 s without latch", "E309; charging_system_error = 1 for 2 s", "≤ 100 ms", "A", "STM-015", "TC-STM-04")
C("B3", NOSCOOT, "Close the attempt (a resumed session is closed)", "≤ 100 ms", "A", "CHG-022", "TC-STM-04")

# ---------------------------------------------------------------- B4
E("B4", "B3", "503H ev_connector_latch_status = 1", "Start the 60 s permission timer (runs only while no EVSE hold is active); evse_charging_disable = 1; ev_supply_equipment_ready = 0", "—", "STM-016, SES-011", "TC-STM-04")
E("B4", "E3", "Fault cause cleared (Protection reset condition), a 500H and a 503H with ev_connector_latch_status = 1 received after entering E3, recoveries < 3", "charging_system_error = 0 and fault flags cleared; ev_supply_equipment_stop_control = 0; recovery counter + 1; start the permission timer", "≤ 100 ms", "STM-030, CHG-020", "TC-FLT-01")
E("B4", "D1", "ev_charging_enabled = 0 or ev_charging_stop_control = 1 during the D1 tests", "Test voltage off; ≤ 60 V", "≤ 100 ms", "STM-018", "TC-STM-05")
C("B4", "ev_charging_enabled = 1, ev_charging_stop_control = 0, ev_charging_position = 0, charging_system_error = 0 and no hold", "Start the D1 tests", "≤ 1 s", "D1", "STM-016, CHG-005", "TC-STM-04")
C("B4", "Schedule or app hold active", "No energy transfer; status light 'Scheduled'; OCPP SuspendedEVSE; permission timer held", "—", "Stay", "STM-017", "TC-SES-02")
C("B4", "Schedule start time reached and permission present", "Start the D1 tests", "≤ 1 s", "D1", "STM-017", "TC-SES-02")
C("B4", "Button short press or 'start now' in the app", "Clear the hold for this session only (D1 then follows from AC-B4-01)", "≤ 1 s", "Stay", "SES-008", "TC-SES-02", k="Control")
C("B4", "500H ev_charging_position = 1", "Wait; I607", "—", "Stay", "STM-016", "TC-STM-04")
C("B4", "500H wait_request_to_delay_energy_transfer = 1", "Hold the permission timer", "—", "Stay", "SES-012", "TC-STM-04")
C("B4", "60 s without permission and no hold", "request_to_unlock_latch = 1 with safe_to_unlatch_connector = 1; I604. After a second timeout in the same connection: no further unlock request, wait for the scooter to leave", "≤ 100 ms", "Stay", "SES-011", "TC-STM-04")
C("B4", "Unlock requested (I604) and 503H ev_connector_latch_status = 0", "request_to_unlock_latch = 0; one more handshake for this connection", "≤ 100 ms", "B1", "SES-011", "TC-STM-04")
C("B4", "503H ev_connector_latch_status = 0 without an unlock request", "Wait for the latch again", "≤ 100 ms", "B3", "PRT-012", "TC-STM-04", k="Progress")
C("B4", NOSCOOT, "Close the attempt or session", "≤ 100 ms", "A", "CHG-022", "TC-STM-04")
C("B4", "Supply, temperature or internal fault active, or an EV-reported error (Protection P-01…P-11, P-29, P-32…P-37, P-40…P-42)", "Set the fault flags (FLT-003, FLT-007); no D1 start; hold the permission timer; the start follows from AC-B4-01 once the fault clears", "Next cycle", "Stay", "FLT-007", "TC-FLT-01", k="Block (guard)")

# ---------------------------------------------------------------- D1
E("D1", "B4", "Permission present and no hold (AC-B4-01 / 03 / 04)", "Charger_OpReq = 0x01 (test); D1 attempt counter = 1; ev_supply_equipment_ready = 0; safe_to_unlatch_connector = 1", "≤ 1 s", "STM-018, CHG-011", "TC-STM-05")
E("D1", "E1", "ev_charging_enabled 0 → 1 with ev_charging_stop_control = 0 (top-up, TBC-43)", "As EC-D1-01", "≤ 1 s", "SES-013", "TC-STM-08")
C("D1", "Scooter contactor open (500H requested_dc_output_current = 0)", "Weld pre-check passed; short-circuit test: current-limited test voltage; a load ≤ 1000 Ω fails (Draft V2: 3–15 V across 1000 Ω; V900 flow 58.4 V no-load, TBC-33)", "≤ 10 s per attempt", "Stay", "PRT-007", "TC-STM-05")
C("D1", "EV-side voltage < −5 V", "Block relay closure; E211", "Before closure", "E3", "PRT-009", "TC-STM-05")
C("D1", "Short-circuit test passed", "Insulation pre-check DC+ / DC− to PE; ≤ 100 Ω/V fails", "≤ 10 s", "Stay", "ISO-007", "TC-STM-05")
C("D1", "A check failed and fewer than 3 attempts", "Test voltage off; discharge to ≤ 60 V; repeat the tests", "≤ 1 s between attempts", "Stay", "STM-018", "TC-STM-05")
C("D1", "3rd failed attempt", "short_circuit_detected = 1 (E207) or ev_supply_equipment_malfunction = 1 (E208); charging_system_error = 1", "≤ 100 ms", "SHUTDOWN", "STM-019", "TC-STM-05")
C("D1", "All checks passed", "Test voltage off; V ≤ 60 V", "—", "D2", "STM-018, STM-020", "TC-STM-05")
C("D1", "ev_charging_enabled = 0 or ev_charging_stop_control = 1", "Abort the tests; test voltage off", "≤ 100 ms", "B4", "STM-018", "TC-STM-05")
C("D1", "500H, 501H, 503H or 505H missing for 1000 ms", "Error shutdown; E304; can_comm_fail = 1", "≤ 100 ms after the timeout", "E3", "COM-006", "TC-COM-04")
C("D1", "Weld pre-check before the short-circuit test: relays commanded open, module test voltage settled (250 ms), connector side > 10 V and within 2 V of the test voltage (not at the 505H battery voltage, which means the scooter contactor is still closed)", "Relay weld: E212; keep the relays commanded open; safe_to_unlatch_connector = 0 while the connector is > 60 V", "≤ 100 ms", "SHUTDOWN", "PRT-010, PRT-011", "TC-STM-10")
C("D1", "Error- or emergency-class fault (Protection sheet) or an EV-reported error during the tests (other than E211 and E304, which have their own rows)", "Test voltage off; discharge to ≤ 60 V; fault flags (FLT-003); D1 attempt not counted", "≤ 100 ms", "E3", "FLT-001, FLT-003", "TC-FLT-01", k="Error fault")

# ---------------------------------------------------------------- D2
E("D2", "D1", "All D1 checks passed", "Same cycle: evse_charging_disable = 0; ev_supply_equipment_ready = 1; safe_to_unlatch_connector = 0; available_dc_output_current = min(20 A, 750 W ÷ 505H battery_voltage) (restored after the 0 A of a previous D4). Charger_OpReq = 0x01, Charger_CtrlMode = 0x01 at 0 A. New session: energy counter = 0", "1 cycle", "STM-020", "TC-STM-06")
C("D2", "Until the voltage match", "Regulate the connector voltage to 505H battery_voltage at 0 A", "Match ±2 V within 3 s (TBC-32)", "Stay", "STM-021", "TC-STM-06")
C("D2", "Matched and the scooter closes its contactor (current starts)", "Allow current; ev_supply_equipment_status = 1", "≤ 100 ms after current flow", "D3", "STM-021", "TC-STM-06")
C("D2", "No match in 3 s, no current within 3 s of the match (scooter contactor not closed), or 505H battery_voltage outside 30–120 V", "Error shutdown before any charging current; E213", "≤ 100 ms", "E3", "STM-022", "TC-STM-06")
C("D2", "ev_charging_stop_control = 1 or ev_charging_enabled = 0", "Normal shutdown ≥ 100 A/s", "Start ≤ 30 ms", "D4", "STM-026", "TC-STM-08")
C("D2", "500H, 501H, 503H or 505H missing for 1000 ms", "Error shutdown; E304; can_comm_fail = 1", "Start ≤ 100 ms after the timeout", "D4", "COM-006", "TC-COM-04")
C("D2", "Error or emergency fault (Protection sheet)", "Shutdown of that class", "Per Protection sheet", "D4", "FLT-001", "TC-FLT-01", k="Error fault")

# ---------------------------------------------------------------- D3
E("D3", "D2", "Voltage matched and current flowing", "Start the 50 ms monitoring loop, energy metering and the current-collapse detector; status light 'Charging'; OCPP Charging", "—", "STM-023", "TC-STM-07")
C("D3", "Every 50 ms", "Current set-point = min(requested_dc_output_current, available_dc_output_current, 750 W ÷ V_OUT, derating limit); Charger_CtrlMode = 0x01 (CC); ramp ≥ 20 A/s up, ≥ 100 A/s down", "Accuracy ±0.5 A or ±5 % (Table BB.1)", "Stay", "STM-023, INT-004, DCO-005", "TC-STM-07")
C("D3", "V_OUT reaches 500H dc_output_voltage_target_parameter", "CV: Charger_CtrlMode = 0x02; reduce current to hold V_OUT within +2 V / −5 V of the target", "No shutdown", "Stay", "STM-024", "TC-STM-07")
C("D3", "502H ev_voltage_control_option = 1", "510H se_voltage_control_option = 1; regulate V_OUT to the target within the DCO-008 band", "Next cycle", "Stay", "DCO-008", "TC-STM-07")
C("D3", "V_IN 180–205 V, a temperature derate threshold, or a connector-sensor fault", "Reduce available_dc_output_current; status light 'Derated'", "≤ 1 change per 20 s", "Stay", "DCO-021, INP-003, PRT-014", "TC-STM-07")
C("D3", "Every cycle", "509H dc_output_voltage, dc_output_current, remaining_charging_time with values ≤ 20 ms old", "100 ms ± 10 ms", "Stay", "STM-025", "TC-COM-03")
C("D3", "500H ev_charging_stop_control = 1 or ev_charging_enabled = 0", "Normal shutdown at 200 A/s (a key-ON stop cannot be told apart from other scooter stops)", "Start ≤ 30 ms", "D4", "STM-026", "TC-STM-08")
C("D3", "Button or app stop", "Normal shutdown ≥ 100 A/s; I601", "Start ≤ 30 ms", "D4", "SES-007, HMI-004", "TC-SES-02")
C("D3", "battery_soc = 100 % with a scooter stop, or < 1 A at 60 V for 1 min (TBC-48)", "Normal shutdown ≥ 100 A/s; Charger_CtrlMode = 0x03", "Start ≤ 30 ms", "D4", "STM-028", "TC-STM-08")
C("D3", "500H, 501H, 503H or 505H missing for 1000 ms, or bus-off", "Error shutdown ≥ 200 A/s; E304; can_comm_fail = 1", "Start ≤ 100 ms after the timeout", "D4", "COM-006, COM-015, SES-010", "TC-COM-04")
C("D3", "EV-reported error (500H byte 0 flags, 503H ev_charging_error, ac_voltage_error, ev_on_board_charger_error)", "Error shutdown ≥ 200 A/s; E307; only ev_supply_equipment_stop_control set", "Start ≤ 100 ms", "D4", "FLT-005", "TC-FLT-01")
C("D3", "Error-class fault (Protection sheet)", "Error shutdown ≥ 200 A/s; flags per the Protection sheet", "Start ≤ 100 ms", "D4", "FLT-001, FLT-003", "TC-FLT-01")
C("D3", "Emergency-class fault: OV vs EV limit, absolute OV, latch = 0 under load, current collapse, reverse current", "Output < 1 A; relays open; discharge", "≤ 30 ms; ≤ 60 V within 1 s", "D4", "FLT-001, CHG-016", "TC-FLT-01")
C("D3", "Non-recoverable fault (FLT-010)", "Emergency or error shutdown as classed; SHUTDOWN follows from D4 (AC-D4)", "≤ 100 ms", "D4", "FLT-011", "TC-STM-10", k="Non-recoverable fault")

# ---------------------------------------------------------------- PAUSE
E("PAUSE", "D4", "Scooter stop (ev_charging_stop_control = 1 or ev_charging_enabled = 0), then " + NOSCOOT.lower() + ", battery_soc < 100 %, no EV fault", "Keep the session (VIN, energy, start time, authentication); start the 10 min resume window (TBC-30); I605; status light 'Paused'; OCPP SuspendedEV", "≤ 100 ms after the 1.2 s", "SES-001, SES-002", "TC-SES-01")
E("PAUSE", "E3", "Error shutdown after a CAN loss in D3 (E304), then " + NOSCOOT.lower() + ", with a resumable session", "As EC-PAUSE-01", "≤ 100 ms", "SES-010", "TC-SES-01")
E("PAUSE", "INIT", "Restart after a supply loss with an interrupted session still inside its resume window", "Restore the session; resume window continues from the stored time", "≤ 100 ms after the self-test", "INP-007", "TC-STM-10")
C("PAUSE", "Always in PAUSE", "Transmit ev_authentication_status = 2, evse_charging_disable = 1, " + STOPV + ", ev_supply_equipment_stop_control = 0, safe_to_unlatch_connector = 1; output off; Charger_OpReq = 0x02", "Every 100 ms", "Stay", "SES-002", "TC-SES-01")
C("PAUSE", NOSCOOT, "Ignore the session-close rule", "—", "Stay", "SES-003", "TC-SES-01")
C("PAUSE", "500H received again", "Re-check compatibility (as in B2) and read the VIN", "VIN within 5 s", "Stay", "SES-004", "TC-SES-01")
C("PAUSE", "Compatible and VIN equal to the paused session's VIN", "Resume without re-authentication; the D1 tests run again before energy transfer", "VIN + 300 ms", "B3", "SES-004", "TC-SES-01")
C("PAUSE", "Compatible but a different VIN, or no VIN within 5 s", "Close the paused session; open a new session; I606", "≤ 100 ms", "B2A", "SES-005", "TC-SES-01")
C("PAUSE", "Values incompatible for 6 s", "ev_incompatibility = 1; E306; close the paused session", "≤ 100 ms", "A", "STM-012", "TC-SES-01")
C("PAUSE", "Resume window expired", "Close the session", "—", "A", "SES-003", "TC-SES-01")
C("PAUSE", "Supply or temperature fault", "Set the fault flags; block the resume until the fault clears (the resume window keeps running)", "Next cycle", "Stay", "FLT-007", "TC-FLT-01")

# ---------------------------------------------------------------- D4
E("D4", "D2, D3", "Scooter stop: ev_charging_stop_control = 1 or ev_charging_enabled = 0", "ev_supply_equipment_stop_control = 1; available_dc_output_current → 0; ramp 200 A/s", "Start ≤ 30 ms (Table 1 allows 1 s; Table DD.4 needs < 1 A within Iro/20 s)", "STM-026, CHG-014", "TC-STM-08")
E("D4", "D3", "Button or app stop, or end of charge", "As EC-D4-01 with ≥ 100 A/s; Charger_CtrlMode = 0x03 at end of charge", "Start ≤ 30 ms", "SES-007, STM-028", "TC-STM-08")
E("D4", "D2, D3", "Error-class fault", "ev_supply_equipment_stop_control = 1; fault flags; ramp ≥ 200 A/s", "Start ≤ 100 ms (Table 2)", "CHG-015, FLT-003", "TC-FLT-01")
E("D4", "D2, D3", "Emergency-class fault", "ev_supply_equipment_stop_control = 1; fault flags; output < 1 A", "≤ 30 ms (6.4.10.4)", "CHG-016, FLT-003", "TC-FLT-01")
C("D4", "Output current < 1 A", "Open both relay poles; Charger_OpReq = 0x02; " + STOPV, "Within the Table DD.4 times", "Stay", "STM-027, CHG-017", "TC-STM-08")
C("D4", "Relays open", "Discharge to ≤ 60 V, then safe_to_unlatch_connector = 1", "≤ 60 V within 1 s", "Stay", "DCO-024, CHG-018", "TC-STM-08")
C("D4", "500 ms after the relays opened, the charger side within 10 V of a live EV side (> 60 V); possible only while the scooter contactor is still closed (the D1 pre-check covers the rest)", "Relay weld: E212; safe_to_unlatch_connector stays 0 until the EV side is ≤ 60 V", "≤ 100 ms", "SHUTDOWN", "PRT-010, PRT-011", "TC-STM-10")
C("D4", "Output off after an end of charge or a user stop", "Close the session record", "—", "E1", "STM-028", "TC-STM-08")
C("D4", "Output off after a scooter stop, and 1.2 s later a 500H received within the last 200 ms (the scooter is still transmitting)", "Close the session record (the scooter ended the charge)", "1.2 s after the output is off", "E1", "STM-028", "TC-STM-08")
C("D4", "Output off after a scooter stop, then " + NOSCOOT.lower() + ", battery_soc < 100 %, no EV fault", "Keep the session", "≤ 100 ms after the 1.2 s", "PAUSE", "SES-001", "TC-SES-01")
C("D4", "Output off after a recoverable fault", "Hold the fault flags", "—", "E3", "STM-030", "TC-FLT-01", k="Error fault")
C("D4", "Output off after a non-recoverable fault (FLT-010)", "Hold the fault flags", "≤ 100 ms", "SHUTDOWN", "FLT-010, FLT-011", "TC-STM-10")
C("D4", "Output off after a scooter stop, then " + NOSCOOT.lower() + ", and battery_soc = 100 % or an EV fault reported (no pause: the charge is complete or the scooter failed)", "Close the session record (end reason 'scooter ended – CAN off'; E307 logged if an EV fault was reported); standby values in the next cycle", "≤ 100 ms after the 1.2 s", "A", "STM-028, CHG-022", "TC-STM-08", k="Scooter gone")

# ---------------------------------------------------------------- E1
E("E1", "D4", "Normal end (end of charge, user stop or scooter stop): relays open, V ≤ 60 V, no weld", "Close the session record; Charger_CtrlMode = 0x03; evse_charging_disable = 1; ev_supply_equipment_stop_control = 0; request_to_unlock_latch = 0; safe_to_unlatch_connector = 1; status light 'Complete'; OCPP Finishing", "1 cycle", "STM-028, FUN-009", "TC-STM-08")
C("E1", "Always in E1", "Keep transmitting; output off; never request_to_unlock_latch = 1; no time limit", "Every 100 ms", "Stay", "STM-029, FUN-009", "TC-STM-08")
C("E1", NOSCOOT + " (key ON, or the scooter BMS stops its CAN)", "Standby values; the connector latch stays under the scooter's control", "≤ 100 ms after the 1.2 s", "A", "STM-029, CHG-022", "TC-STM-08")
C("E1", "ev_charging_enabled 0 → 1 with ev_charging_stop_control = 0", "Top-up charge (TBC-43)", "≤ 1 s", "D1", "SES-013", "TC-STM-08")
C("E1", "Supply or temperature fault", "Set the fault flags only", "Next cycle", "Stay", "FLT-007", "TC-FLT-01")

# ---------------------------------------------------------------- E3
E("E3", "D4", "Error or emergency shutdown finished, cause recoverable", "Hold charging_system_error = 1 (charger / output) or ev_supply_equipment_malfunction = 1 (supply / internal) and the 50AH bit; ev_supply_equipment_stop_control = 1; log the event (time, code, state, V_IN, V_OUT, I_OUT, hottest temperature, VIN); status light 'Fault'; OCPP Faulted", "1 cycle", "STM-030, FLT-003, FLT-009", "TC-FLT-01")
E("E3", "D1, D2", "Recoverable fault before current flows (E211 polarity, E213 no match, E304 in D1, any other error- or emergency-class fault during the D1 tests)", "As EC-E3-01", "1 cycle", "PRT-009, STM-022", "TC-STM-06")
C("E3", "Always in E3", "Output off; Charger_OpReq = 0x02; " + STOPV + "; evse_charging_disable = 1; safe_to_unlatch_connector = 1 once I < 1 A and V ≤ 60 V", "Every 100 ms", "Stay", "STM-030", "TC-FLT-01")
C("E3", "Cause cleared, a 500H and a 503H with ev_connector_latch_status = 1 received after entering E3 (frames from before the fault do not count), and recoveries < 3", "Clear the fault flags", "≤ 100 ms", "B4", "STM-030, CHG-020", "TC-FLT-01")
C("E3", "Cause cleared but 3 recoveries already in this session", "Keep the flags; no further recovery until the scooter leaves", "—", "Stay", "SES-009", "TC-FLT-01")
C("E3", NOSCOOT + " after an E304 CAN loss with a resumable session", "Keep the session", "≤ 100 ms", "PAUSE", "SES-010", "TC-SES-01")
C("E3", NOSCOOT + " in all other cases", "Close the session", "≤ 100 ms", "A", "STM-030", "TC-FLT-01")
C("E3", "Non-recoverable cause, or a SHUTDOWN count reached (3 insulation trips in 24 h, 3 watchdog resets in 1 h, 3 module restarts)", "Keep the output off", "≤ 100 ms", "SHUTDOWN", "FLT-010, FLT-011", "TC-STM-10")

# ---------------------------------------------------------------- SHUTDOWN
E("SHUTDOWN", "Any state", "Non-recoverable fault (FLT-010) or Charger_OpReq = 0x03", "Output off; Charger_OpReq = 0x03; charging_system_error = 1; ev_supply_equipment_stop_control = 1; matching 50AH bit; freeze the 60 s CAN trace; app alert; status light 'Shutdown'; OCPP Faulted. Service causes are stored in NVM", "≤ 100 ms", "FLT-011, STM-031", "TC-STM-10")
E("SHUTDOWN", "INIT", "Self-test failed or not finished in 3 s", "As EC-SHUTDOWN-01; E502", "≤ 100 ms", "STM-002", "TC-STM-01")
E("SHUTDOWN", "D1", "3rd failed D1 attempt", "As EC-SHUTDOWN-01; short_circuit_detected = 1 (E207) or ev_supply_equipment_malfunction = 1 (E208)", "≤ 100 ms", "STM-019", "TC-STM-05")
C("SHUTDOWN", "Always in SHUTDOWN", "Keep transmitting with the flags above; output off", "Every 100 ms", "Stay", "STM-031", "TC-STM-10")
C("SHUTDOWN", "Relay weld (E212) and the EV side > 60 V", "safe_to_unlatch_connector = 0 until the EV side is ≤ 60 V", "Every cycle", "Stay", "PRT-011", "TC-STM-10")
C("SHUTDOWN", "Restart cause and a power cycle", "Self-test", "—", "INIT", "STM-031", "TC-STM-10")
C("SHUTDOWN", "Service cause and a service reset from the owner's app", "Clear the NVM flag; self-test", "—", "INIT", "STM-031", "TC-STM-10")
C("SHUTDOWN", "Button press", "Show the fault code again; no reset", "≤ 1 s", "Stay", "STM-031", "TC-HMI-01")



# ---------------------------------------------------------------- priority: class and rank of each action condition
CLASSES = ["Non-recoverable fault", "Emergency fault", "Error fault", "Stop / user command", "Scooter gone", "Block (guard)", "Progress", "Timeout", "Control", "Continuous"]
CLASS_TXT = {
 "Non-recoverable fault": "Fault that leads to SHUTDOWN", "Emergency fault": "Output < 1 A within 30 ms", "Error fault": "Error shutdown, CAN timeout, EV-reported error",
 "Stop / user command": "Stop by the scooter or the user, end of charge, user start command", "Scooter gone": "No 500H for 1.2 s", "Block (guard)": "Condition that holds the state against a progress condition",
 "Progress": "The awaited event: moves the session on", "Timeout": "The awaited event did not come in time", "Control": "Adjusts values without leaving the state",
 "Continuous": "Always active in the state (not ranked)"}
KOVR.update({"AC-A-04": "Control", "AC-A-05": "Timeout", "AC-SLEEP-02": "Progress", "AC-B1-01": "Progress", "AC-B2A-06": "Error fault",
             "AC-B4-01": "Progress", "AC-B4-04": "Stop / user command", "AC-D3-04": "Control", "AC-PAUSE-07": "Scooter gone",
             "AC-D4-04": "Progress", "AC-D4-05": "Progress", "AC-D4-06": "Progress", "AC-E1-03": "Progress", "AC-E1-04": "Control"})
BLOCK = {"AC-A-03", "AC-B1-02", "AC-B1-03", "AC-B4-02", "AC-B4-05", "AC-B4-06", "AC-PAUSE-08", "AC-E3-03"}
def _cls(r):
    i, st, kind, frm, cond, act, tm, nxt = r[:8]
    if i in KOVR: return KOVR[i]
    c = cond.lower()
    if c.startswith(("always", "every")): return "Continuous"
    if c.startswith("no 500h received for 1.2 s"): return "Scooter gone"
    if i in BLOCK: return "Block (guard)"
    if nxt == "SHUTDOWN": return "Non-recoverable fault"
    if "emergency" in c: return "Emergency fault"
    if nxt == "E3" or "error" in c or "missing for 1000 ms" in c or "fault" in c: return "Error fault"
    if "stop" in c or "end of charge" in c or "battery_soc = 100" in c: return "Stop / user command"
    if c.startswith("no 500h received for 1.2 s"): return "Scooter gone"
    if any(w in c for w in ("s without", "expired", "no match", "since the first 500h", "not finished", "for 6 s", "60 s")): return "Timeout"
    return "Progress" if nxt != "Stay" else "Control"
CLS = {r[0]: (_cls(r) if r[2] == "Action condition" else "—") for r in ROWS}
RANK = {}
for st in dict.fromkeys(r[1] for r in ROWS):
    acs = [r for r in ROWS if r[1] == st and r[2] == "Action condition" and CLS[r[0]] != "Continuous"]
    acs.sort(key=lambda r: (CLASSES.index(CLS[r[0]]), ROWS.index(r)))
    for k, r in enumerate(acs, 1): RANK[r[0]] = k
STATES_ALL = ["INIT", "A", "SLEEP", "UNAV", "B1", "B2", "B2A", "B3", "B4", "D1", "D2", "D3", "PAUSE", "D4", "E1", "E3", "SHUTDOWN"]
for r in ROWS:
    assert r[7] in STATES_ALL + ["Stay", "—"], (r[0], r[7])
HDR = ["ID", "State", "Kind", "Priority class", "Rank", "From state", "Condition (when)", "Action (the EVSE shall)", "Timing / limit", "Next state", "Requirements", "Test case", "Check"]

# ---------------------------------------------------------------- entry condition used by every action condition that leaves its state
VIA = {
 "AC-INIT-03": "EC-A-01", "AC-INIT-04": "EC-PAUSE-03", "AC-INIT-05": "EC-SHUTDOWN-02",
 "AC-A-02": "EC-B1-01", "AC-A-05": "EC-SLEEP-01", "AC-A-06": "EC-UNAV-01", "AC-A-07": "EC-SHUTDOWN-01",
 "AC-SLEEP-02": "EC-A-07",
 "AC-UNAV-02": "EC-INIT-03", "AC-UNAV-03": "EC-INIT-03", "AC-UNAV-04": "EC-A-08",
 "AC-B1-01": "EC-B2-01", "AC-B1-04": "EC-A-03", "AC-B1-05": "EC-A-02",
 "AC-B2-02": "EC-B2A-01", "AC-B2-04": "EC-A-03", "AC-B2-05": "EC-A-02",
 "AC-B2A-02": "EC-B3-01", "AC-B2A-04": "EC-B3-01", "AC-B2A-05": "EC-A-04", "AC-B2A-06": "EC-A-03", "AC-B2A-07": "EC-A-02",
 "AC-B3-01": "EC-B4-01", "AC-B3-02": "EC-A-05", "AC-B3-03": "EC-A-02",
 "AC-B4-01": "EC-D1-01", "AC-B4-03": "EC-D1-01", "AC-B4-08": "EC-B1-02", "AC-B4-09": "EC-B3-03", "AC-B4-10": "EC-A-02",
 "AC-D1-02": "EC-E3-02", "AC-D1-05": "EC-SHUTDOWN-03", "AC-D1-06": "EC-D2-01", "AC-D1-07": "EC-B4-03", "AC-D1-08": "EC-E3-02", "AC-D1-09": "EC-SHUTDOWN-01", "AC-D1-10": "EC-E3-02",
 "AC-D2-02": "EC-D3-01", "AC-D2-03": "EC-E3-02", "AC-D2-04": "EC-D4-01", "AC-D2-05": "EC-D4-03", "AC-D2-06": "EC-D4-03 / EC-D4-04",
 "AC-D3-06": "EC-D4-01", "AC-D3-07": "EC-D4-02", "AC-D3-08": "EC-D4-02", "AC-D3-09": "EC-D4-03", "AC-D3-10": "EC-D4-03", "AC-D3-11": "EC-D4-03",
 "AC-D3-12": "EC-D4-04", "AC-D3-13": "EC-D4-03 / EC-D4-04",
 "AC-PAUSE-04": "EC-B3-02", "AC-PAUSE-05": "EC-B2A-02", "AC-PAUSE-06": "EC-A-03", "AC-PAUSE-07": "EC-A-06",
 "AC-D4-03": "EC-SHUTDOWN-01", "AC-D4-04": "EC-E1-01", "AC-D4-05": "EC-E1-01", "AC-D4-06": "EC-PAUSE-01", "AC-D4-07": "EC-E3-01", "AC-D4-08": "EC-SHUTDOWN-01", "AC-D4-09": "EC-A-02",
 "AC-E1-02": "EC-A-02", "AC-E1-03": "EC-D1-02",
 "AC-E3-02": "EC-B4-02", "AC-E3-04": "EC-PAUSE-02", "AC-E3-05": "EC-A-02", "AC-E3-06": "EC-SHUTDOWN-01",
 "AC-SHUTDOWN-03": "EC-INIT-01", "AC-SHUTDOWN-04": "EC-INIT-02",
}
HDR = ["ID", "State", "Kind", "Priority class", "Rank", "From state", "Condition (when)", "Action (the EVSE shall)", "Timing / limit", "Next state", "Enters via", "Requirements", "Test case", "Check"]
