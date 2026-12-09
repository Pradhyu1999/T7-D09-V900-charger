# -*- coding: utf-8 -*-
"""SE-SyRS-V900-001 Rev C (750 W): state, transition, protection, parameter, HMI, error-code, test and TBC tables.
Signal names: LECCS repo DBC (LECCS_IS17017-31_V2_V900.dbc). 'V900 charging flow' / 'the V900 state machine' = the customer's V900 flow and
state-machine drawings (Figs, SE-CAN-V900-001 Rev B State_Values)."""

STD508 = ("charging_system_error = 0; ev_supply_equipment_malfunction = 0 (1 while a supply / temperature fault is active); ev_incompatibility = 1; "
          "wait_for_authentication = 1; ev_authentication_status = 0 Pending; ev_supply_equipment_stop_control = 0; ev_supply_equipment_status = 0; "
          "ev_supply_equipment_ready = 0; evse_charging_disable = 1; request_to_unlock_latch = 0; rated_dc_output_voltage = 120.0 V; "
          "available_dc_output_current = 15.0 A; confirmed_dc_output_voltage_limit = Not_Available")
STD509 = ("509H: control_protocol_number = 1; available_dc_output_power = 15 (750 W); dc_output_voltage = 0; dc_output_current = 0; remaining_charging_time = Not_Available. "
          "510H: se_voltage_control_option = 0. 50AH: ac_charging_capability = 0; dc_charging_capability = 1; charging_mode = 0 (DC); safe_to_unlatch_connector = 1; fault bits of active faults")

# ------------------------------------------------------------------ States (per-state requirements table)
# keys: st, name, alias, entry, act, out, s508, s509, evfr, hmi, exit, tmo, flt, ocpp, req
STATES = [
 dict(st="INIT", name="Power-on initialisation and self-test", alias="Standby State (A): Power ON / self-test", entry="Auxiliary supply up after power ON or after a restart from SHUTDOWN",
      act="Self-test: relay feedback (both poles open), output voltage sensors both sides of the relays plausible, insulation-measurement self-check, temperature sensors in range, power-module link (II-01), NVM / calibration CRC, aux rails, watchdog. Load paired-VIN list, schedules, counters; restore an interrupted session as PAUSE context.",
      out="Relays open; module disabled (Charger_OpReq = 0x02); V_OUT ≤ 10 V", s508="Not transmitted", s509="Not transmitted", evfr="Ignored", hmi="Starting up",
      exit="Self-test passed → A (≤ 100 ms); interrupted session inside its resume window → PAUSE", tmo="Self-test not finished in 3 s → SHUTDOWN (E502)", flt="Any self-test failure → SHUTDOWN (E502)", ocpp="— (BootNotification after A)",
      req="STM-001, STM-002, STM-003, SAF-004"),
 dict(st="A", name="Idle (standby, charger transmits first)", alias="Standby State (A); CAN matrix 'A idle'", entry="Self-test passed; session closed (no 500H for 1.2 s, output off); resume window expired; wake-up from SLEEP; UNAV cleared",
      act="Transmit standby frames; monitor supply, temperatures and faults; BLE advertising; keep schedules. Insulation measurement idle.",
      out="Relays open; module disabled (0x02); V_OUT ≤ 10 V", s508=STD508, s509=STD509, evfr="None (or a scooter that has not started yet)", hmi="Ready (Supply fault if a supply fault is active)",
      exit="First valid 500H (DLC 8) → B1 (≤ 100 ms); 10 min with no frame, schedule or app link → SLEEP; firmware update or owner disable → UNAV",
      tmo="—", flt="Supply / temperature fault: stay in A with flags set, no start; non-recoverable → SHUTDOWN", ocpp="Available",
      req="STM-004, STM-005, STM-006, COM-002, COM-004, FUN-010"),
 dict(st="SLEEP", name="Low-power idle", alias="— (V900 addition)", entry="10 min in A (TBC-38), no CAN frame received, no schedule due within 5 min, no app link, no fault pending",
      act="Keep transmitting the standby frames (CAN transceiver active); power module off; radio in low-power advertising", out="Module off; relays open",
      s508="As A", s509="As A", evfr="None", hmi="Sleep", exit="Any CAN frame, button press, app connection or schedule due → A (≤ 100 ms)", tmo="—", flt="Any fault → A (fault handled there)",
      ocpp="Available", req="STM-007, STM-008, INP-014"),
 dict(st="UNAV", name="Unavailable (firmware update or disabled by owner)", alias="— (Rev B UNAV)", entry="Firmware update started from A with no scooter on the bus; owner disables the charger in the app",
      act="No sessions. During an update the charger may reboot (CAN stops during the reboot only).", out="Relays open; module disabled",
      s508="As A with evse_charging_disable = 1", s509="As A", evfr="—", hmi="Updating / Disabled", exit="Update finished → INIT (reboot); owner enables → A", tmo="Update not finished in 10 min → roll back, INIT",
      flt="—", ocpp="Unavailable", req="SWF-002, CNX-003"),
 dict(st="B1", name="EV detected", alias="Initializing State: B1; CAN matrix 'B1 EV detected'", entry="First valid 500H in A (the scooter's PP-Detect started its CAN)",
      act="Start the 6 s handshake timer; collect 500H–503H, 505H, 580H–583H, 588H–58AH; check own readiness: no active fault, charger temperature below the start threshold, supply in range",
      out="Off", s508="As A", s509="As A", evfr="500H–503H, 505H, 580H–583H, 588H–58AH", hmi="Connected",
      exit="Ready → B2 (≤ 100 ms)", tmo="Handshake not complete 6 s after the first 500H → E305 (see B2)", flt="High temperature: wait in B1, over_temperature = 1, re-check every 1 s; supply fault: wait with flags",
      ocpp="Preparing", req="STM-009, CHG-004, CHG-010"),
 dict(st="B2", name="Compatibility check", alias="Initializing State: B2; CAN matrix 'B2 compatibility'", entry="B1 ready",
      act="Each cycle check: 501H control_protocol_number = 1; 503H requested_charging_mode = 1; 500H dc_output_voltage_limit_parameter ≤ 120.0 V and not Not_Available; dc_output_voltage_target_parameter ≤ limit. Compatible: set ev_incompatibility = 0, confirmed_dc_output_voltage_limit = EV limit, available_dc_output_current = min(20 A, 750 W ÷ battery_voltage)",
      out="Off", s508="ev_incompatibility 1 → 0; confirmed_dc_output_voltage_limit → EV limit; available_dc_output_current → min(20 A, 750 W ÷ V)", s509="As A", evfr="As B1", hmi="Connected",
      exit="Compatible → B2A (same cycle)", tmo="Not compatible 6 s after the first 500H → charging_system_error = 1 for 2 s (E305, or E306 if a value was incompatible), → A; at most 3 attempts per connection",
      flt="AC mode requested (FUN-004): keep ev_incompatibility = 1 (E306), never ev_authentication_status = 1", ocpp="Preparing", req="STM-010, STM-011, STM-012, CHG-010, CHG-013, FUN-004"),
 dict(st="B2A", name="Authentication (VIN)", alias="Initializing State: B2; CAN matrix 'B2 authentication'; simulator B2A", entry="Compatible",
      act="ev_authentication_status = 0 until the 17-character VIN is complete (588H ev_vin_wmi, 589H ev_vin_vds, 58AH ev_vin_vis), then 3 In_Progress; check the character set (ISO 3779) and the paired list (≤ 300 ms); unknown VIN: notify the owner's app and wait for approval",
      out="Off", s508="wait_for_authentication = 1; ev_authentication_status 0 → 3 → 2 Success (or 1 Failed)", s509="As A", evfr="As B1; 588H–58AH stop after Success", hmi="Connected; Waiting for approval (unknown VIN)",
      exit="Paired VIN or owner approval → ev_authentication_status = 2 → B3", tmo="60 s → ev_authentication_status = 1 Failed (I603), → A; no new attempt until the scooter has been silent 1.2 s or the owner approves",
      flt="Invalid VIN characters → treated as unknown VIN", ocpp="Preparing", req="CNX-008, STM-013, STM-014"),
 dict(st="B3", name="Latch", alias="Initializing State: B3; CAN matrix 'B3 latch'", entry="ev_authentication_status = 2; or resume from PAUSE with the same VIN (no re-authentication)",
      act="Wait for 503H ev_connector_latch_status = 1 (the scooter drives the latch)", out="Off", s508="ev_authentication_status = 2", s509="50AH safe_to_unlatch_connector = 1",
      evfr="500H–503H, 505H, 580H–583H", hmi="Connected", exit="Latched → B4", tmo="5 s → charging_system_error = 1 (E309), → A (attempt counted)", flt="—", ocpp="Preparing",
      req="STM-015, PRT-012, SES-004"),
 dict(st="B4", name="Permission", alias="Initializing State: B4; CAN matrix 'B4 permission'", entry="Latched; or recovery from E3 (cause cleared, latch = 1)",
      act="Wait for 500H ev_charging_enabled = 1 with ev_charging_stop_control = 0, ev_charging_position = 0 and no EVSE fault; hold while a schedule or app hold is active; permission timer runs only while no EVSE hold is active",
      out="Off", s508="evse_charging_disable = 1 (stays 1 until D2); ev_supply_equipment_ready = 0", s509="safe_to_unlatch_connector = 1", evfr="As B3", hmi="Waiting for scooter; Scheduled",
      exit="Permission and no hold → D1 (≤ 1 s); button / app start overrides the schedule for this session", tmo="60 s without permission (TBC-31) → request_to_unlock_latch = 1 (I604); → B1 when latch = 0; one more handshake, then wait for the scooter to leave",
      flt="ev_charging_position = 1: wait (I607)", ocpp="SuspendedEVSE (hold) / SuspendedEV (no permission)", req="STM-016, STM-017, SES-008, SES-011, SES-012, CHG-005"),
 dict(st="D1", name="Safety check (EV contactor open)", alias="Initializing State: D1; CAN matrix 'D1 safety check'", entry="Permission in B4",
      act="Short-circuit test (Draft V2 DD.3.4: 3–15 V across 1000 Ω; the V900 charging flow: 58.4 V no-load, TBC-33), polarity check (EV side < −5 V blocks), insulation pre-check (≤ 100 Ω/V fails); up to 3 attempts; test voltage off and ≤ 60 V afterwards",
      out="Current-limited test voltage only; Charger_OpReq = 0x01 (test)", s508="ev_supply_equipment_ready = 0; evse_charging_disable = 1", s509="safe_to_unlatch_connector = 1; dc_output_voltage = test voltage",
      evfr="500H requested_dc_output_current = 0", hmi="Connected", exit="All pass → D2", tmo="Each test ≤ 10 s", flt="3 failures → short_circuit_detected = 1 or ev_supply_equipment_malfunction = 1, charging_system_error = 1, SHUTDOWN until restart (E207 / E208 / E211); permission withdrawn → abort, B4",
      ocpp="Preparing", req="PRT-007, PRT-009, ISO-007, STM-018, STM-019, CHG-011"),
 dict(st="D2", name="Start of energy transfer", alias="Initializing State: D2; CAN matrix 'D2 start'", entry="D1 passed",
      act="Same cycle: evse_charging_disable = 0, ev_supply_equipment_ready = 1, safe_to_unlatch_connector = 0. Bring the connector voltage to 505H battery_voltage ±2 V (TBC-32) at 0 A; the scooter closes its contactor; set ev_supply_equipment_status = 1 within 100 ms of current flow. New session: energy counter to 0",
      out="Output on, CC at 0 A until matched; Charger_OpReq = 0x01, Charger_CtrlMode = 0x01", s508="evse_charging_disable = 0; ev_supply_equipment_ready = 1; ev_supply_equipment_status 0 → 1", s509="safe_to_unlatch_connector = 0; dc_output_voltage → battery voltage",
      evfr="505H battery_voltage; 500H requested_dc_output_current = 0 → request", hmi="Connected", exit="Matched and current flowing → D3", tmo="No match within 3 s or battery_voltage outside 30–120 V → error shutdown (E213) → E3",
      flt="Per Protection sheet", ocpp="Charging", req="STM-020, STM-021, STM-022, CHG-012"),
 dict(st="D3", name="Charging (CC / CV / derated)", alias="Charging State (D3); CAN matrix 'D3 charging CC / CV'", entry="D2 complete",
      act="50 ms monitoring loop. I_set = min(requested_dc_output_current, available_dc_output_current, 750 W ÷ V_OUT, derating limit); CV at dc_output_voltage_target_parameter (+2 V / −5 V band); voltage control when 502H ev_voltage_control_option = 1 (answer 510H se_voltage_control_option = 1); derating ≤ 1 change of available_dc_output_current per 20 s; insulation monitoring; current-collapse detector armed; energy metering",
      out="On; Charger_CtrlMode = 0x01 CC / 0x02 CV", s508="ev_supply_equipment_status = 1; ev_supply_equipment_ready = 1; evse_charging_disable = 0; available_dc_output_current per derating", s509="dc_output_voltage, dc_output_current, remaining_charging_time live (≤ 20 ms old); safe_to_unlatch_connector = 0",
      evfr="500H–503H, 505H, 580H–583H", hmi="Charging (with progress); Derated", exit="End of charge (battery_soc = 100 % with scooter stop, < 1 A at 60 V for 1 min, or app stop) → D4 → E1; key ON (stop then CAN off) → D4 at 200 A/s → PAUSE",
      tmo="500H / 501H / 503H / 505H missing 1000 ms → error shutdown (E304) → E3, then PAUSE rules", flt="Per Protection sheet → D4 with the class ramp → E3 or SHUTDOWN", ocpp="Charging (SuspendedEV at 0 A request)",
      req="STM-023 – STM-026, DCO-005 – DCO-021, DCO-025, DCO-026"),
 dict(st="PAUSE", name="Paused (key ON)", alias="Paused State (key ON); CAN matrix 'Key ON: pause'", entry="In D3 / D4 the scooter sets ev_charging_stop_control = 1 or ev_charging_enabled = 0, then its CAN stops (no 500H for 1.2 s) with battery_soc < 100 % and no EV fault; or CAN lost in D3 (after the E304 error shutdown); or restart after a supply loss with the session inside its resume window",
      act="Keep the session (VIN, energy, start time, authentication); start the resume window (10 min, TBC-30); keep transmitting", out="Off (ramped at 200 A/s); Charger_OpReq = 0x02",
      s508="ev_authentication_status = 2 (kept); evse_charging_disable = 1; ev_supply_equipment_status = 0; ev_supply_equipment_ready = 0; ev_supply_equipment_stop_control 1 → 0", s509="safe_to_unlatch_connector = 1 (I < 1 A, V ≤ 60 V)",
      evfr="None (scooter CAN off)", hmi="Paused", exit="500H back: compatibility re-checked, VIN read; same VIN → B3 (no re-authentication, D1 repeated); different VIN or no VIN in 5 s → close the paused session, new session at B2A (I606)",
      tmo="Resume window expired → close the session (end reason 'paused – not resumed'), A", flt="Supply / temperature fault: flags set, resume blocked until cleared", ocpp="SuspendedEV",
      req="FUN-008, SES-001 – SES-006, SES-010"),
 dict(st="D4", name="Ramp-down and output off", alias="De-initializing State (D4); CAN matrix 'D4 ramp-down'", entry="Stop by the scooter, the user, end of charge or a fault (any class)",
      act="ev_supply_equipment_stop_control = 1; available_dc_output_current → 0; ramp ≥ 100 A/s (normal), ≥ 200 A/s (error, key ON); emergency < 1 A in 30 ms; open relays at I < 1 A; discharge to ≤ 60 V within 1 s; weld check 500 ms after opening",
      out="Ramp → off; Charger_OpReq → 0x02; Charger_CtrlMode = 0x03 at end of charge", s508="ev_supply_equipment_stop_control = 1; ev_supply_equipment_status → 0; ev_supply_equipment_ready → 0", s509="safe_to_unlatch_connector = 1 once I < 1 A and V ≤ 60 V",
      evfr="As D3 (none after a key-ON stop)", hmi="Charging → Complete / Paused / Fault", exit="Normal end → E1; key-ON stop → PAUSE; scooter stop then CAN off at 100 % or with an EV fault → A; fault → E3 or SHUTDOWN; weld → SHUTDOWN (E212)",
      tmo="Normal: start ≤ 30 ms (Table 1, Table DD.4); error: start ≤ 100 ms (Table 2); emergency ≤ 30 ms", flt="Weld detected → SHUTDOWN (service)", ocpp="Finishing", req="CHG-014 – CHG-017, STM-026, STM-027, DCO-024"),
 dict(st="E1", name="Complete (connector stays latched)", alias="De-initializing State (E1); CAN matrix 'E1 complete (latched)'", entry="D4 complete after end of charge or app / button stop",
      act="Close the session record; leave the connector latched (no unlock request); wait without a time limit; a new permission starts a top-up (TBC-43)", out="Off; Charger_CtrlMode = 0x03 (charge complete); Charger_OpReq = 0x02",
      s508="evse_charging_disable = 1; ev_supply_equipment_stop_control = 0; request_to_unlock_latch = 0", s509="safe_to_unlatch_connector = 1", evfr="500H–503H, 505H until the scooter unlatches and stops CAN", hmi="Complete",
      exit="No 500H for 1.2 s (key ON or scooter BMS asleep) → A; new permission (ev_charging_enabled 0 → 1) → D1 (top-up)", tmo="None", flt="Supply fault: flags only", ocpp="Finishing → Available",
      req="STM-028, STM-029, FUN-009, SES-007, SES-013, CHG-018"),
 dict(st="E3", name="Error (recoverable)", alias="Fault State: E2 recoverable (state drawing); CAN matrix 'E3'", entry="Error or emergency shutdown with a recoverable cause",
      act="Output off; fault flags held; event logged; recovery counter + 1; wait for the reset condition", out="Off; Charger_OpReq = 0x02",
      s508="charging_system_error = 1 (charger / output) or ev_supply_equipment_malfunction = 1 (supply / internal); ev_supply_equipment_stop_control = 1; status = 0; ready = 0; evse_charging_disable = 1", s509="Matching 50AH fault bit; safe_to_unlatch_connector = 1 once I < 1 A and V ≤ 60 V",
      evfr="Any", hmi="Fault", exit="Cause cleared, a 500H and a 503H with latch = 1 received after entering E3, recoveries < 3 → B4 (charging_system_error → 0); scooter silent 1.2 s → A (or PAUSE after E304, SES-010); non-recoverable → SHUTDOWN",
      tmo="3rd recovery in a session: stay in E3 until the scooter leaves", flt="—", ocpp="Faulted", req="STM-030, CHG-020, SES-009, FLT-001 – FLT-009"),
 dict(st="SHUTDOWN", name="Shutdown (non-recoverable)", alias="Shutdown State; Fault State: E3 non-recoverable (state drawing); CAN matrix 'failed'", entry="Non-recoverable fault from any state (≤ 100 ms); self-test failure; Charger_OpReq = 0x03",
      act="Output off; power module shut down; keep transmitting; app alert; event and CAN trace stored", out="Off; Charger_OpReq = 0x03",
      s508="charging_system_error = 1; ev_supply_equipment_stop_control = 1; status = 0; ready = 0; evse_charging_disable = 1", s509="Matching 50AH fault bit; safe_to_unlatch_connector = 0 after a weld until the EV side is ≤ 60 V, else 1",
      evfr="Any", hmi="Shutdown", exit="Restart with a passing self-test → A (restart causes); service reset from the app → INIT (service causes: weld, 3 insulation trips in 24 h, 3 watchdog resets in 1 h)", tmo="None",
      flt="—", ocpp="Faulted", req="STM-031, FLT-010, FLT-011, PRT-011"),
]

# ------------------------------------------------------------------ Transitions
# (id, from, to, trigger / guard, actions, max latency, requirement)
TRANS = [
 ("T-01", "Power ON", "INIT", "Auxiliary rails up", "Start self-test; CAN off", "—", "STM-001"),
 ("T-02", "INIT", "A", "Self-test passed", "Start 508H–510H, 50AH (100 ms) and 584H–587H (1 s) with standby values", "100 ms", "STM-003, COM-002"),
 ("T-03", "INIT", "SHUTDOWN", "Self-test failed or not finished in 3 s", "E502; keep output off", "100 ms", "STM-002"),
 ("T-04", "A", "B1", "First valid 500H (DLC 8)", "Start handshake timer (6 s)", "100 ms", "STM-006"),
 ("T-05", "A", "SLEEP", "10 min with no CAN frame, schedule due in 5 min, app link or pending fault", "Module off; light off; radio low power", "—", "STM-007"),
 ("T-06", "SLEEP", "A", "Any CAN frame, button, app connection, schedule due", "Module on; light Ready", "100 ms", "STM-008"),
 ("T-07", "A", "UNAV", "Firmware update starts or owner disables the charger", "Block sessions", "1 s", "SWF-002"),
 ("T-08", "UNAV", "INIT / A", "Update finished (reboot) / owner enables", "—", "—", "SWF-002"),
 ("T-09", "B1", "B2", "No active fault; charger temperature below start threshold; supply in range", "—", "100 ms", "STM-009"),
 ("T-10", "B2", "B2A", "control_protocol_number = 1, requested_charging_mode = 1, dc_output_voltage_limit_parameter ≤ 120 V, target ≤ limit", "ev_incompatibility = 0; confirmed_dc_output_voltage_limit = EV limit; available_dc_output_current = min(20 A, 750 W ÷ V)", "1 cycle (100 ms)", "STM-010, STM-011"),
 ("T-11", "B1 / B2", "A", "Handshake not complete 6 s after the first 500H", "charging_system_error = 1 for 2 s; E305 (E306 if incompatible); attempt counter + 1 (max 3 per connection)", "100 ms", "CHG-010, STM-012"),
 ("T-12", "B2A", "B3", "VIN in paired list or owner approval", "ev_authentication_status = 2 Success", "300 ms (paired) / owner", "CNX-008, STM-013, STM-014"),
 ("T-13", "B2A", "A", "60 s without Success", "ev_authentication_status = 1 Failed; I603", "100 ms", "STM-014"),
 ("T-14", "B3", "B4", "503H ev_connector_latch_status = 1", "—", "100 ms", "STM-015"),
 ("T-15", "B3", "A", "No latch 5 s after Success", "charging_system_error = 1; E309", "100 ms", "STM-015"),
 ("T-16", "B4", "D1", "ev_charging_enabled = 1, ev_charging_stop_control = 0, ev_charging_position = 0, no EVSE fault, no hold", "Start D1 tests", "1 s", "STM-016, STM-017"),
 ("T-17", "B4", "B1", "60 s without permission (TBC-31), then latch = 0", "request_to_unlock_latch = 1 with safe_to_unlatch_connector = 1; I604; one more handshake", "100 ms", "SES-011"),
 ("T-18", "D1", "D2", "Short-circuit, polarity and insulation pre-checks passed", "evse_charging_disable = 0; ev_supply_equipment_ready = 1; safe_to_unlatch_connector = 0", "1 cycle", "STM-018, STM-020"),
 ("T-19", "D1", "SHUTDOWN", "3rd failed attempt", "short_circuit_detected = 1 or ev_supply_equipment_malfunction = 1; charging_system_error = 1; E207 / E208 / E211", "100 ms", "STM-019"),
 ("T-20", "D1", "B4", "Permission withdrawn during the tests", "Test voltage off", "100 ms", "STM-018"),
 ("T-21", "D2", "D3", "Output within ±2 V of battery_voltage and current flowing", "ev_supply_equipment_status = 1", "100 ms", "STM-021"),
 ("T-22", "D2", "E3", "No match in 3 s or battery_voltage outside 30–120 V", "Error shutdown; E213", "100 ms", "STM-022"),
 ("T-23", "D3", "D4", "Scooter stop: ev_charging_stop_control = 1 or ev_charging_enabled = 0", "Normal shutdown (≥ 100 A/s; 200 A/s for key ON)", "30 ms", "STM-026"),
 ("T-24", "D3", "D4", "Button or app stop", "Normal shutdown; I601", "30 ms", "SES-007"),
 ("T-25", "D3", "D4", "Error fault (Protection sheet)", "Error shutdown: start ≤ 100 ms, ≥ 200 A/s", "100 ms", "FLT-001"),
 ("T-26", "D3", "D4", "Emergency fault (Protection sheet)", "Output < 1 A in 30 ms; ≤ 60 V in 1 s", "30 ms", "FLT-001, CHG-016"),
 ("T-27", "D4", "E1", "Normal end: I < 1 A, relays open, V ≤ 60 V, no weld", "Session closed; Charger_CtrlMode = 0x03; safe_to_unlatch_connector = 1", "1 s", "STM-027, STM-028"),
 ("T-28", "D4", "PAUSE", "Scooter stopped (key ON) and no 500H for 1.2 s, battery_soc < 100 %, no EV fault", "Keep session; start resume window", "100 ms", "SES-001"),
 ("T-29", "D3 / D4", "E3", "Error or emergency shutdown complete, cause recoverable", "Flags held; recovery counter + 1", "—", "STM-030"),
 ("T-30", "Any", "SHUTDOWN", "Non-recoverable fault or Charger_OpReq = 0x03", "Output off; module shut down; flags; app alert", "100 ms", "FLT-010, FLT-011"),
 ("T-31", "PAUSE", "B3", "500H back, compatible, same VIN as the paused session", "No re-authentication; D1 repeated later", "VIN + 300 ms", "SES-004"),
 ("T-32", "PAUSE", "B2A", "500H back with a different VIN, or no VIN within 5 s", "Close the paused session; new session; I606", "100 ms", "SES-005"),
 ("T-33", "PAUSE", "A", "Resume window (10 min, TBC-30) expired", "Close the session", "—", "SES-003"),
 ("T-34", "E3", "B4", "Cause cleared, 500H present, ev_connector_latch_status = 1, recoveries < 3", "charging_system_error → 0; fault flags cleared", "100 ms", "STM-030, CHG-020, SES-009"),
 ("T-35", "E3", "A / PAUSE", "No 500H for 1.2 s (PAUSE after an E304 CAN loss with a resumable session)", "Close or keep the session", "100 ms", "STM-030, SES-010"),
 ("T-36", "E1", "A", "No 500H for 1.2 s (key ON or scooter BMS asleep)", "Standby values; latch stays under the scooter's control", "100 ms", "STM-029"),
 ("T-37", "E1", "D1", "ev_charging_enabled 0 → 1 with ev_charging_stop_control = 0 (top-up, TBC-43)", "Start D1 tests", "1 s", "SES-013"),
 ("T-38", "B1 – B4", "A", "No 500H for 1.2 s (scooter gone); in B1 also ev_charging_stop_control = 1", "Close the attempt; standby values", "100 ms", "CHG-022"),
 ("T-39", "SHUTDOWN", "INIT", "Restart (restart causes) or service reset from the app (service causes)", "Self-test", "—", "STM-031"),
 ("T-40", "Any energised", "Off (supply loss)", "V_IN < 150 V for 20 ms or bulk collapse", "Output off; session record written; resume rules apply after restart", "20 ms", "STM-032, INP-007"),
 ("T-41", "INIT", "PAUSE", "Self-test passed and an interrupted session is still inside its resume window", "Restore the session context; start transmitting", "100 ms", "INP-007, SES-002"),
 ("T-42", "B4", "B3", "503H ev_connector_latch_status = 0 without an unlock request", "Restart the 5 s latch timer", "100 ms", "PRT-012"),
 ("T-43", "D1 / D2", "E3", "Reversed polarity (E211) or a CAN timeout (E304) before current flows", "Output off; fault flags", "100 ms", "PRT-009, COM-006"),
 ("T-44", "D2", "D4", "Scooter stop or a fault before D3", "Shutdown of the matching class", "30 ms / 100 ms / 30 ms", "STM-026, FLT-001"),
 ("T-45", "D4", "A", "Scooter stopped, then no 500H for 1.2 s with battery_soc = 100 % or an EV fault (no pause)", "Session closed; standby values", "100 ms", "STM-028, CHG-022"),
]

# ------------------------------------------------------------------ Protection (Rev C, LECCS flags)
# (id, flow F#, fault, variable, detection, threshold, tolerance / reset, persistence, reaction time, states, reaction, action, recovery, reset, 508H flag, 50AH bit, OCPP, code, req)
PROT = [
 ("P-01", "F1", "Input overvoltage", "V_IN rms", "Controller ADC (SSR-INP-005)", "> 265 V (TBC-17)", "±1 %; reset < 255 V", "100 ms", "Start ≤ 100 ms after persistence", "All (A: block start)", "Error shutdown", "Ramp ≥ 200 A/s; open relays; module off", "E3", "10 s with V_IN 190–255 V", "ev_supply_equipment_malfunction", "ac_over_voltage", "OverVoltage", "E101", "SYS-INP-005"),
 ("P-02", "F1", "Sustained mains overvoltage (neutral loss)", "V_IN rms", "ADC + MOV", "> 300 V", "±1 %", "10 ms", "Module off ≤ 10 ms", "All", "Emergency shutdown", "PFC and DC-DC off; survive 1 h at 300 V", "E3", "10 s in range", "ev_supply_equipment_malfunction", "ac_over_voltage", "OverVoltage", "E102", "SYS-INP-006"),
 ("P-03", "F2", "Input undervoltage cut-off", "V_IN rms", "Controller ADC", "< 180 V (TBC-03)", "±1 %; reset > 190 V", "1 s", "Start ≤ 100 ms after persistence", "All (A: block start)", "Error shutdown", "Ramp ≥ 200 A/s; open relays", "E3", "10 s above 190 V", "ev_supply_equipment_malfunction", "ac_under_voltage", "UnderVoltage", "E103", "SYS-INP-004"),
 ("P-04", "F2", "Supply derating band", "V_IN rms", "Controller ADC", "180–205 V (TBC-03)", "±1 %; exit > 210 V", "1 s", "Next 20 s step", "D3", "Derate", "Reduce available_dc_output_current (≤ 1 change per 20 s) to keep I_IN and module input within rating", "Auto", "V_IN > 210 V for 20 s", "—", "—", "NoError", "W104", "SYS-INP-003"),
 ("P-05", "F3", "Input current limit", "I_IN rms", "PFC current sense", "> 5.0 A", "±2 %", "1 s", "Reduce power ≤ 1 s", "D3", "Derate", "PFC limits input current; advertise lower current", "Auto", "—", "—", "—", "NoError", "W105", "SYS-INP-009"),
 ("P-06", "F3", "Input overcurrent trip", "I_IN rms", "PFC current sense", "> 5.5 A (TBC-20)", "±2 %", "5 s", "Start ≤ 100 ms", "D2, D3", "Error shutdown", "Ramp ≥ 200 A/s; open relays", "E3", "Next recovery attempt", "ev_supply_equipment_malfunction", "ac_over_current", "OverCurrentFailure", "E110", "SYS-INP-009"),
 ("P-07", "—", "Frequency out of range", "f_IN", "PFC controller", "< 47.5 or > 52.5 Hz", "±0.05 Hz", "1 s", "Start ≤ 1 s", "All", "Error shutdown", "Ramp; open relays", "E3", "10 s in range", "ev_supply_equipment_malfunction", "— (no 50AH bit)", "OtherError", "E106", "SYS-INP-008"),
 ("P-08", "F4", "Supply loss (MCB / RCD trip, outage)", "V_IN, V_BULK", "ADC + PFC", "V_IN < 150 V for 20 ms or bulk collapse", "—", "20 ms", "Output off; record written ≤ 20 ms", "All", "Emergency (supply loss)", "Output off; session record saved; CAN may stop with the aux supply", "Auto", "Restart at power ON; resume rules (SES-004)", "—", "mcb_error (while still powered)", "OtherError", "E111", "SYS-STM-032, SYS-INP-007"),
 ("P-09", "F5", "Supply PE absent / earth fault", "L-PE / N-PE voltage", "PE presence circuit (not in current hardware, TBC-29)", "PE open or V_N-PE > 30 V", "±2 V", "2 s", "Block start", "A, B1 – B4", "Block start", "Do not start; show fault", "Auto", "On recovery", "ev_supply_equipment_malfunction", "earth_fault", "GroundFailure", "E107", "SYS-PRT-017"),
 ("P-10", "F11", "Plug / cord-entry over-temperature", "T_cord-entry", "NTC at terminal block", "Derate ≥ 60 °C; trip ≥ 70 °C", "±3 °C; reset < 50 °C", "5 s", "Derate / stop", "D3 (trip: all)", "Derate → Error shutdown", "Halve input current at 60 °C; stop at 70 °C", "E3", "Auto < 50 °C", "ev_supply_equipment_malfunction", "over_temperature", "HighTemperature", "E108", "SYS-PRT-015"),
 ("P-11", "F10", "Bulk-capacitor overvoltage", "V_BULK", "PFC comparator", "> 430 V", "±2 %", "—", "≤ 10 µs", "All", "Protective", "PFC gate off cycle by cycle; error shutdown if > 100 ms", "E3", "Auto after 1 s", "ev_supply_equipment_malfunction", "rectifier_overload_alarm", "InternalError", "E109", "Derived (SSR-PFC-002)"),
 ("P-12", "F8", "DC overcurrent (control)", "I_OUT vs I_req", "Output current sensor", "> max(1.1 × I_req, I_req + 1 A)", "±0.1 A ±1 %", "1 s", "Start ≤ 100 ms", "D3", "Error shutdown", "Ramp ≥ 200 A/s; open relays", "E3", "Cause gone", "charging_system_error", "dc_over_current", "OverCurrentFailure", "E201", "SYS-PRT-003"),
 ("P-13", "F8", "DC hardware current limit", "I_OUT instantaneous", "Comparator in the DC-DC", "> 26 A peak", "±5 %", "—", "≤ 10 µs (pulse limit)", "D2, D3", "Protective", "Cycle-by-cycle limit; error shutdown if > 100 ms", "E3", "Cause gone", "charging_system_error", "dc_over_current", "OverCurrentFailure", "E202", "SYS-PRT-016"),
 ("P-14", "F6", "DC overvoltage vs target", "V_OUT vs 500H dc_output_voltage_target_parameter", "Output voltage sensor", "> target + 1 %", "±0.3 %", "1 s", "Start ≤ 100 ms after persistence", "D3", "Error shutdown", "Ramp ≥ 200 A/s", "E3", "Cause gone", "charging_system_error", "dc_over_voltage", "OverVoltage", "E203", "SYS-PRT-004"),
 ("P-15", "F6", "DC overvoltage vs EV limit", "V_OUT vs 500H dc_output_voltage_limit_parameter", "Output voltage sensor", "> limit + max(1.5 V, 2 %)", "±0.3 %", "2 s", "Output < 1 A in 30 ms", "D2, D3", "Emergency shutdown", "Open relays; discharge", "E3", "Cause gone", "charging_system_error", "dc_over_voltage", "OverVoltage", "E204", "SYS-PRT-005"),
 ("P-16", "F7", "DC absolute overvoltage", "V_OUT", "Hardware comparator (independent divider)", "> 150 V", "±2 %", "30 ms", "≤ 30 ms", "All", "Emergency shutdown", "Open relays via the safety path; discharge", "SHUTDOWN (restart)", "Restart with passing self-test", "charging_system_error", "dc_over_voltage", "OverVoltage", "E205", "SYS-PRT-006"),
 ("P-17", "F9", "DC undervoltage in transfer", "V_OUT", "Output voltage sensor", "< 0.5 × target while I > 2 A", "±0.3 %", "100 ms", "Start ≤ 100 ms", "D3", "Error shutdown", "Ramp; open relays", "E3", "Cause gone", "charging_system_error", "dc_under_voltage", "UnderVoltage", "E206", "Derived (cable short circuit)"),
 ("P-18", "F18", "Short-circuit test failed (D1)", "V across R3 / test current", "Output voltage and current sensors", "Draft V2: outside 3–15 V across 1000 Ω; the V900 charging flow: current flows at the 58.4 V no-load test (TBC-33)", "±0.1 V", "—", "Abort before D2", "D1", "Block start", "Test voltage off; retry up to 3 times", "SHUTDOWN after the 3rd (restart)", "Restart", "charging_system_error", "short_circuit_detected", "OtherError", "E207", "SYS-PRT-007, SYS-STM-019"),
 ("P-19", "F19", "Insulation pre-check failed (D1)", "R_iso DC+ / DC− to PE", "Built-in insulation measurement (SSR-DCO-006)", "≤ 100 Ω/V (12 kΩ at 120 V)", "±15 %", "≤ 10 s", "Abort before D2", "D1", "Block start", "Do not close relays; retry up to 3 times", "SHUTDOWN after the 3rd (restart)", "Restart", "charging_system_error + ev_supply_equipment_malfunction", "—", "GroundFailure", "E208", "SYS-ISO-007, SYS-STM-019"),
 ("P-20", "F19", "Insulation trip in transfer", "R_iso", "Built-in insulation measurement", "≤ 50 Ω/V (6 kΩ at 120 V)", "±15 %", "≤ 10 s", "Start ≤ 100 ms", "D3", "Error shutdown", "Ramp; open relays", "E3; SHUTDOWN (service) after 3 in 24 h", "Cause gone", "charging_system_error + ev_supply_equipment_malfunction", "—", "GroundFailure", "E209", "SYS-ISO-008"),
 ("P-21", "—", "Reverse current", "I_OUT sign", "Output current sensor", "< −0.5 A", "±0.1 A", "10 ms", "Open relays ≤ 30 ms", "D2, D3", "Emergency shutdown", "Open relays", "SHUTDOWN (restart)", "Restart", "charging_system_error", "—", "PowerSwitchFailure", "E210", "SYS-PRT-008"),
 ("P-22", "—", "Reversed polarity at the connector", "V_EV-side sign", "Voltage sense on the EV side of the relays", "< −5 V", "±0.5 V", "—", "Block closure", "D1, D2", "Block start", "Do not close relays", "E3 (needs re-plug)", "Scooter leaves the bus", "charging_system_error", "—", "OtherError", "E211", "SYS-PRT-009"),
 ("P-23", "—", "Output relay weld", "Connector side vs charger side of each pole", "Voltage sensing both sides", "D1 pre-check: connector side > 10 V with the relays open and the module at the test voltage. D4: charger side within 10 V of a live EV side (> 60 V) 500 ms after opening", "±0.5 V", "500 ms", "Lock off", "D1, D4", "SHUTDOWN", "safe_to_unlatch_connector = 0 until the EV side is ≤ 60 V; app alert", "SHUTDOWN (service)", "Service reset", "charging_system_error + ev_supply_equipment_malfunction", "—", "PowerSwitchFailure", "E212", "SYS-PRT-010, SYS-PRT-011"),
 ("P-24", "—", "No voltage match in D2", "|V_OUT − 505H battery_voltage|", "Output voltage sensor", "> 2 V after 3 s, or battery_voltage outside 30–120 V (TBC-32)", "±0.3 %", "3 s", "Start ≤ 100 ms", "D2", "Error shutdown", "Output off", "E3", "Cause gone", "charging_system_error", "—", "OtherError", "E213", "SYS-STM-022"),
 ("P-25", "F22", "Latch opened under load", "503H ev_connector_latch_status", "CAN", "0 (Unlatched) while I > 1 A", "—", "1 frame", "Output < 1 A ≤ 30 ms after reception", "D2 – D4", "Emergency shutdown", "Open relays", "E3", "Scooter re-latches or leaves", "charging_system_error", "—", "ConnectorLockFailure", "E303", "SYS-PRT-013"),
 ("P-26", "F12", "CAN frame timeout / bus-off", "Rx time of 500H, 501H, 503H, 505H; bus state", "CAN controller", "> 1000 ms since the last frame; bus-off", "±10 ms", "1000 ms", "Start ≤ 100 ms after timeout", "D1 – D4", "Error shutdown", "Ramp ≥ 200 A/s; open relays", "E3, then PAUSE rules (SES-010)", "Frames back", "charging_system_error", "can_comm_fail", "EVCommunicationError", "E304", "SYS-COM-006, SYS-COM-015, SYS-CHG-015"),
 ("P-27", "F14", "Handshake timeout", "Time from the first 500H", "Firmware timer", "> 6 s without a compatible handshake", "±50 ms", "6 s", "No energisation", "B1, B2", "Block start", "charging_system_error = 1 for 2 s; → A; max 3 attempts per connection", "Auto", "Next attempt", "charging_system_error", "—", "EVCommunicationError", "E305", "SYS-CHG-010"),
 ("P-28", "F15", "Incompatible EV", "501H control_protocol_number, 503H requested_charging_mode, 500H dc_output_voltage_limit_parameter", "Firmware", "≠ 1, ≠ 1 (AC requested), > 120 V or Not_Available", "—", "1 cycle", "No energisation", "B2", "Block start", "ev_incompatibility stays 1; keep evaluating (the EV may change values)", "Auto", "Values become compatible", "ev_incompatibility", "—", "EVCommunicationError", "E306", "SYS-CHG-013, SYS-FUN-004"),
 ("P-29", "F13", "EV-reported error", "500H b0.0 – b0.5; 503H ev_charging_error, ac_voltage_error, ev_on_board_charger_error", "Firmware", "Any flag = 1", "—", "1 frame", "Start ≤ 100 ms", "B4 – D3", "Error shutdown", "Ramp ≥ 200 A/s; open relays", "E3", "EV clears its flags", "— (ev_supply_equipment_stop_control = 1 only)", "—", "EVCommunicationError", "E307", "SYS-CHG-019, SYS-FLT-005"),
 ("P-30", "F21", "Current collapse (EV contactor opened / connector pulled)", "I_OUT vs set-point", "Current-collapse comparator (module current, TBC-28)", "I_OUT < 10 % of set-point for > 5 ms (set-point > 2 A)", "±0.1 A", "5 ms", "Output < 1 A ≤ 30 ms", "D3", "Emergency shutdown", "Safety path opens relays; log", "E3 (TBC-47)", "Scooter back with latch = 1, or leaves", "charging_system_error", "—", "EVCommunicationError", "E308", "SYS-PRT-018, SYS-CHG-007"),
 ("P-31", "F17", "Latch not reported", "503H ev_connector_latch_status", "Firmware timer", "≠ 1 for 5 s after Success", "±50 ms", "5 s", "No energisation", "B3", "Block start", "charging_system_error = 1; → A", "Auto", "Next attempt", "charging_system_error", "—", "ConnectorLockFailure", "E309", "SYS-STM-015"),
 ("P-32", "F11", "Power-stage heatsink over-temperature", "T_PFC, T_SR", "NTC on the heat spreader", "Derate ≥ 85 °C; trip ≥ 95 °C", "±2 °C; reset < 80 °C", "5 s", "Derate / stop", "D3 (trip: all)", "Derate → Error shutdown", "Reduce available current; stop at trip", "E3", "Auto < 80 °C", "ev_supply_equipment_malfunction", "over_temperature", "HighTemperature", "E401", "SYS-PRT-014"),
 ("P-33", "F11", "Transformer over-temperature", "T_winding", "NTC on core / winding", "Derate ≥ 110 °C; trip ≥ 125 °C (Class F)", "±2 °C; reset < 100 °C", "5 s", "Derate / stop", "D3 (trip: all)", "Derate → Error shutdown", "As P-32", "E3", "Auto < 100 °C", "ev_supply_equipment_malfunction", "over_temperature", "HighTemperature", "E402", "SYS-PRT-014"),
 ("P-34", "—", "Enclosure surface-temperature model", "T_enclosure (sensor + model)", "NTC on the housing inner wall", "Estimated outer surface ≥ 58 °C", "±2 °C", "60 s", "Derate", "D3", "Derate", "Reduce power so the surface stays ≤ 60 °C (sun, high ambient)", "Auto", "Auto", "—", "—", "HighTemperature (warning)", "W403", "SYS-THM-002, SYS-ENV-007"),
 ("P-35", "F11", "Connector over-temperature", "T_connector", "NTC / PT1000 in the connector", "Derate ≥ 70 °C; trip ≥ 90 °C", "±2 °C; reset < 60 °C", "2 s", "Derate / stop", "D3", "Derate → Error shutdown", "Reduce current linearly to 0 at trip", "E3", "Auto < 60 °C", "charging_system_error", "over_temperature", "HighTemperature", "E404", "SYS-PRT-014, SYS-CBL-012"),
 ("P-36", "—", "Connector temperature sensor fault", "T_connector", "Open / short detection", "< −40 °C or > 150 °C reading", "—", "1 s", "Limit", "All", "Derate", "Cap available current at 10 A", "Auto", "Sensor back in range", "—", "—", "OtherError", "W405", "SSR-CBL-001"),
 ("P-37", "F11", "Charger too hot to start", "Hottest power-stage temperature", "Firmware", "≥ start threshold (heatsink 80 °C, TBC-20)", "±2 °C", "1 s", "Wait", "B1", "Block start", "Wait in B1; re-check every 1 s", "Auto", "Below threshold", "ev_supply_equipment_malfunction", "over_temperature", "HighTemperature", "W406", "SYS-STM-009"),
 ("P-38", "—", "Controller watchdog", "Watchdog refresh", "External hardware watchdog", "Missed refresh", "—", "≤ 100 ms", "Outputs off ≤ 100 ms", "All", "Emergency shutdown", "Safety path opens relays; reboot", "Auto reboot; SHUTDOWN (service) after 3 in 1 h", "Reboot", "charging_system_error", "—", "InternalError", "E501", "SYS-SAF-005"),
 ("P-39", "—", "Power-up self-test failure", "Relay feedback, sensors, insulation measurement, NVM CRC, module link", "Firmware", "Any check fails", "—", "—", "Block sessions", "INIT", "SHUTDOWN", "Output locked off; show fault", "SHUTDOWN (restart)", "Restart with passing self-test", "charging_system_error", "—", "InternalError", "E502", "SYS-SAF-004, SYS-STM-002"),
 ("P-40", "—", "Auxiliary / safety-rail undervoltage", "Aux rails", "Supervisor IC", "< 90 % of nominal", "±2 %", "1 ms", "Relays drop out", "All", "Emergency shutdown", "Relay coils lose supply (fail-safe); the supervisor holds the controller in reset", "Auto (restart through INIT)", "Rails back ≥ 90 %; then the power-on self-test", "ev_supply_equipment_malfunction", "—", "InternalError", "E503", "SYS-SAF-002"),
 ("P-41", "—", "Power-module link lost (II-01)", "Report frames from the module", "Controller", "No valid report for 50 ms (TBC-35)", "—", "50 ms", "Start ≤ 100 ms", "All", "Error shutdown", "Module disables itself after 50 ms without commands", "E3; SHUTDOWN after 3 module restarts", "Link back", "ev_supply_equipment_malfunction", "—", "InternalError", "E310", "SYS-INT-003"),
 ("P-42", "F10", "Power-module fault / rectifier overload", "Module status and fault bits", "Power module", "Any fault bit; overload", "—", "1 report", "Derate, then stop ≤ 100 ms", "All", "Derate → Error shutdown", "Reduce current; stop if it persists", "E3; SHUTDOWN after 3 module restarts", "Module fault clears", "ev_supply_equipment_malfunction", "rectifier_overload_alarm", "InternalError", "E311", "SYS-INT-006"),
 ("P-43", "F23", "User stop (button or app)", "Button / BLE / OCPP command", "Firmware", "Short press or stop command", "Debounce 50 ms", "—", "Start ≤ 30 ms after the debounce", "D3", "Normal shutdown", "Ramp ≥ 100 A/s → E1", "—", "Next start", "ev_supply_equipment_stop_control", "—", "NoError", "I601", "SYS-HMI-004, SYS-SES-007"),
 ("P-44", "—", "App / backend link lost", "BLE / Wi-Fi / OCPP connection", "Connectivity MCU", "No link > 60 s", "—", "60 s", "Continue charging", "All", "Info", "Keep schedule and limits; buffer events", "Auto", "On reconnect", "—", "—", "NoError", "I602", "SYS-CNX-006"),
 ("P-45", "F16", "Authentication failed or not completed", "Paired list / owner approval", "Firmware", "VIN not paired and no approval within 60 s", "—", "60 s", "No energisation", "B2A", "Block start", "ev_authentication_status = 1 Failed; → A", "Auto", "Scooter silent 1.2 s or owner approval", "ev_authentication_status = 1", "—", "NoError", "I603", "SYS-CNX-008, SYS-STM-014"),
 ("P-46", "—", "No permission in B4", "500H ev_charging_enabled", "Firmware timer", "≠ 1 for 60 s with no EVSE hold (TBC-31)", "—", "60 s", "Unlock request", "B4", "Info", "request_to_unlock_latch = 1 with safe_to_unlatch_connector = 1; one more handshake", "Auto", "Scooter leaves", "request_to_unlock_latch = 1", "—", "NoError", "I604", "SYS-SES-011"),
 ("P-47", "—", "Key-ON pause", "500H stop then CAN off", "Firmware", "Stop request followed by 1.2 s without 500H, battery_soc < 100 %", "—", "1.2 s", "—", "D3, D4", "Info", "Enter PAUSE; keep the session", "Auto", "Resume or window expiry", "—", "—", "NoError", "I605", "SYS-SES-001"),
 ("P-48", "—", "Resume rejected", "VIN after a pause", "Firmware", "Different VIN or no VIN within 5 s", "—", "5 s", "—", "PAUSE", "Info", "Close the paused session; new session from B2A", "Auto", "—", "—", "—", "NoError", "I606", "SYS-SES-005"),
 ("P-49", "F20", "EV in the wrong position", "500H ev_charging_position", "Firmware", "1 (Inappropriate_Position)", "—", "1 frame", "No energisation", "B4", "Block start", "Wait", "Auto", "Position = 0", "—", "—", "NoError", "I607", "SYS-STM-016"),
 ("P-50", "—", "EV silent (session end)", "Time since the last 500H", "Firmware timer", "> 1.2 s with the output not energised (not in PAUSE)", "±10 ms", "1.2 s", "—", "B1 – B4, D1, E1, E3", "Info", "Return to A; keep the last code", "Auto", "—", "—", "—", "NoError", "—", "SYS-CHG-022"),
]
PROT_HDR = ["ID", "Flow F#", "Fault", "Monitored variable", "Detection", "Threshold", "Tolerance / reset", "Persistence", "Reaction time", "Active in states",
            "Reaction class", "Action", "Recovery", "Reset condition", "508H flag", "50AH bit", "OCPP error code", "Code", "Requirement"]

# ------------------------------------------------------------------ user texts for the error codes
ERRTXT = {
 "E101": ("Mains voltage too high", "Charging stops and restarts when the mains is normal. If it repeats, have the house wiring checked."),
 "E102": ("Mains voltage far too high (neutral fault)", "Switch off the socket and call an electrician."),
 "E103": ("Mains voltage too low", "Charging restarts when the mains recovers. Avoid long extension cords."),
 "W104": ("Low mains: charging slower", "No action. Charging continues at reduced power."),
 "W105": ("Input current limited", "No action."),
 "E106": ("Mains frequency out of range", "Charging restarts automatically. If on a generator, check its frequency."),
 "E107": ("Socket earth missing", "Use an earthed socket. Call an electrician."),
 "E108": ("Plug or socket too hot", "Check the plug fits tightly; do not use adaptors or extension cords."),
 "E109": ("Internal power fault", "Charging restarts automatically. If it repeats, contact service."),
 "E110": ("Input current too high", "Charging restarts automatically. If it repeats, contact service."),
 "E111": ("Power cut", "Charging resumes when power returns."),
 "E201": ("Output current fault", "Charging restarts automatically. If it repeats, contact service."),
 "E202": ("Output current limit hit", "Check the cable and connector for damage."),
 "E203": ("Output voltage above the scooter's target", "Charging restarts automatically. If it repeats, contact service."),
 "E204": ("Output voltage above the scooter's limit", "Charging restarts automatically. If it repeats, contact service."),
 "E205": ("Output voltage far too high", "Charger switched off for safety. Unplug the charger from the mains and plug it in again. If it repeats, contact service."),
 "E206": ("Output voltage collapsed", "Check the cable and connector for damage."),
 "E207": ("Short circuit in cable or connector", "Do not use. Inspect the cable and connector; restart the charger. Contact service if it repeats."),
 "E208": ("Insulation fault before charging", "Do not use. Check cable, connector and scooter inlet for water or damage; restart the charger."),
 "E209": ("Insulation fault while charging", "Check cable, connector and scooter inlet for water or damage."),
 "E210": ("Reverse current", "Charger switched off for safety. Restart the charger; contact service if it repeats."),
 "E211": ("Wrong polarity at the connector", "Contact service: cable or connector is mis-wired."),
 "E212": ("Output relay stuck", "Charger locked for safety. Contact service."),
 "E213": ("Could not match the battery voltage", "Charging retries automatically. If it repeats, contact service."),
 "E303": ("Connector unlatched while charging", "Charging stopped. Re-plug and make sure the connector clicks in."),
 "E304": ("Scooter communication lost", "Check the connector is fully inserted. Charging resumes if the same scooter reconnects within the resume window."),
 "E305": ("Scooter did not respond", "Unplug and re-plug. If it repeats, the scooter may not be supported."),
 "E306": ("Scooter not compatible", "This scooter cannot be charged with this charger (see the compatibility list)."),
 "E307": ("Scooter reported a fault", "See the scooter's display. Charging restarts when the scooter clears its fault."),
 "E308": ("Charging current stopped suddenly", "Do not pull the connector while charging. Charging restarts automatically."),
 "E309": ("Connector did not latch", "Re-plug the connector firmly."),
 "E310": ("Internal communication fault", "Charging restarts automatically. If it repeats, contact service."),
 "E311": ("Power module fault", "Charging restarts automatically. If it repeats, contact service."),
 "W403": ("Charger warm: charging slower", "No action. Shade the charger from direct sun if possible."),
 "E401": ("Charger too hot", "Charging restarts when it cools. Keep the fins free and shaded."),
 "E402": ("Charger too hot", "Charging restarts when it cools. Keep the fins free and shaded."),
 "E404": ("Connector too hot", "Check the connector for dirt or damage; contact service if it repeats."),
 "W405": ("Connector sensor fault: charging slower", "Contact service."),
 "W406": ("Charger cooling down before start", "No action. Charging starts when it has cooled."),
 "E501": ("Controller restarted", "No action. Contact service if it repeats."),
 "E502": ("Self-test failed", "Unplug the charger from the mains and plug it in again. Contact service if it repeats."),
 "E503": ("Internal supply fault", "Contact service if it repeats."),
 "I601": ("Charging stopped by you", "—"),
 "I602": ("App / network offline", "Charging continues. Reconnect the app."),
 "I603": ("Scooter not authorised", "Approve the scooter in the app or pair it."),
 "I604": ("Scooter did not start charging", "Check the scooter: key OFF, no fault. Re-plug to try again."),
 "I605": ("Paused (scooter key ON)", "Turn the key OFF to resume."),
 "I606": ("New scooter detected", "The paused session was closed; the new scooter needs authorisation."),
 "I607": ("Scooter not in charging position", "Park the scooter as required by its manual."),
}

# ------------------------------------------------------------------ parameter register
# (id, group, parameter, value, unit, tolerance, source, set by, requirement, TBC)
P = []
def par(g, n, v, u, tol="", src="V900 design", by="Fixed (firmware)", req="", tbc=""):
    P.append((f"PAR-{len(P) + 1:03d}", g, n, v, u, tol, src, by, req, tbc))
par("Ratings", "Rated output power (available_dc_output_power = 15 × 50 W)", 750, "W", "+2 %", "Design decision Dec 2026", "Fixed", "DCO-003, DCO-026", "TBC-01")
par("Ratings", "Rated output voltage (rated_dc_output_voltage)", 120.0, "V", "", "IS 17017-2-7", "Fixed", "DCO-001")
par("Ratings", "Output voltage range", "30 – 120", "V", "", "Rev B", "Fixed", "DCO-001", "TBC-19")
par("Ratings", "Maximum output current (available_dc_output_current at ≤ 37.5 V)", 20.0, "A", "", "Rev B", "Fixed", "DCO-002")
par("Ratings", "Full-power voltage (750 W ÷ 20 A)", 37.5, "V", "", "Calculated", "Fixed", "DCO-003")
par("Supply", "Full-power supply range", "205 – 264", "V AC", "±1 %", "V900 charging flow", "Fixed", "INP-002", "TBC-03")
par("Supply", "Derating band", "180 – 205", "V AC", "±1 %", "V900 charging flow", "Fixed", "INP-003, P-04", "TBC-03")
par("Supply", "Undervoltage cut-off / persistence / reset", "< 180 / 1 s / > 190 for 10 s", "V AC", "±1 %", "V900 charging flow", "Fixed", "INP-004, P-03", "TBC-03")
par("Supply", "Overvoltage cut-off / persistence / reset", "> 265 / 100 ms / < 255 for 10 s", "V AC", "±1 %", "V900 Idle state (< 265 V)", "Fixed", "INP-005, P-01", "TBC-17")
par("Supply", "Sustained overvoltage (neutral loss) / reaction", "> 300 / 10 ms", "V AC", "±1 %", "Rev B", "Fixed", "INP-006, P-02")
par("Supply", "Frequency range / persistence", "47.5 – 52.5 / 1 s", "Hz", "±0.05 Hz", "Rev B", "Fixed", "INP-008, P-07")
par("Supply", "Input current limit / trip", "5.0 / 5.5 for 5 s", "A rms", "±2 %", "6 A plug at ≤ 83 %", "Fixed", "INP-009, P-05, P-06", "TBC-20")
par("Supply", "Supply-loss detection", "< 150 V for 20 ms", "V AC", "", "Derived", "Fixed", "STM-032, P-08")
par("Supply", "Restart band and delay after a supply event", "190 – 255 / 10 s", "V AC / s", "", "Rev B", "Fixed", "INP-007")
par("CAN", "Bit rate / sample point", "500 / 72.5 – 87.5", "kbit/s / %", "", "Draft V2 FF.1", "Fixed", "COM-001")
par("CAN", "Cycle of 508H, 509H, 510H, 50AH", 100, "ms", "±10 ms", "Draft V2 Figure FF.1", "Fixed", "COM-002, COM-013", "TBC-21")
par("CAN", "Cycle of 584H – 587H", 1000, "ms", "±50 ms", "Draft V2", "Fixed", "COM-004, COM-013")
par("CAN", "EV frame timeout (500H, 501H, 503H, 505H) in D1 – D4", 1000, "ms", "±10 ms", "Draft V2 FF.1", "Fixed", "COM-006, P-26")
par("CAN", "Session close: no 500H, output not energised", 1.2, "s", "±10 ms", "V900", "Fixed", "CHG-022, P-50")
par("CAN", "First 500H → B1", 100, "ms", "max", "V900", "Fixed", "STM-006")
par("CAN", "TX latency after a state change or a fault (next transmitted frame)", 120, "ms", "max", "Timing_Budget TB-17, TB-18", "Fixed", "STM-034, COM-009")
par("CAN", "Handling of received 500H / 503H", 5, "ms", "max", "Timing_Budget", "Fixed", "SSR-FW-010", "TBC-50")
par("CAN", "Bus occupancy when alone (no ACK)", 10, "%", "max", "Derived", "Fixed", "COM-014", "TBC-41")
par("States", "Self-test time", 3, "s", "max", "Derived", "Fixed", "STM-001")
par("States", "INIT → A", 100, "ms", "max", "Derived", "Fixed", "STM-003")
par("States", "Idle time to SLEEP", 10, "min", "", "V900 proposal", "Factory / app", "STM-007", "TBC-38")
par("States", "SLEEP → A", 100, "ms", "max", "Derived", "Fixed", "STM-008")
par("States", "Handshake (compatibility) timeout from the first 500H", 6, "s", "±50 ms", "Draft V2 EE.3.2", "Fixed", "CHG-010, P-27")
par("States", "Handshake attempts per connection", 3, "count", "", "Rev B CHG-020", "Factory", "P-27", "TBC-20")
par("States", "charging_system_error hold after a failed attempt", 2, "s", "", "Derived (≥ 20 frames)", "Fixed", "P-27")
par("States", "Authentication timeout", 60, "s", "±1 s", "Draft V2 6.4.7.3, EE.3.2", "Fixed", "CNX-008, STM-014", "TBC-16")
par("States", "VIN check time after the last VIN frame", 300, "ms", "max", "Derived", "Fixed", "STM-013")
par("States", "Paired-VIN list size", 10, "VINs", "min", "V900 proposal", "App", "CNX-008", "TBC-42")
par("States", "Latch timeout (B3)", 5, "s", "±50 ms", "V900", "Fixed", "STM-015, P-31")
par("States", "Permission timeout (B4, no EVSE hold)", 60, "s", "±1 s", "V900 proposal", "Factory", "SES-011, P-46", "TBC-31")
par("States", "Start after the schedule time", 1, "s", "max", "Derived", "Fixed", "STM-017")
par("States", "D1 attempts", 3, "count", "", "V900 charging flow", "Fixed", "STM-018")
par("States", "D1 test duration per attempt", 10, "s", "max", "Rev B", "Fixed", "STM-018")
par("States", "Short-circuit test voltage across 1000 Ω (Draft V2) / V900 flow no-load test voltage", "3 – 15 / 58.4", "V", "", "Draft V2 DD.3.4 / the V900 charging flow", "Fixed", "PRT-007, P-18", "TBC-33")
par("States", "D2 voltage match tolerance / time-out", "±2 / 3", "V / s", "", "V900 charging flow (±x V in y s)", "Fixed", "STM-021, STM-022, P-24", "TBC-32")
par("States", "D2: ev_supply_equipment_status = 1 after current flow", 100, "ms", "max", "Derived", "Fixed", "STM-021")
par("States", "D3 monitoring loop", 50, "ms", "max", "V900 charging flow", "Fixed", "STM-023")
par("States", "509H value age", 20, "ms", "max", "Derived", "Fixed", "STM-025")
par("States", "Power-limit loop", 10, "ms", "max", "Derived", "Fixed", "DCO-026")
par("States", "End of charge: current / voltage / time", "< 1 A at 60 V for 1 min", "—", "", "V900 charging flow", "Fixed", "STM-028", "TBC-48")
par("States", "Safe to unlatch: current / voltage", "< 1 / ≤ 60", "A / V", "", "Draft V2 EE.3.5; the V900 charging flow", "Fixed", "CHG-018", "TBC-34")
par("States", "Resume window (PAUSE)", 10, "min", "", "V900 proposal", "Factory / app", "SES-003", "TBC-30")
par("States", "VIN wait after the scooter returns from PAUSE", 5, "s", "", "V900 proposal", "Fixed", "SES-005", "TBC-30")
par("States", "Error recoveries (E3 → B4) per session", 3, "count", "", "Rev B CHG-020", "Factory", "SES-009", "TBC-20")
par("States", "Non-recoverable fault → SHUTDOWN", 100, "ms", "max", "V900 state machine", "Fixed", "FLT-011")
par("Output", "Current accuracy", "±0.5 A or ±5 %", "—", "", "Draft V2 Table BB.1", "Fixed", "DCO-005")
par("Output", "Current at Ireq = 0", 0.2, "A", "max", "Draft V2 Table BB.1", "Fixed", "DCO-006")
par("Output", "Ramp up / normal down / error down / key-ON down", "≥ 20 / ≥ 100 / ≥ 200 / 200", "A/s", "", "Draft V2 BB.4; the V900 charging flow", "Fixed", "DCO-010 – DCO-012, STM-026")
par("Output", "CV band around dc_output_voltage_target_parameter", "+2 / −5", "V", "", "Draft V2 BB.5", "Fixed", "STM-024")
par("Output", "available_dc_output_current changes", "≤ 1 per 20", "s", "", "Draft V2 EE.5", "Fixed", "DCO-021")
par("Output", "Normal shutdown start / error shutdown start / emergency", "≤ 30 ms / ≤ 100 ms / < 1 A in 30 ms", "—", "", "Draft V2 Tables 1, 2, DD.4; 6.4.10.4; Timing_Budget", "Fixed", "CHG-014 – CHG-016", "TBC-49")
par("Output", "Output ≤ 60 V after shutdown", 1, "s", "max", "Draft V2 6.4.10.4", "Fixed", "DCO-024")
par("Protection", "OV vs target / persistence", "target + 1 % / 1 s", "—", "±0.3 %", "Draft V2 6.4.9", "Fixed", "PRT-004, P-14")
par("Protection", "OV vs EV limit / persistence", "limit + max(1.5 V, 2 %) / 2 s", "—", "±0.3 %", "Draft V2 6.4.9", "Fixed", "PRT-005, P-15")
par("Protection", "Absolute OV / persistence", "150 / 30 ms", "V", "±2 %", "Draft V2 6.4.9", "Fixed", "PRT-006, P-16")
par("Protection", "OC control threshold / persistence", "max(1.1 × I_req, I_req + 1 A) / 1 s", "—", "±0.1 A ±1 %", "Rev B", "Fixed", "PRT-003, P-12")
par("Protection", "Hardware current limit", 26, "A peak", "±5 %", "Rev B", "Fixed", "PRT-016, P-13")
par("Protection", "DC undervoltage in transfer", "< 0.5 × target, I > 2 A, 100 ms", "—", "", "Rev B", "Fixed", "P-17")
par("Protection", "Reverse current / persistence", "−0.5 / 10 ms", "A", "±0.1 A", "Rev B", "Fixed", "PRT-008, P-21")
par("Protection", "Current collapse", "< 10 % of set-point for 5 ms (set-point > 2 A)", "—", "±0.1 A", "Rev B", "Fixed", "PRT-018, P-30", "TBC-28")
par("Protection", "Insulation pre-check / trip / response", "100 / 50 Ω/V / ≤ 10 s", "—", "±15 %", "Rev B", "Fixed", "ISO-007, ISO-008", "TBC-05")
par("Protection", "Relay weld detection", "> 10 V across an open pole 500 ms after opening", "—", "±0.5 V", "Rev B", "Fixed", "PRT-010, P-23")
par("Protection", "Insulation trips to SHUTDOWN", "3 in 24 h", "—", "", "Rev B", "Fixed", "FLT-010")
par("Protection", "Watchdog / resets to SHUTDOWN", "≤ 100 ms / 3 in 1 h", "—", "", "Rev B", "Fixed", "SAF-005, FLT-010")
par("Temperature", "Heatsink derate / trip / reset", "85 / 95 / 80", "°C", "±2 °C", "Rev B", "Fixed", "PRT-014, P-32", "TBC-08")
par("Temperature", "Transformer derate / trip / reset", "110 / 125 / 100", "°C", "±2 °C", "Rev B (Class F)", "Fixed", "PRT-014, P-33")
par("Temperature", "Connector derate / trip / reset", "70 / 90 / 60", "°C", "±2 °C", "Rev B", "Fixed", "PRT-014, P-35")
par("Temperature", "Cord entry derate / trip / reset", "60 / 70 / 50", "°C", "±3 °C", "Rev B", "Fixed", "PRT-015, P-10")
par("Temperature", "Start threshold (heatsink) in B1", 80, "°C", "±2 °C", "V900 charging flow (high temperature → wait)", "Factory", "STM-009, P-37", "TBC-20")
par("Temperature", "Enclosure surface model derate", 58, "°C", "±2 °C", "Rev B", "Fixed", "THM-002, P-34")
par("Internal", "Command period controller → module", 10, "ms", "max", "Proposal", "Fixed", "INT-001", "TBC-35")
par("Internal", "Protection task period", 1, "ms", "max", "Timing_Budget", "Fixed", "FLT-012", "TBC-50")
par("Internal", "Module hardware disable / relay opening", "≤ 2 / ≤ 15", "ms", "", "Timing_Budget", "Fixed", "SSR-CTL-008, SSR-CTL-009", "TBC-50")
par("Internal", "Auxiliary hold-up after mains loss", 60, "ms", "min", "Timing_Budget TB-21", "Fixed", "SSR-AUX-004", "TBC-50")
par("Internal", "Report period module → controller", 5, "ms", "max", "Rev B TBC-28", "Fixed", "INT-002", "TBC-35")
par("Internal", "Link timeout (both directions)", 50, "ms", "", "Proposal", "Fixed", "INT-003", "TBC-35")
par("Logging", "Session records / RTC drift / CAN trace", "500 / ≤ 2 min per month / 60 s", "—", "", "Rev B; derived", "Fixed", "MTR-002, LOG-004, LOG-005", "TBC-44")

# ------------------------------------------------------------------ status light (HMI)
# (indication, colour, pattern, timing, states, app text)
HMI = [
 ("Starting up", "White", "Sweep around the ring", "1 s per turn", "INIT", "Starting"),
 ("Ready", "Green", "Steady, dim (20 %)", "—", "A", "Ready"),
 ("Sleep", "Green", "Single short blink", "50 ms every 5 s", "SLEEP", "Ready (sleep)"),
 ("Supply fault", "Amber", "Blink", "1 Hz", "A, B1 with a supply fault", "Mains problem: <text of the code>"),
 ("Connected", "Blue", "Breathing", "2 s period", "B1, B2, B3, D1, D2", "Connecting"),
 ("Waiting for approval", "Blue", "Fast breathing", "0.5 s period", "B2A with an unknown VIN", "New scooter: approve?"),
 ("Waiting for scooter", "Blue", "Steady", "—", "B4 without permission", "Waiting for scooter"),
 ("Scheduled", "Cyan", "Steady", "—", "B4 with a schedule hold", "Scheduled: starts at hh:mm"),
 ("Charging", "Blue", "Chase; lit segments = battery_soc", "1 s per step", "D3", "Charging: SoC, kW, time left"),
 ("Derated", "Amber", "Chase; lit segments = battery_soc", "1 s per step", "D3 with derating active", "Charging (reduced power): reason"),
 ("Paused", "Blue", "Slow blink", "2 s on / 2 s off", "PAUSE", "Paused: turn the key OFF to resume"),
 ("Complete", "Green", "Steady, bright", "—", "E1", "Complete: kWh, duration"),
 ("Fault", "Red", "Blink code: n blinks = code group (1 supply, 2 output, 3 scooter / CAN, 4 temperature, 5 internal)", "n × 0.3 s, pause 2 s", "E3", "Fault: code and text, auto-retry"),
 ("Shutdown", "Red", "Fast blink", "4 Hz", "SHUTDOWN", "Charger stopped: code, text, 'Contact service' for service causes"),
 ("Updating / Disabled", "White / Amber", "Pulse / steady", "1 s / —", "UNAV", "Updating / Disabled by owner"),
 ("Pairing mode", "Purple", "Breathing", "1 s period", "Button held ≥ 5 s (TBC-16)", "Pairing"),
]
BUTTON = [("Short press (< 2 s) in B4", "Start now (overrides the schedule for this session)"), ("Short press in D3", "Stop (normal shutdown, I601) → E1"),
          ("Long press ≥ 5 s in A", "Pairing mode for 2 min (TBC-16)"), ("Press in E3 / SHUTDOWN", "Shows the fault code again; no reset (service reset is in the app)")]

# ------------------------------------------------------------------ new test cases (TCS sheet)
TCS_NEW = [
 ("TC-STM-01", "Power-on, self-test and idle transmission (INIT, A)", "DVT", "T", "Scooter simulator (CANoe, DBC LECCS-V900-1.1); fault injection on sensors, relays, NVM", "Power on; inject each self-test failure; measure time to the first frame and the standby values", "Self-test ≤ 3 s; first frames ≤ 100 ms after it; every standby value as the States sheet; any failure → SHUTDOWN (E502), no frame before the end of INIT", "Internal"),
 ("TC-STM-02", "Detection and compatibility (B1, B2)", "DVT", "T", "Scooter simulator", "Start the scooter's CAN; vary control_protocol_number, requested_charging_mode, voltage limit/target, temperature; stop answering", "B1 ≤ 100 ms after the first 500H; compatible values set in one cycle; incompatible → ev_incompatibility = 1, E306, never auth Failed; 6 s → E305; max 3 attempts", "Internal"),
 ("TC-STM-03", "VIN authentication (B2A)", "DVT", "T", "Scooter simulator; owner app", "Paired VIN; unknown VIN with approval / refusal / no answer; invalid characters", "Paired: Success ≤ 300 ms after the VIN; unknown: app request, 60 s → Failed (I603); status values 0 → 3 → 2 / 1", "Internal"),
 ("TC-STM-04", "Latch and permission (B3, B4)", "DVT", "T", "Scooter simulator", "Delay the latch; delay / withhold permission; schedule hold; wait request (V1 signal); ev_charging_position = 1", "Latch 5 s → E309; permission → D1 ≤ 1 s; 60 s → request_to_unlock_latch = 1 (I604); timer held during EVSE holds", "Internal"),
 ("TC-STM-05", "Safety check (D1)", "DVT", "T", "R3 1000 Ω ±5 % with S3; insulation fault box; polarity reversal", "Run D1 with S3 open / closed, R_iso above / below threshold, reversed polarity; 3 consecutive failures", "S3 closed: stay in D1, short_circuit_detected = 1 after the 3rd, SHUTDOWN; test voltage 3–15 V across R3; insulation / polarity blocked", "Internal / NABL"),
 ("TC-STM-06", "Start of energy transfer (D2)", "DVT", "T", "Battery emulator 30–120 V; scooter simulator", "Vary battery_voltage and its offset to the real pack; delay the contactor", "Same-cycle flag changes; match ±2 V before current; status = 1 ≤ 100 ms after current; no match in 3 s → E213", "Internal"),
 ("TC-STM-07", "Charging control (D3)", "DVT", "T", "Battery emulator; scooter simulator; power analyser", "CC at 5 / 10 / 20 A; CV with and without voltage control option; supply 180–264 V; temperature derating", "I = min(request, available, 750 W ÷ V, derating) within Table BB.1; CV band +2 / −5 V; 509H ≤ 20 ms old; ≤ 1 change per 20 s", "Internal"),
 ("TC-STM-08", "End of charge and complete (D4, E1)", "DVT", "T", "Scooter simulator", "BMS stop at 100 %; < 1 A at 60 V for 1 min; app stop; key ON after E1; new permission in E1", "Normal stop starts ≤ 30 ms and reaches < 1 A within Iro/20 s at 20 A and 1.5 A; ramp ≥ 100 A/s; flags per States sheet; request_to_unlock_latch stays 0; latched until key ON; A 1.2 s after CAN stops; top-up from E1", "Internal"),
 ("TC-STM-09", "Sleep and wake-up", "DVT", "T", "Scooter simulator; power analyser", "Idle 10 min; wake by CAN frame, button, app, schedule", "SLEEP after 10 min; standby frames continue; wake ≤ 100 ms; standby power within INP-014", "Internal"),
 ("TC-STM-10", "SHUTDOWN, restart and supply loss", "DVT", "T", "Fault injection; programmable AC source", "Inject each non-recoverable fault in each state; power-cycle; service reset; supply loss in D3", "SHUTDOWN ≤ 100 ms; CAN continues with charging_system_error = 1; exit only as specified; record written ≤ 20 ms on supply loss", "Internal"),
 ("TC-SES-01", "Key-ON pause and resume", "DVT", "T", "Scooter simulator (key ON/OFF script); second scooter VIN", "Key ON in D3; key OFF after 1 / 9 / 11 min; return with a different VIN; CAN dropout without a stop", "PAUSE entered; same VIN → B3 without re-auth and D1 repeated; different VIN → new session (I606); window expiry → A; one session record", "Internal"),
 ("TC-SES-02", "Schedule, button and app start / stop", "DVT", "D", "Owner app; scooter simulator", "Schedule a start; start now by button and by app; stop by button and by app", "Hold shown as Scheduled; start ≤ 1 s after the schedule; override for this session only; stop → E1 (I601), latched", "Internal"),
 ("TC-COM-04", "CAN robustness and invalid data", "DVT", "T", "CAN stress tool; scooter simulator", "Charger alone on the bus; bus-off; DLC ≠ 8; Not_Available values; out-of-range requests; jitter measurement", "No bus-off alone; ≤ 10 % occupancy; error-active ≤ 1 s after the first ACK; invalid frames ignored; requests limited to ratings; cycle 100 ± 10 ms", "Internal"),
 ("TC-FLT-01", "Fault reactions, flags, recovery and priority", "DVT", "T", "Fault injection for every Protection row; scooter simulator", "Inject each fault in each state where it is active; clear it; repeat 3 times. Inject pairs of conditions in the same cycle (fault + stop, permission + timeout, hold + start command, supply fault + resume)", "Reaction class, time, flags, code and recovery exactly as the Protection sheet; 3rd recovery → stays in E3; simultaneous conditions resolved in the rank order of the States sheet; protection task ≤ 1 ms", "Internal"),
 ("TC-INT-02", "Controller ↔ power-module interface", "DVT", "T", "Module interface analyser; fault injection", "Check command and report periods; break the link both ways; inject module faults", "Commands ≤ 10 ms, reports ≤ 5 ms; module output off 50 ms after the last command; controller E310 after 50 ms; E311 on module faults", "Internal"),
 ("TC-LOG-01", "Session records, counters and fault log", "DVT", "D", "Owner app; CSV export", "Run sessions with pauses, recoveries and faults; export", "Every field of LOG-001 present and correct; counters increment; CAN trace of 60 s stored before each fault", "Internal"),
 ("TC-MFG-01", "End-of-line test and traceability", "PVT", "I", "EOL station; golden sample", "Run the EOL sequence on 30 pilot units", "All steps executed and logged; ≤ 180 s; serial in 584H/585H; labels and QR traceable; debug locked", "Production"),
 ("TC-PRD-01", "Product-level checks (charge time, first use, pairing, cost)", "PVT", "T", "Bundled scooter; 3 first-time users; cost model", "Charge 20 → 100 % at 230 V, 25 °C; first-use and pairing by users without instructions; cost review", "≤ 3.5 h; plug-in-and-charge works; pairing ≤ 2 min; cost within the target", "Internal"),
]

# ------------------------------------------------------------------ new DV tests
DV_NEW = [
 ("DV-STM-01", "Power-on, idle, sleep and standby frames", "ED", "TC-STM-01", "Internal TP-STM-01; CANoe with DBC LECCS-V900-1.1", "Self-test ≤ 3 s; standby frames per States sheet from power ON; SLEEP / wake per STM-007/008", "FW Eng",
  ["FUN-010", "STM-001", "STM-002", "STM-003", "STM-004", "STM-005", "STM-006", "STM-007", "STM-008", "STM-033", "STM-034"]),
 ("DV-STM-02", "Handshake, authentication, latch and permission (B1 – B4)", "EDP", "TC-STM-02", "Internal / NABL; scooter simulator", "All B1 – B4 transitions, values and timeouts as the Transitions sheet", "FW Eng",
  ["STM-009", "STM-010", "STM-011", "STM-012", "STM-013", "STM-014", "STM-015", "STM-016", "STM-017", "SES-011", "SES-012"]),
 ("DV-STM-03", "Safety check and start (D1, D2)", "EDP", "TC-STM-05", "Internal / NABL; R3 1000 Ω with S3", "D1 per DD.3.4; 3 attempts; D2 match ±2 V before current", "Test Eng",
  ["STM-018", "STM-019", "STM-020", "STM-021", "STM-022"]),
 ("DV-STM-04", "Charging control and end of charge (D3, D4, E1)", "EDP", "TC-STM-07", "Internal; battery emulator", "Control limits, CV band, 509H freshness, end-of-charge values, connector stays latched", "Test Eng",
  ["STM-023", "STM-024", "STM-025", "STM-026", "STM-027", "STM-028", "STM-029", "FUN-009", "SES-013", "DCO-025", "DCO-026"]),
 ("DV-STM-05", "Fault handling, E3 recovery and SHUTDOWN", "EDP", "TC-FLT-01", "Internal; fault injection", "Every Protection row: class, time, flags, code, recovery; SHUTDOWN entry ≤ 100 ms and exit rules", "FW Eng",
  ["STM-030", "STM-031", "STM-032", "STM-035", "SES-009", "FLT-001", "FLT-002", "FLT-003", "FLT-004", "FLT-005", "FLT-006", "FLT-007", "FLT-008", "FLT-010", "FLT-011", "FLT-012"]),
 ("DV-SES-01", "Key-ON pause and resume", "ED", "TC-SES-01", "Internal; scooter simulator with key script", "Pause / resume / new VIN / window expiry as SES-001 – SES-006, SES-010", "FW Eng",
  ["FUN-008", "SES-001", "SES-002", "SES-003", "SES-004", "SES-005", "SES-006", "SES-010"]),
 ("DV-SES-02", "Schedule, button and app start / stop", "ED", "TC-SES-02", "Internal; owner app", "Hold, override and stop behave as SES-007 / SES-008", "Test Eng", ["SES-007", "SES-008"]),
 ("DV-COM-04", "CAN robustness, invalid data and timing", "ED", "TC-COM-04", "Internal; CAN stress tool", "No bus-off alone; invalid data handled; jitter within COM-013", "FW Eng",
  ["COM-011", "COM-012", "COM-013", "COM-014", "COM-015", "COM-016", "COM-018"]),
 ("DV-INT-02", "Controller ↔ power-module interface", "ED", "TC-INT-02", "Internal; interface analyser", "Periods, timeouts and fault handling as INT-001 – INT-006", "HW Eng",
  ["INT-001", "INT-002", "INT-003", "INT-004", "INT-005", "INT-006"]),
 ("DV-LOG-01", "Records, counters, fault log and CAN trace", "D", "TC-LOG-01", "Internal; owner app", "Fields, counters, export and trace as LOG-001 – LOG-005", "FW Eng",
  ["LOG-001", "LOG-002", "LOG-003", "LOG-004", "LOG-005", "FLT-009"]),
 ("DV-MFG-01", "End-of-line test and traceability", "P", "TC-MFG-01", "Production; EOL station", "EOL sequence complete ≤ 180 s; traceability; debug locked", "Mfg Eng",
  ["MFG-001", "MFG-002", "MFG-003", "MFG-004", "MFG-005", "COM-017"]),
 ("DV-PRD-01", "Charge time, first use and pairing", "P", "TC-PRD-01", "Internal; bundled scooter; users", "≤ 3.5 h 20 → 100 %; plug-in-and-charge; pairing ≤ 2 min; cost target", "Systems Eng",
  ["PRD-004", "PRD-006", "PRD-008"]),
]
DV_ADD = {  # existing DV tests: requirements added in Rev C
    "DV-SYS-01": ["PRD-001", "PRD-002", "PRD-003", "PRD-007"], "DV-REL-01": ["PRD-005"], "DV-HMI-01": ["HMI-001"],
}
DV_ACC = {  # existing DV tests: acceptance text for 750 W / Rev C
    "DV-ELE-01": "750 W at 205, 230 and 264 V; ≥ 600 W at 180 V with I_IN ≤ 5.0 A (TBC-03); 47.5–52.5 Hz without trip",
    "DV-ELE-06": "Trip / restart per Protection P-01 – P-08 (±1 %): OV > 265 V 100 ms, UV < 180 V 1 s, restart after 10 s in 190–255 V; no damage after 300 V for 1 h",
    "DV-ELE-07": "30–120 V; 0–20 A continuous at 40 °C; P ≥ 98 % of min(750 W, V × 20 A); never > 765 W",
    "DV-ENV-05": "750 W to 40 °C with surface ≤ 60 °C; ≥ 50 % at 55 °C (target 95 %); altitude derating analysed",
    "DV-THM-01": "All components ≤ 80 % of rated T_max at 40 °C, 750 W, still air",
    "DV-CTL-01": "Standby frames from power ON; B1 ≤ 100 ms after the first 500H; no electrical connection to PP; back to A ≤ 1.5 s after the EV goes silent (not in PAUSE); withdrawal under load stops ≤ 30 ms (current collapse)",
    "DV-CTL-02": "100 % of the States / Transitions sheets verified (incl. INIT, SLEEP, PAUSE, E3, SHUTDOWN)",
    "DV-CTL-03": "Times ≤ Draft V2 Tables 1 and 2 and Table DD.4 at 20 / 10 / 5 A; EV contactor opening and withdrawal (current collapse) stop the output ≤ 30 ms",
    "DV-CTL-07": "Stop at 1000 ms after any of 500H, 501H, 503H, 505H is missing; flags within one cycle",
    "DV-PRT-04": "Draft V2 DD.3.4: S3 closed (1000 Ω) → stays in D1; S3 open → D2; test voltage 3–15 V (TBC-33)",
    "DV-INT-01": "100 % successful DC sessions with each listed scooter model (faults, scheduled start, paired-VIN auto-start, key-ON pause / resume); IR-01 timing met; a standard Type 7 EV is never energised",
}
DV_DROP = {"DV-CTL-02": ["CHG-009"]}

# ------------------------------------------------------------------ TBC register (Rev C changes and new items)
TBC_MOD = {
 "TBC-01": ("Rated output power & current", "750 W; 20 A (full power at ≥ 37.5 V); available_dc_output_power = 15", None, "Power module, cable, thermal; charge time 2 h 57 min (simulator)", "Product Mgmt"),
 "TBC-03": ("Supply voltage bands", "Full power 205–264 V; derate 180–205 V; cut-off < 180 V for 1 s (the V900 charging flow); module input range > 85 to < 265 V (Idle state)", None, "Module rating; Rev B used 207 / 176 V", "Systems Eng"),
 "TBC-17": ("Abnormal supply voltage & surge", "OV trip 265 V after 100 ms (the V900 Idle state < 265 V; Rev B 276 V); 300 V for 1 h withstand; surge 1 kV L-L / 2 kV L-E", None, "MOV and module voltage rating", "Systems Eng"),
 "TBC-20": ("Protection & fault-handling settings", "OC persistence 1 s; plug temp trip 70 °C; input trip 5.5 A for 5 s; start threshold 80 °C; 3 handshake attempts; 3 recoveries per session; bulk ≤ 60 V in 10 s", None, "Nuisance trips vs HARA coverage", "Safety Eng"),
 "TBC-25": ("Scooter interface requirement IR-01", "Scooter starts CAN ≤ 500 ms after its PP detection; sends 588H–58AH after every CAN start, even when it sees ev_authentication_status = 2 (resume after a pause); on key ON sends ev_charging_stop_control = 1 before it stops CAN; opens its contactor ≤ 20 ms after PP-Detect loss; stops CAN when unplugged; keeps the connector latched after a full charge until key ON", None, "Pause / resume, withdrawal stop and session start / end depend on it; must be in the scooter interface agreement", "Systems Eng + scooter OEM"),
}
TBC_NEW = [
 ("TBC-30", "Resume window after a key-ON pause", "10 min; VIN wait 5 s after the scooter returns", "Unattended pause keeps the session; too short → users re-authorise often", "Product Mgmt"),
 ("TBC-31", "Permission timeout in B4", "60 s, timer held while an EVSE hold is active; then request_to_unlock_latch = 1 (Draft V2 sets no limit)", "Without a limit a scooter can stay latched to a charger that never charges", "Systems Eng"),
 ("TBC-32", "D2 voltage match", "±2 V within 3 s; inrush ≤ 2 A at contactor closing (the V900 charging flow: ±x V in y s)", "Relay and scooter-contactor stress; start failures if too tight", "HW Lead + scooter OEM"),
 ("TBC-33", "Short-circuit test voltage (conflict)", "Draft V2 DD.3.4: 3–15 V across R3 = 1000 Ω. V900 charging flow: 58.4 V no-load test (suits a 16-cell LFP pack only)", "58.4 V does not meet DD.3.4; certification and other pack voltages", "Systems Eng + Compliance"),
 ("TBC-34", "Safe-to-unlatch level", "I < 1 A and V ≤ 60 V (the V900 charging flow, Draft V2 EE.3.5); the simulator uses ≤ 10 V", "Align the simulator or the requirement", "Systems Eng"),
 ("TBC-35", "Controller ↔ power-module interface", "Charger_OpReq 0x01 / 0x02 / 0x03 and Charger_CtrlMode 0x01 / 0x02 / 0x03 (V900 commands); IDs, medium, set-point frames, 10 ms / 5 ms periods, 50 ms timeouts not defined", "Firmware split, safety path, module choice", "HW Lead + FW Lead"),
 ("TBC-36", "Status-light scheme", "Colours, patterns and timings of the HMI sheet; ring of ≥ 12 RGB LEDs", "User comprehension (DV-HMI-02)", "Product Mgmt"),
 ("TBC-37", "V1 signals kept in the DBC", "wait_request_to_delay_energy_transfer (500H b12) holds the B4 timer; waiting_state_before_charging_start and digital_communication_toggle always sent as 0", "Meaning in Draft V2 to confirm; scooter may rely on them", "Systems Eng"),
 ("TBC-38", "Sleep state", "Enter after 10 min idle; keep transmitting; module off", "Standby power vs wake-up time", "HW Lead"),
 ("TBC-39", "Use of 50AH byte 2 ('AC charging error') for supply faults", "mcb_error, ac_over_current, ac_over_voltage, ac_under_voltage, earth_fault set by this DC-only charger for its own supply faults", "Scooter may ignore byte 2 for a DC session", "Systems Eng + scooter OEM"),
 ("TBC-40", "digital_communication_toggle before CAN off", "The scooter may set 500H digital_communication_toggle = 1 before it stops CAN on key ON (the V900 state-machine drawing, open question); the charger does not need it", "Cleaner pause detection if the scooter sends it", "Scooter OEM"),
 ("TBC-41", "CAN transmission when alone on the bus", "Single-shot or limited retransmission while no frame is acknowledged; no bus-off; ≤ 10 % occupancy", "Charger transmits first: without it every frame raises ACK errors", "FW Lead"),
 ("TBC-42", "Paired-VIN list", "≥ 10 VINs; ISO 3779 character check; check digit (position 9) not checked", "Memory; fleet use", "Product Mgmt"),
 ("TBC-43", "Top-up after a complete charge", "New permission in E1 starts D1 (top-up)", "Battery life vs convenience; scooter BMS behaviour", "Product Mgmt + scooter OEM"),
 ("TBC-44", "CAN trace for service", "Last 60 s before every error, emergency or SHUTDOWN stored in flash", "Flash size and wear", "FW Lead"),
 ("TBC-45", "End-of-line test time", "≤ 180 s per unit", "Line capacity, fixture cost", "Mfg Eng"),
 ("TBC-46", "Production cost target", "Programme target not yet given (INR)", "Design choices", "Product Mgmt"),
 ("TBC-47", "Fault recovery split", "Recoverable (E3 → B4, max 3 per session) vs non-recoverable (SHUTDOWN) as in the Protection sheet; the V900 state-machine drawing marks the split 'proposed – confirm' and puts DC OV / OC, EV errors and current collapse in E3 non-recoverable", "Availability vs safety; HARA H-04, H-06, H-14", "Safety Eng"),
 ("TBC-49", "Draft V2 shutdown timing inconsistencies", "Table 1 (start ≤ 1 s) vs Table DD.4 (Iro/20 s); 6.4.10.4 (30 ms) vs DD.4 emergency (0.03 + Iro/200 s); DD.4 error formula 5 + Iro/100 s looks misprinted. V900 designs to the stricter value", "Certification test interpretation", "Compliance"),
 ("TBC-50", "Timing-budget assumptions", "CAN event handling 5 ms, protection task 1 ms, module hardware disable 2 ms, relay opening 15 ms, watchdog 50 ms, connector-side 0.1 µF / 1 MΩ, aux hold-up 60 ms (Timing_Budget inputs)", "Emergency margins (reverse current: 4.9 ms)", "HW Lead + FW Lead"),
 ("TBC-48", "End-of-charge criterion", "battery_soc = 100 % with scooter stop, or < 1 A at 60 V for 1 min (the V900 charging flow; 60 V is above the 58.4 V CV voltage of a 16-cell LFP pack)", "Session may never end or end early", "Systems Eng + scooter OEM"),
]
NEEDBY = {"TBC-49": "SRR", "TBC-50": "PDR", "TBC-30": "SRR", "TBC-31": "SRR", "TBC-33": "SRR", "TBC-35": "PDR", "TBC-47": "SRR", "TBC-48": "SRR", "TBC-25": "SRR", "TBC-32": "PDR"}

# ------------------------------------------------------------------ needs, interfaces, safety, standards, glossary
NEEDS_MOD = {"SN-02": "Deliver up to 750 W, enough to charge the bundled 2.56 kWh pack from 20 % to 100 % overnight (≤ 3.5 h).",
             "SN-01": "Charge the bundled scooter models (V900 compatibility list) by DC through one tethered Type 7 connector, with no CP and no PP sense in the charger."}
NEEDS_NEW = [("SN-18", "EV user", "Pause charging with the scooter key and resume without re-authorising; keep the scooter locked to the charger after a full charge until it is used.", "M"),
             ("SN-19", "OEM", "Interoperate with the scooter's LECCS / Draft IS 17017-31 V2 CAN interface, with the charger transmitting first.", "M")]
EXT_IF_MOD = {
 "IF-04": ("IF-04", "Vehicle data", "EVSE ↔ EV", "CAN 500 kbit/s, Draft V2 Annex FF; charger transmits 508H–510H, 50AH (100 ms) and 584H–587H (1 s) from power ON; DBC LECCS_IS17017-31_V2_V900.dbc, CAN matrix SE-CAN-V900-001 Rev B", "CAN+ / CAN−", "COM-001…018"),
}
INT_IF_MOD = {
 "II-01": ("II-01", "SS-CTL ↔ power module (PFC + DC-DC)", "Charger_OpReq (0x01 enable, 0x02 disable, 0x03 shutdown), Charger_CtrlMode (0x01 CC, 0x02 CV, 0x03 charge complete), I / V set-points; reports V, I, temperatures, status, faults", "TBC-35 (UART or internal CAN; IDs not defined)", "10 ms commands / 5 ms reports; 50 ms timeout", "V900 internal commands"),
}
SAFETY_ADD = [("SF-08", "D1 short-circuit, polarity and insulation pre-checks block energisation; 3 failures → SHUTDOWN", "Before every energisation", "PRT-007, PRT-009, ISO-007, STM-018, STM-019"),
              ("SF-09", "Non-recoverable fault from any state → SHUTDOWN, output off, CAN kept with charging_system_error = 1", "≤ 100 ms", "FLT-010, FLT-011, STM-031")]
HARA_ADD = [("H-15", "Energising a different scooter after a pause", "Key-ON pause; another scooter plugged in during the resume window", "Resume without checking the scooter", "Charging an unauthorised or incompatible pack; overcharge", 3, 2,
             "SG-15: Resume only the same scooter, with all start checks repeated", "VIN compared on resume; compatibility re-checked; D1 repeated; otherwise a new session with authentication", "SES-004, SES-005, STM-018", 1),
            ("H-16", "Scooter held latched to a charger that does not charge", "B4 without permission; E1 after a full charge", "Scooter never enables; charger never asks to unlock", "User cannot ride away; forced unplug damages the connector", 2, 3,
             "SG-16: The user can always release the scooter", "B4 permission timeout with an unlock request (I604); E1: scooter unlatches on key ON (IR-01)", "SES-011, FUN-009, STM-029", 1)]
STANDARDS_ADD = [("ISO 3779", "Road vehicles: vehicle identification number (VIN) content and structure", "Normative")]
STD_KEY = {"ISO 3779": "3779"}
ABBR_ADD = [("CC / CV", "Constant current / constant voltage"), ("EOL", "End-of-line (production) test"), ("NVM", "Non-volatile memory"),
            ("SoC", "State of charge (501H battery_soc)"), ("VIN", "Vehicle identification number (588H–58AH)"), ("IR-01", "V900 scooter interface requirement (TBC-25)"),
            ("Charger_OpReq / Charger_CtrlMode", "V900 internal commands from the controller to the power module (TBC-35)"),
            ("E3 / SHUTDOWN", "Recoverable error state (back to B4) / non-recoverable state (restart or service)")]
SSR_MOD = {
 "DCDC-001": dict(stmt="The isolated power module shall cover 30–120 V at up to 20 A, 750 W constant power at and above 37.5 V."),
 "CTL-001": dict(parent="SYS-COM-002", stmt="The CAN interface shall start cyclic transmission at the end of the self-test and report the first valid EV frame to the state machine within the specified time."),
 "FW-001": dict(parent="SYS-CHG-008", stmt="Firmware shall implement every state, transition, guard and timeout of the States and Transitions sheets."),
 "FW-002": dict(stmt="Firmware shall implement every threshold, persistence, reaction, recovery and flag of the Protection sheet."),
 "CBL-002": dict(stmt="PP-R (150 Ω ±5 %) shall be inside the connector between PP and PE for the scooter's PP detection."),
}
SSR_NEW = [
 dict(id="FW-005", parent="SYS-SES-002, SYS-SES-004", stmt="Firmware shall keep the paused-session context (VIN, energy, start time, authentication) in RAM and copy it to NVM on supply loss.", param="", mn=None, nom=None, mx=None, unit="", cond="", rat="", method="T", status="Draft"),
 dict(id="FW-006", parent="SYS-STM-023", stmt="The D3 control and monitoring loop shall run at the specified period.", param="Loop period", mn=None, nom=None, mx=50, unit="ms", cond="V900 charging flow: 50 ms polling", rat="", method="T", status="Draft"),
 dict(id="FW-007", parent="SYS-COM-014", stmt="The CAN controller shall use single-shot or limited retransmission while no frame is acknowledged.", param="", mn=None, nom=None, mx=None, unit="", cond="", rat="", method="T", status="TBC"),
 dict(id="FW-008", parent="SYS-LOG-005", stmt="Firmware shall keep a 60 s CAN ring buffer in RAM and freeze it to flash on an error, emergency or SHUTDOWN.", param="Depth", mn=60, nom=None, mx=None, unit="s", cond="", rat="", method="T", status="TBC"),
 dict(id="CTL-007", parent="SYS-INT-001, SYS-INT-003", stmt="The link to the power module shall carry a CRC and a sequence counter on every command and report.", param="", mn=None, nom=None, mx=None, unit="", cond="", rat="", method="I, T", status="TBC"),
 dict(id="DCDC-007", parent="SYS-INT-002", stmt="The power module shall report output voltage, output current, temperatures and status at the specified period.", param="Report period", mn=None, nom=None, mx=5, unit="ms", cond="", rat="", method="T", status="TBC"),
 dict(id="DCDC-008", parent="SYS-PRT-007", stmt="The D1 test source shall limit the test current to the specified value.", param="Test current", mn=None, nom=None, mx=20, unit="mA", cond="3–15 V across 1000 Ω gives 3–15 mA", rat="", method="T", status="TBC"),
 dict(id="FW-009", parent="SYS-FLT-012", stmt="Firmware shall run the protection checks of the Protection sheet in a task at the specified period, independent of the 50 ms monitoring loop.", param="Task period", mn=None, nom=None, mx=1, unit="ms", cond="", rat="", method="T, I", status="TBC"),
 dict(id="FW-010", parent="SYS-CHG-014, SYS-STM-026", stmt="Firmware shall process received 500H and 503H frames on reception (interrupt or event), not in the 50 ms loop.", param="Handling time", mn=None, nom=None, mx=5, unit="ms", cond="From the end of the frame", rat="", method="T", status="TBC"),
 dict(id="AUX-004", parent="SYS-STM-032", stmt="The auxiliary supply shall keep the controller and NVM powered for the specified hold-up time after the mains is lost at full load.", param="Hold-up", mn=60, nom=None, mx=None, unit="ms", cond="Timing_Budget TB-21 needs ≥ 41 ms", rat="", method="T", status="TBC"),
 dict(id="CTL-008", parent="SYS-CHG-016, SYS-FLT-012", stmt="The controller and the protection comparators shall disable the power module through a hardware line that brings the output below 1 A within the specified time.", param="Disable time", mn=None, nom=None, mx=2, unit="ms", cond="Independent of the command link (II-01)", rat="", method="T", status="TBC"),
 dict(id="CTL-009", parent="SYS-CHG-016, SYS-PRT-008", stmt="Each output relay shall open within the specified time after its coil supply is removed, breaking 20 A at 120 V DC.", param="Opening time", mn=None, nom=None, mx=15, unit="ms", cond="Incl. arc; ≥ 8,760 operations (RAM-004)", rat="", method="T", status="TBC"),
 dict(id="HMI-002", parent="SYS-HMI-001", stmt="The status ring shall show the colours, patterns and timings of the HMI sheet.", param="", mn=None, nom=None, mx=None, unit="", cond="", rat="", method="D", status="TBC"),
]
SSR_TBC = {"FW-009": "TBC-50", "FW-010": "TBC-50", "AUX-004": "TBC-50", "CTL-008": "TBC-50", "CTL-009": "TBC-50", "FW-007": "TBC-41", "FW-008": "TBC-44", "CTL-007": "TBC-35", "DCDC-007": "TBC-35", "DCDC-008": "TBC-33", "HMI-002": "TBC-36"}
