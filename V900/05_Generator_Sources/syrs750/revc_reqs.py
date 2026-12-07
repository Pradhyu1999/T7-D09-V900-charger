# -*- coding: utf-8 -*-
"""SE-SyRS-V900-001 Rev C (750 W): requirement content.

Start: the Rev B requirement set (revb_base.json, 191 SYS, 40 SSR).  Rev C = Rev B
  + GSUBS (text replacements in every Rev B field), MOD (per-requirement edits), DEL (deleted with reason)
  + NEW (new requirements: states, session, faults, CAN, internal interface, logging, manufacturing, product).
Signal names are those of the LECCS repo DBC IS_17017_31_Updated.dbc as used in LECCS_IS17017-31_V2_V900.dbc.
"""
V2 = "Draft IS 17017-31 V2"
P27 = "IS 17017-2-7:2023"

# ------------------------------------------------------------------ text replacements in all Rev B fields
GSUBS = [
    ("900 W", "750 W"), ("V_OUT ≥ 45 V (Calcs C)", "V_OUT ≥ 37.5 V"), ("Below 45 V the 20 A current limit governs", "Below 37.5 V the 20 A current limit governs"),
    ("IS 17017-31:2024 Annex C Table 5", V2 + " Table BB.1"), ("IS 17017-31:2024 Table 5", V2 + " Table BB.1"),
    ("IS 17017-31:2024 Table 6", V2 + " Table BB.2"), ("IS 17017-31:2024 C-7, E-3.10", V2 + " BB.7"), ("IS 17017-31:2024 C-7", V2 + " BB.7"),
    ("IS 17017-31:2024 F-5", V2 + " EE.5"), ("IS 17017-31:2024 cl.6.4.9, C-3", V2 + " 6.4.9"),
    ("IS 17017-31:2024 cl.6.4.10.4, E-3.8.6", V2 + " 6.4.10.4"), ("IS 17017-31:2024 cl.12.1", V2 + " 12.5"), ("IS 17017-31:2024 cl.12.2", V2 + " 12.6"),
    ("Part 31 Table 5", "Table BB.1"), ("Part 31 Table 6", "Table BB.2"), ("Part 31 F-5", "Draft V2 EE.5"),
    ("V_IN 207–253 V", "V_IN 205–264 V"),
]

# ------------------------------------------------------------------ edits of Rev B requirements
NM = "Signal names as in LECCS_IS17017-31_V2_V900.dbc (LECCS repo DBC names)."
MOD = {
    "SYS-FUN-004": dict(stmt="The EVSE shall refuse energy transfer when the EV requests the AC charging mode (503H requested_charging_mode = 0) and shall keep 508H ev_incompatibility = 1.",
                        src=V2 + " 6.4.7.2, EE.3.2"),
    "SYS-INP-002": dict(stmt="The EVSE shall deliver rated output power (750 W) over the specified supply voltage range.", mn=205, nom=230, mx=264,
                        cond="Lower limit = derating threshold of the V900 charging flow; upper limit just below the 265 V trip",
                        rat="The V900 charging flow derates below 205 V; the Idle state accepts up to < 265 V. 750 W needs ≤ 4.1 A input at 205 V, inside the 5 A socket limit.",
                        pf="750 W delivered at 205, 230 and 264 V, 50 Hz", status="TBC", tbc="TBC-03"),
    "SYS-INP-003": dict(stmt="Between 180 V and 205 V the EVSE shall continue charging and may reduce output power so that input current stays ≤ I_IN,max and within the power-module input rating.",
                        param="V_IN (derating band)", mn=180, mx=205, unit="V AC", cond="P_OUT ≥ 600 W at 180 V (TBC, power-module datasheet)",
                        rat="The V900 charging flow: derate below 205 V, cut off below 180 V. At 750 W the input current at 180 V is about 4.6 A, so the 5 A limit alone needs little derating; the module rating decides.",
                        pf="Charging continues 180–205 V; I_IN ≤ 5.0 A; P_OUT ≥ 600 W at 180 V", status="TBC", tbc="TBC-03"),
    "SYS-INP-004": dict(stmt="The EVSE shall stop energy transfer (error shutdown) when V_IN remains below the cut-off limit for longer than 1 s, and shall not start a session until V_IN has been above the reset level for 10 s.",
                        param="UV cut-off", mn=None, nom=None, mx=180, unit="V AC", cond="Reset > 190 V for 10 s",
                        rat="Cut-off value from the V900 charging flow (< 180 V). The 1 s persistence rides through motor-start dips; 10 V hysteresis avoids hunting.",
                        pf="Shutdown when V_IN < 180 V for > 1 s; no trip at ≥ 185 V; restart only after > 190 V for 10 s", status="TBC", tbc="TBC-03"),
    "SYS-INP-005": dict(stmt="The EVSE shall stop energy transfer (error shutdown) when V_IN remains above the overvoltage limit for longer than 100 ms, and shall not start a session until V_IN has been below 255 V for 10 s.",
                        param="OV cut-off", mn=265, unit="V AC", cond="Reset < 255 V for 10 s",
                        rat="V900 Idle state accepts V_IN < 265 V (power-module input limit, assumed). Rev B used 276 V; the lower value protects the module.",
                        pf="Shutdown when V_IN > 265 V for > 100 ms; no trip at ≤ 260 V", status="TBC", tbc="TBC-17"),
    "SYS-INP-007": dict(stmt="The EVSE shall restart automatically after the supply has been back within 190–255 V for the restart delay, and shall resume an interrupted session only through the resume rules (SYS-SES-004).",
                        rat="Automatic restart after a supply event completes an overnight charge without the user having to re-plug; the resume rules make sure it is the same scooter."),
    "SYS-INP-014": dict(stmt="Standby input power shall not exceed the specified value with BLE active and the CAN standby frames transmitted (Idle, no scooter).",
                        rat="The unit stays plugged in 24 h a day and transmits its standby frames continuously (charger transmits first); 1 W is about 9 kWh a year."),
    "SYS-DCO-003": dict(stmt="The EVSE shall deliver the rated DC output power at output voltages at or above the full-power voltage.", param="P_OUT,rated", mn=750, nom=750,
                        cond="V_OUT ≥ 37.5 V; V_IN 205–264 V; T_amb ≤ 40 °C",
                        rat="750 W charges the bundled 2.56 kWh LFP pack from 20 % to 100 % in about 3 h (V900 simulator: 2 h 57 min), an overnight home charge.",
                        pf="Measured ≥ 750 W at 37.5, 51.2, 58.4, 72 and 84 V", src="Programme (design decision Dec 2026)", tbc="TBC-01"),
    "SYS-DCO-004": dict(stmt="The available DC power shall be not less than min(750 W, V_OUT × 20 A) across the output voltage range, and the EVSE shall never deliver more than 750 W + 2 %.",
                        pf="Measured power ≥ 98 % of the envelope at 30, 37.5, 48, 72, 96 and 120 V; never > 765 W"),
    "SYS-DCO-007": dict(stmt="Output voltage at the vehicle connector shall not exceed 500H dc_output_voltage_limit_parameter by more than the specified margin.", src=V2 + " 6.4.9"),
    "SYS-DCO-008": dict(stmt="With voltage control active (502H ev_voltage_control_option = 1 answered by 510H se_voltage_control_option = 1), output voltage at the vehicle connector shall be within the specified band of 500H dc_output_voltage_target_parameter.",
                        src="Derived; " + V2 + " BB.3"),
    "SYS-DCO-021": dict(stmt="The EVSE shall not change 508H available_dc_output_current more often than once per 20 s during energy transfer; derating steps shall be sized for this rule, and a limit that cannot wait shall cause an error shutdown instead.",
                        src=V2 + " EE.5"),
    "SYS-DCO-022": dict(cond="50–100 % P_R (375–750 W), V_OUT = 51.2 V and 72 V, V_IN = 230 V, 25 °C"),
    "SYS-ISO-005": dict(nom="2 × (U_n + 1200 V) = 2860", unit="V rms", src=V2 + " clause 12 (dielectric, reinforced insulation)",
                        cond="Reinforced insulation mains → ELV DC circuit; or DC test at the AC peak value"),
    "SYS-PRT-005": dict(stmt="The EVSE shall perform an emergency shutdown when output voltage exceeds 500H dc_output_voltage_limit_parameter by more than max(1.5 V, 2 %) for longer than 2 s.",
                        src=V2 + " 6.4.9", status="Draft", tbc=""),
    "SYS-PRT-007": dict(stmt="Before energy transfer (state D1) the EVSE shall check the DC cable assembly for a short circuit between DC+ and DC−: it shall apply a current-limited test voltage, the test voltage across a 1000 Ω (±5 %) load shall be within 3–15 V, and the EVSE shall not proceed beyond D1 and shall report the failure when the load is at or below 1000 Ω.",
                        param="V_test across 1000 Ω", mn=3, mx=15, unit="V DC", cond="R3 = 1000 Ω ±5 % (DD.3.4); up to 3 attempts (the V900 charging flow)",
                        rat="Draft V2 6.4.7.4 and DD.3.4 define the test with R3 = 1000 Ω and a 3–15 V test voltage (≈ 12 mA). The V900 charging flow applies 58.4 V no-load; that value does not meet DD.3.4 (see TBC-33).",
                        src=V2 + " 6.4.7.4, DD.3.4, EE.3.3a", status="TBC", tbc="TBC-33",
                        pf="With S3 closed (1000 Ω): stays in D1, short_circuit_detected = 1; with S3 open: proceeds to D2; test voltage 3–15 V"),
    "SYS-PRT-011": dict(stmt="On a detected weld the EVSE shall enter SHUTDOWN (service reset only), keep 50AH safe_to_unlatch_connector = 0 and 508H request_to_unlock_latch = 0 until the EV-side voltage is ≤ 60 V, and show the fault code.",
                        rat="The scooter drives the latch; the charger influences it only through safe_to_unlatch_connector. Keeping it 0 while the welded output may still carry battery voltage stops the scooter from releasing a live connector."),
    "SYS-PRT-012": dict(stmt="The EVSE shall not energise the connector unless the EV reports the connector latched (503H ev_connector_latch_status = 1)."),
    "SYS-PRT-013": dict(stmt="The EVSE shall perform an emergency shutdown when the EV reports the connector unlatched (503H ev_connector_latch_status = 0) during energy transfer or the output current collapses (SYS-PRT-018)."),
    "SYS-PRT-017": dict(rat="Without supply PE the bonding of accessible metal is lost; the check runs before each session. Current V900 hardware has no PE detection (TBC-29)."),
    "SYS-CHG-004": dict(stmt="The EVSE shall not permit energy transfer before it has received valid frames from the EV, completed the compatibility assessment (6.4.7.2) and authentication (6.4.7.3), and received ev_connector_latch_status = 1 and ev_charging_enabled = 1.",
                        src=V2 + " 6.4.7, 6.4.8, EE.3"),
    "SYS-CHG-005": dict(stmt="The EVSE shall permit energy transfer only when 503H ev_connector_latch_status = 1, 500H ev_charging_enabled = 1, 500H ev_charging_stop_control = 0, the D1 short-circuit test has passed, compatibility and authentication are complete and no fault is active."),
    "SYS-CHG-008": dict(stmt="The EVSE shall implement, for every state (Annex EE states A, B1–B4, D1–D4, E1, E3 and the V900 states INIT, SLEEP, UNAV, B2A, PAUSE, SHUTDOWN), the entry conditions and action conditions of the States sheet and the transitions of the Transitions sheet.",
                        src=V2 + " Annex EE; V900 design (Dec 2026)", tc="TC-STM-01"),
    "SYS-CHG-010": dict(stmt="The EVSE shall abandon the session (charging_system_error = 1, code E305, return to B1) if the compatibility assessment is not completed within 6 s of the first 500H.",
                        src=V2 + " EE.3.2"),
    "SYS-CHG-011": dict(stmt="The EVSE shall start the D1 short-circuit test only after 503H ev_connector_latch_status = 1 and 500H ev_charging_enabled = 1.", src=V2 + " EE.3.3a"),
    "SYS-CHG-013": dict(stmt="The EVSE shall refuse energy transfer and keep 508H ev_incompatibility = 1 when 500H dc_output_voltage_limit_parameter > 120 V, 501H control_protocol_number ≠ 1 or 503H requested_charging_mode ≠ 1; it shall not set ev_authentication_status = 1 (Failed) for an incompatibility.",
                        rat="Draft V2 6.4.7.2: energy transfer only after a correct compatibility assessment. 1 (Failed) in ev_authentication_status means authentication failed and would mislead the EV.",
                        src=V2 + " 6.4.7.2, EE.3.2"),
    "SYS-CHG-014": dict(src=V2 + " 6.4.10.2 Table 1"),
    "SYS-CHG-015": dict(src=V2 + " 6.4.10.3 Table 2 (No. 2)"),
    "SYS-CHG-016": dict(src=V2 + " 6.4.10.4"),
    "SYS-CHG-017": dict(stmt="Shutdown current-reduction times to 1 A shall not exceed the limits of Draft V2 Table DD.4 (IS 17017-31:2024 Table 11: normal Irob/20 s; error 5 + Irob/100 s; emergency 0.03 + Irob/200 s)."),
    "SYS-CHG-018": dict(stmt="The EVSE shall set 50AH safe_to_unlatch_connector = 0 from D2 until the output current is < 1 A and the output voltage is ≤ 60 V, and = 1 otherwise; it shall never send 508H request_to_unlock_latch = 1 except after the B4 permission timeout (SYS-SES-011).",
                        rat="Draft V2 EE.3.5 d): the connector is not unlocked until the EVSE says it is safe. V900: after a full charge the scooter keeps it latched until key ON, so no unlock request is needed.",
                        src=V2 + " EE.3.5", status="TBC", tbc="TBC-28, TBC-34"),
    "SYS-CHG-020": dict(stmt="After an error shutdown with the cause cleared, the scooter still on the bus and 503H ev_connector_latch_status = 1, the EVSE should restart from B4 (Annex EE E3 → B4), up to 3 times per session."),
    "SYS-CHG-022": dict(stmt="The EVSE shall return to state A (session closed, standby values in 508H) when it has received no 500H for the specified time while its output is not energised, except in PAUSE (SYS-SES-003)."),
    "SYS-COM-002": dict(stmt="The EVSE shall transmit 508H, 509H, 510H and 50AH cyclically every 100 ms from the end of the power-on self-test, whether or not a scooter is connected.",
                        rat="V900 design: the charger transmits first (Dec 2026). The scooter sees the charger's state as soon as it starts its CAN.", tbc="", status="Draft", tc="TC-COM-03"),
    "SYS-COM-003": dict(stmt="The EVSE shall decode 500H–503H and 505H, and identification frames 580H–583H and 588H–58AH, as defined in DBC LECCS_IS17017-31_V2_V900.dbc and CAN matrix SE-CAN-V900-001 Rev B. " + NM),
    "SYS-COM-004": dict(stmt="The EVSE shall transmit identification frames 584H–587H (evse_id_low/high, evse_protocol_id_low/high) every 1000 ms from the end of the power-on self-test."),
    "SYS-COM-005": dict(stmt="The EVSE shall advertise DC-only capability in 50AH (ac_charging_capability = 0, dc_charging_capability = 1, charging_mode = 0) and shall not transmit 50BH."),
    "SYS-COM-006": dict(stmt="During energy transfer the EVSE shall perform an error shutdown when any of 500H, 501H, 503H or 505H is not received within 1000 ms.",
                        rat="Draft V2 FF.1: stop if any defined data frame (cycle frames 500H, 501H, 503H, 505H of Figure FF.1) is missing for 1000 ms. 502H, 580H–583H and 588H–58AH are not part of the cycle check.",
                        src=V2 + " FF.1, Table 2 (No. 2)"),
    "SYS-COM-009": dict(stmt="The EVSE shall set the applicable fault flag in 50AH (bytes 1–2) and 508H (charging_system_error / ev_supply_equipment_malfunction) within one cycle of detection, as listed in the Protection sheet."),
    "SYS-CNX-008": dict(stmt="The EVSE shall send wait_for_authentication = 1 and ev_authentication_status = 0 (Pending) until the VIN is received, then 3 (In_Progress), and 2 (Success) only when the VIN from 588H (ev_vin_wmi), 589H (ev_vin_vds) and 58AH (ev_vin_vis) is in its paired list or the owner approves it in the app; otherwise 1 (Failed) after 60 s and return to B1.",
                        src=V2 + " 6.4.7.3, EE.3.2"),
    "SYS-HMI-001": dict(stmt="The status light shall show every state of the HMI sheet (Ready, Connected, Waiting for approval, Scheduled, Charging with progress, Derated, Paused, Complete, Fault, Shutdown, Updating) with distinct colour / pattern combinations.",
                        status="TBC", tbc="TBC-36", tc="TC-HMI-01"),
    "SYS-CBL-011": dict(stmt="The vehicle connector shall be compatible with the latching of the scooter inlet (IS 17017-2-7); the EVSE shall take the latch state only from 503H ev_connector_latch_status.",
                        rat="In V900 the scooter drives and senses the latch; the charger has no latch actuator or latch sense.", src=P27 + "; V900 design"),
    "SYS-SAF-009": dict(stmt="The EVSE shall not energise a vehicle that does not complete compatibility, authentication, latch and permission; a vehicle that never starts CAN shall see only the standby frames and a de-energised output.",
                        rat="With no CP and no PP sense the CAN handshake is the only gate; the charger transmits its standby frames but never closes its output without a full handshake."),
}
DEL = {
    "SYS-CHG-009": "Replaced by SYS-COM-002 / SYS-STM-004: the charger now transmits from power ON instead of staying silent until the first EV frame.",
}

# ------------------------------------------------------------------ new requirements
NEW = []
TYPE = {"R": "Regulatory", "S": "Stakeholder", "D": "Derived"}
def S(rid, parent, stmt, p="", mn=None, nom=None, mx=None, u="", c="", r="", src="V900 design (Dec 2026)", t="D", pr="M", m="T",
      tc="", a="SS-FW", rk="M", st="Draft", pf="", tbc="", state=""):
    NEW.append(dict(id="SYS-" + rid, parent=parent, stmt=stmt, param=p, mn=mn, nom=nom, mx=mx, unit=u, cond=c, rat=r, src=src, type=TYPE[t],
                    prio=pr, method=m, tc=tc, alloc=a, risk=rk, status=st, pf=pf, tbc=tbc, state=state))

# ======== FUN: product functions added in Rev C
S("FUN-008", "SN-18", "The EVSE shall let the user pause a session by turning the scooter key ON and shall resume it without re-authentication when the key is turned OFF and the same scooter (same VIN) returns within the resume window.",
  r="The V900 charging flow: key ON pauses, key OFF resumes. Without PP sense the charger cannot tell a pause from an unplug, so the VIN decides.", tc="TC-SES-01", a="SS-FW", rk="M", tbc="TBC-30", state="D3, PAUSE")
S("FUN-009", "SN-18", "After a complete charge the EVSE shall leave the connector latched (508H request_to_unlock_latch = 0) and shall require no user action at the charger; the scooter releases the connector when the user turns the key ON.",
  r="Design decision: a fully charged scooter stays locked to the charger until the owner uses it (theft deterrence, no accidental unplug).", tc="TC-STM-08", state="E1")
S("FUN-010", "SN-19", "The EVSE shall transmit its CAN frames from power ON (charger transmits first) and shall detect the scooter only by its CAN frames (no CP, no PP sense).",
  r="V900 interface: the scooter starts CAN on its own PP-Detect; the charger needs no extra signal contact.", src="V900 design; deviations D-01, D-02, D-03", tc="TC-STM-01", a="SS-CTL, SS-FW", state="A")

# ======== STM: state requirements (see the States and Transitions sheets)
S("STM-001", "SN-03", "At power ON the EVSE shall enter INIT and complete the self-test (relay feedback both poles, output voltage sensors, insulation measurement, temperature sensors, power-module communication, NVM / calibration CRC, aux rails) within the specified time with the output relays open.",
  p="Self-test time", mx=3, u="s", r="Each check confirms a safety function is available before a scooter can be energised.", src="Derived (SYS-SAF-004)", tc="TC-STM-01", a="SS-FW, SS-CTL", state="INIT")
S("STM-002", "SN-03", "In INIT the EVSE shall not transmit on CAN; any self-test failure shall lead to SHUTDOWN with code E502.",
  r="Frames with unverified values could mislead a scooter that is already connected.", tc="TC-STM-01", state="INIT")
S("STM-003", "SN-01", "On passing the self-test the EVSE shall enter A (Idle) within 100 ms.", p="INIT → A", mx=100, u="ms", tc="TC-STM-01", state="INIT, A")
S("STM-004", "SN-19", "In A the EVSE shall transmit the standby values: 508H charging_system_error = 0, ev_supply_equipment_malfunction = 0 (1 if a supply fault is active), ev_incompatibility = 1, wait_for_authentication = 1, ev_authentication_status = 0, ev_supply_equipment_stop_control = 0, ev_supply_equipment_status = 0, ev_supply_equipment_ready = 0, evse_charging_disable = 1, request_to_unlock_latch = 0, rated_dc_output_voltage = 120.0 V, available_dc_output_current = 20.0 A, confirmed_dc_output_voltage_limit = Not_Available; 509H available_dc_output_power = 15, dc_output_voltage = 0, dc_output_current = 0, remaining_charging_time = Not_Available; 50AH safe_to_unlatch_connector = 1.",
  r="One defined standby picture lets a scooter that starts its CAN see a ready, not-yet-compatible charger (ev_incompatibility starts at 1 in Table FF.3).", src="V900 design; " + V2 + " Table FF.3", tc="TC-COM-03", state="A")
S("STM-005", "SN-01", "In A the output relays shall be open, the power module disabled (Charger_OpReq = 0x02) and the output voltage ≤ 10 V.", p="V_OUT in A", mx=10, u="V", tc="TC-STM-01", a="SS-DCO, SS-FW", state="A")
S("STM-006", "SN-01", "The EVSE shall leave A for B1 within 100 ms of the first valid 500H (DLC 8).", p="A → B1", mx=100, u="ms", src=V2 + " EE.3.1; V900 design", tc="TC-STM-02", state="A, B1")
S("STM-007", "SN-09", "The EVSE shall enter SLEEP after the specified time in A with no CAN frame received, no schedule due within 5 min and no app connection; in SLEEP it shall keep transmitting the standby frames, keep the output de-energised and reduce input power (status light off except a short blink every 5 s, power module off, radio in low-power advertising).",
  p="Idle time to SLEEP", nom=10, u="min", r="Saves standby energy while keeping 'charger transmits first' true; the CAN transceiver stays active so wake-up needs no extra wake line.", tc="TC-STM-09", a="SS-FW, SS-AUX, SS-HMI", st="TBC", tbc="TBC-38", state="SLEEP")
S("STM-008", "SN-09", "The EVSE shall leave SLEEP for A within 100 ms of any received CAN frame, a button press, an app connection or a due schedule, and shall never enter SLEEP while a scooter frame has been received in the last 1.2 s or a fault is pending.",
  p="SLEEP → A", mx=100, u="ms", tc="TC-STM-09", st="TBC", tbc="TBC-38", state="SLEEP, A")
S("STM-009", "SN-01", "In B1 the EVSE shall check its own readiness (no active fault, temperature below the start threshold, supply within range) and enter B2 within 100 ms; if not ready it shall stay in B1 with the matching fault flags set and wait.",
  r="The V900 Initializing state: charger temperature checked before the handshake (high temperature → wait).", tc="TC-STM-02", state="B1")
S("STM-010", "SN-12", "In B2 the EVSE shall validate the compatibility values within one cycle of receiving them: 501H control_protocol_number = 1, 503H requested_charging_mode = 1 and 500H dc_output_voltage_limit_parameter ≤ 508H rated_dc_output_voltage (120 V), and dc_output_voltage_target_parameter ≤ dc_output_voltage_limit_parameter.",
  p="Validation time", mx=100, u="ms", src=V2 + " 6.4.7.2, EE.3.2", tc="TC-STM-02", state="B2")
S("STM-011", "SN-12", "When compatible, the EVSE shall in the same cycle set 508H ev_incompatibility = 0, confirmed_dc_output_voltage_limit = 500H dc_output_voltage_limit_parameter, available_dc_output_current = min(20 A, 750 W ÷ 505H battery_voltage) rounded down to 0.1 A, and ev_authentication_status = 3 (In_Progress) once the VIN is received.",
  src=V2 + " 6.4.7.2.c–d, 6.4.7.3", tc="TC-STM-02", state="B2")
S("STM-012", "SN-12", "While incompatible the EVSE shall keep ev_incompatibility = 1, keep re-evaluating the EV values every cycle (the EV may change them, EE.3.2 note) and end the attempt after 6 s (SYS-CHG-010).", tc="TC-CHG-05", state="B2")
S("STM-013", "SN-13", "In B2 (authentication) the EVSE shall read the 17-character VIN from 588H–58AH, check its character set (ISO 3779: 0–9, A–Z without I, O, Q) and compare it with the paired list within the specified time.",
  p="VIN check", mx=300, u="ms", c="After the last of 588H–58AH is received", tc="TC-STM-03", a="SS-FW, SS-CON", state="B2")
S("STM-014", "SN-13", "For a VIN that is not paired the EVSE shall notify the owner's app (if connected) and wait up to 60 s for approval; approval sets ev_authentication_status = 2, refusal or timeout sets 1 (Failed), code I603 and return to B1.",
  src=V2 + " 6.4.7.3, EE.3.2", tc="TC-STM-03", a="SS-FW, SS-CON", state="B2")
S("STM-015", "SN-03", "In B3 the EVSE shall wait for 503H ev_connector_latch_status = 1 for at most 5 s after ev_authentication_status = 2; on timeout it shall set charging_system_error = 1 (code E309) and return to B1.",
  p="Latch timeout", nom=5, u="s", src=V2 + " EE.2.1 (B3 → B1)", tc="TC-STM-04", state="B3")
S("STM-016", "SN-07", "In B4 the EVSE shall wait for 500H ev_charging_enabled = 1 with ev_charging_stop_control = 0 and ev_charging_position = 0, keeping evse_charging_disable = 1, ev_supply_equipment_ready = 0 and the output de-energised.",
  src=V2 + " EE.2.1", tc="TC-STM-04", state="B4")
S("STM-017", "SN-07", "In B4 the EVSE shall hold (no energy transfer) while a schedule or an app hold is active, showing 'Scheduled', and shall start D1 within 1 s of the schedule start if permission is present.",
  p="Start after schedule", mx=1, u="s", tc="TC-SES-02", a="SS-FW, SS-CON", state="B4")
S("STM-018", "SN-03", "In D1 the EVSE shall run the short-circuit test (SYS-PRT-007) and the insulation pre-check (SYS-ISO-007) with the scooter contactor open, at most 3 attempts, and shall keep ev_supply_equipment_ready = 0 until both pass.",
  p="Attempts", mx=3, u="count", src=V2 + " EE.3.3a, DD.3.4; the V900 charging flow (3 tries)", tc="TC-STM-05", a="SS-DCO, SS-FW", state="D1")
S("STM-019", "SN-03", "If D1 fails 3 times the EVSE shall set 50AH short_circuit_detected = 1 (short circuit) or 508H ev_supply_equipment_malfunction = 1 (insulation), charging_system_error = 1, keep them until restart and enter SHUTDOWN (codes E207 / E208) until the next restart.",
  tc="TC-STM-05", state="D1, SHUTDOWN")
S("STM-020", "SN-12", "On entering D2 the EVSE shall set 508H evse_charging_disable = 0 and ev_supply_equipment_ready = 1 and 50AH safe_to_unlatch_connector = 0 in the same cycle.",
  src=V2 + " EE.2.1 (D1 → D2)", tc="TC-STM-06", state="D2")
S("STM-021", "SN-12", "In D2 the EVSE shall bring its output voltage at the vehicle connector to within the match tolerance of 505H battery_voltage before current flows (the scooter closes its contactor after ev_supply_equipment_ready = 1), keep the current at 0 A until the match, and set ev_supply_equipment_status = 1 within 100 ms of current flow starting.",
  p="Match tolerance", mx=2, u="V", c="Inrush at contactor closing ≤ 2 A (TBC)", r="Closing onto a mismatched battery stresses the relays and the scooter contactor; ±2 V keeps the inrush small. V900 charging flow: output within ±x V of 505H in y s (TBC).", tc="TC-STM-06", a="SS-DCDC, SS-DCO, SS-FW", st="TBC", tbc="TBC-32", state="D2")
S("STM-022", "SN-12", "If the voltage match is not reached within 3 s or 505H battery_voltage is outside 30–120 V, the EVSE shall not close the relays and shall perform an error shutdown (code E213).",
  p="Match time-out", mx=3, u="s", tc="TC-STM-06", st="TBC", tbc="TBC-32", state="D2")
S("STM-023", "SN-02", "In D3 the EVSE shall regulate the output current to min(500H requested_dc_output_current, 508H available_dc_output_current, 750 W ÷ V_OUT, active derating limit) within Table BB.1 accuracy, ramping at ≥ 20 A/s upward and ≥ 100 A/s downward.",
  src=V2 + " BB.2, BB.4, BB.5", tc="TC-STM-07", a="SS-DCDC, SS-FW", state="D3")
S("STM-024", "SN-12", "In D3 the EVSE shall limit V_OUT to 500H dc_output_voltage_target_parameter by reducing current (CV) without a shutdown, keeping V_OUT within +2 V / −5 V of the target during the change-over.",
  src=V2 + " BB.5 (Figure BB.3)", tc="TC-STM-07", state="D3")
S("STM-025", "SN-12", "In D3 the EVSE shall update 509H dc_output_voltage, dc_output_current and remaining_charging_time every cycle with values no older than 20 ms.",
  p="Data age", mx=20, u="ms", tc="TC-COM-03", state="D3")
S("STM-026", "SN-07", "In D3 the EVSE shall start a normal shutdown (D4) within 1 s of 500H ev_charging_stop_control = 1 or ev_charging_enabled = 0, ramping at ≥ 100 A/s (≥ 200 A/s for a key-ON stop, the V900 charging flow).",
  src=V2 + " Table 1; the V900 charging flow", tc="TC-STM-08", state="D3, D4")
S("STM-027", "SN-07", "In D4 the EVSE shall set 508H ev_supply_equipment_stop_control = 1, reduce the output to < 1 A, open both relay poles, then set ev_supply_equipment_status = 0 and ev_supply_equipment_ready = 0, and set safe_to_unlatch_connector = 1 once V_OUT ≤ 60 V.",
  src=V2 + " EE.3.5", tc="TC-STM-08", state="D4")
S("STM-028", "SN-18", "On end of charge (scooter stop with battery_soc = 100 %, current < 1 A at 60 V for 1 min, or app stop) the EVSE shall enter E1: evse_charging_disable = 1, ev_supply_equipment_stop_control = 0, request_to_unlock_latch = 0, safe_to_unlatch_connector = 1, session record closed, status 'Complete'.",
  tc="TC-STM-08", state="E1")
S("STM-029", "SN-18", "In E1 the EVSE shall keep transmitting, keep the output de-energised and wait without a time limit for the scooter to unlatch (503H ev_connector_latch_status = 0) and stop its CAN; after 1.2 s without 500H it shall return to A.",
  tc="TC-STM-08", state="E1, A")
S("STM-030", "SN-03", "On an error or emergency shutdown the EVSE shall enter E3, keep the output de-energised and the fault flags set, and leave E3 for B4 (fault cleared, 500H present, latch = 1, retries left), A (no 500H for 1.2 s) or SHUTDOWN (non-recoverable fault).",
  src=V2 + " EE.2.1 (E3)", tc="TC-FLT-01", state="E3")
S("STM-031", "SN-03", "In SHUTDOWN the EVSE shall keep transmitting with charging_system_error = 1 and ev_supply_equipment_stop_control = 1, keep the output de-energised (Charger_OpReq = 0x03), show the fault, and leave SHUTDOWN only after a restart with a passing self-test or, for causes marked 'service' in the Protection sheet, after a service reset from the owner's app.",
  r="The V900 Shutdown state waits for a power cycle or service. Stopping CAN would leave a latched scooter without information, so the charger keeps transmitting. Service-only causes are kept in non-volatile memory so a power cycle cannot clear them.", tc="TC-STM-10", state="SHUTDOWN", st="TBC", tbc="TBC-47")
S("STM-032", "SN-10", "On supply loss (V_IN below 150 V for 20 ms or bulk-voltage collapse) the EVSE shall stop the output, open the relays and write the session record within the hold-up time; CAN transmission may stop when the auxiliary supply falls.",
  p="Record write", mx=20, u="ms", tc="TC-STM-10", a="SS-FW, SS-AUX", state="Any")
S("STM-033", "SN-03", "In every state other than D2 and D3 the output relays shall be open and the power module output disabled.", tc="TC-STM-01", a="SS-DCO, SS-FW", state="All except D2, D3")
S("STM-034", "SN-12", "Every change of a 508H, 509H or 50AH value caused by a state change shall be on the bus in the next cycle (≤ 100 ms after the state change).",
  p="TX latency", mx=100, u="ms", tc="TC-COM-03", state="All")

S("STM-035", "SN-03", "In every state the EVSE shall evaluate the action conditions of the States sheet every cycle in rank order: the first true condition that leaves the state, or the first true Block (guard) condition, ends the evaluation; every true condition ranked before it that stays in the state is also executed, and Continuous conditions always run.",
  r="Several conditions can be true in the same cycle (a stop request and a fault, permission and a timeout, a hold and a start command); a fixed order makes the reaction deterministic and testable.", tc="TC-FLT-01", state="All")

# ======== SES: session behaviour (pause / resume, timeouts, retries, schedule)
S("SES-001", "SN-18", "When, in D3, the scooter sets 500H ev_charging_stop_control = 1 or ev_charging_enabled = 0 and its CAN then stops (no 500H for 1.2 s) while the session is not complete (battery_soc < 100 %, no EV fault), the EVSE shall enter PAUSE.",
  r="Key ON makes the scooter stop charging and switch off its charging CAN (the V900 charging flow). Without PP sense the charger sees the same as an unplug; PAUSE keeps the session until the VIN check decides.", tc="TC-SES-01", state="D3, D4, PAUSE")
S("SES-002", "SN-18", "In PAUSE the EVSE shall keep the session (VIN, start time, energy, authentication), keep ev_authentication_status = 2, keep transmitting with evse_charging_disable = 1, ev_supply_equipment_status = 0, ev_supply_equipment_ready = 0, safe_to_unlatch_connector = 1, and show 'Paused' (code I605).",
  tc="TC-SES-01", state="PAUSE")
S("SES-003", "SN-18", "In PAUSE the EVSE shall not return to A on the 1.2 s no-frame rule; it shall close the session and return to A when the resume window expires.",
  p="Resume window", nom=10, u="min", tc="TC-SES-01", st="TBC", tbc="TBC-30", state="PAUSE")
S("SES-004", "SN-18", "When 500H returns during PAUSE, the EVSE shall re-validate compatibility, read the VIN and, if it equals the paused session's VIN, go to B3 without re-authentication; the D1 test shall be repeated before energy transfer.",
  r="The D1 test is repeated because the cable may have been unplugged and re-plugged during the pause.", src="V900 design; " + V2 + " EE.3.3a", tc="TC-SES-01", state="PAUSE, B3")
S("SES-005", "SN-13", "If the VIN after a pause differs from the paused session's VIN or is not received within 5 s, the EVSE shall close the paused session (end reason 'unplugged') and handle the scooter as a new session from B2 with full authentication (code I606).",
  p="VIN wait after pause", mx=5, u="s", tc="TC-SES-01", st="TBC", tbc="TBC-30", state="PAUSE, B2")
S("SES-006", "SN-18", "Energy, duration and pause count of a resumed session shall be accumulated in one session record.", tc="TC-LOG-01", state="PAUSE, D3")
S("SES-007", "SN-07", "A stop by button or app during D3 shall cause a normal shutdown (≥ 100 A/s, start ≤ 1 s) to E1 with code I601; the connector stays latched until the scooter releases it.",
  src=V2 + " Table 1 (No. 3)", tc="TC-SES-02", a="SS-FW, SS-HMI, SS-CON", state="D3, E1")
S("SES-008", "SN-07", "A start by button or app in B4 shall override an active schedule for the current session only.", tc="TC-SES-02", a="SS-FW, SS-HMI, SS-CON", state="B4")
S("SES-009", "SN-12", "After an error shutdown the EVSE shall count recoveries (E3 → B4) per session; after the 3rd recovery within one session it shall stay in E3 until the scooter leaves the bus (no 500H for 1.2 s).",
  p="Retries", mx=3, u="count", tc="TC-FLT-01", st="TBC", tbc="TBC-20", state="E3")
S("SES-010", "SN-12", "If the scooter's CAN is lost in D3 without a prior stop request, the EVSE shall perform an error shutdown (code E304, can_comm_fail = 1) and then treat the session as in PAUSE for resume purposes.",
  r="A brief CAN dropout (connector wiggle, scooter reset) should not cost the user a new authentication; the error shutdown still protects the scooter.", tc="TC-SES-01", state="D3, E3, PAUSE")
S("SES-011", "SN-07", "If 500H ev_charging_enabled = 1 is not received within the permission timeout after the latch is reported, the EVSE shall set request_to_unlock_latch = 1 (with safe_to_unlatch_connector = 1), return to B1 when ev_connector_latch_status = 0, retry the handshake once and then wait for the scooter to leave the bus (code I604).",
  p="Permission timeout", nom=60, u="s", r="Draft V2 sets no limit in B4; without one a scooter could stay latched to a charger that never charges.", src="V900 proposal (Dec 2026)", tc="TC-STM-04", st="TBC", tbc="TBC-31", state="B4")
S("SES-012", "SN-07", "While 500H wait_request_to_delay_energy_transfer = 1 (V1 signal) the permission timer shall be held.", tc="TC-STM-04", st="TBC", tbc="TBC-37", state="B4")
S("SES-013", "SN-18", "In E1, a new permission from the scooter (ev_charging_enabled 0 → 1 with ev_charging_stop_control = 0) shall start a top-up charge from D1.", r="Lets the scooter top up after self-discharge while it stays plugged in.", tc="TC-STM-08", st="TBC", tbc="TBC-43", state="E1")

# ======== COM: CAN details added in Rev C
S("COM-011", "SN-19", "All transmitted frames shall have DLC 8 and unused bits 0, use Intel byte order and the scaling, ranges and value names of DBC LECCS_IS17017-31_V2_V900.dbc. " + NM,
  src=V2 + " Annex FF; DBC LECCS-V900-1.1", m="T, I", tc="TC-COM-02", a="SS-FW")
S("COM-012", "SN-12", "The EVSE shall ignore (count as not received) EV frames with DLC ≠ 8 and shall treat 0xFFFF (Not_Available) in a required 16-bit value as an incompatible value in B2 and as a missing value (error shutdown after 1 s) in D3.",
  tc="TC-COM-04", a="SS-FW")
S("COM-013", "SN-19", "The transmit cycle of 508H–510H and 50AH shall be 100 ms ± 10 ms, and of 584H–587H 1000 ms ± 50 ms, measured on the bus.", p="Cycle jitter", mx=10, u="ms",
  src="Derived; " + V2 + " Figure FF.1", tc="TC-COM-03", a="SS-FW", st="TBC", tbc="TBC-21")
S("COM-014", "SN-19", "With no other node on the bus the EVSE shall keep transmitting without entering bus-off (error-passive on missing acknowledgement is allowed) and shall not occupy more than 10 % of the bus with repeated frames; it shall be error-active again within 1 s after the first acknowledged frame.",
  p="Bus occupancy (alone)", mx=10, u="%", r="Charger transmits first: until the scooter ACKs, every frame gets an ACK error. Single-shot transmission or a retry limit keeps the bus free for the scooter's first frames.", tc="TC-COM-03", a="SS-CTL, SS-FW", st="TBC", tbc="TBC-41")
S("COM-015", "SN-19", "After bus-off the EVSE shall recover per ISO 11898-1 automatically; a bus-off during D3 shall cause an error shutdown (code E304).", tc="TC-COM-04", a="SS-CTL, SS-FW")
S("COM-016", "SN-19", "The EVSE shall transmit digital_communication_toggle = 0 and shall not treat 500H digital_communication_toggle = 1 as a fault; it shall transmit waiting_state_before_charging_start = 0.",
  src="LECCS DBC (V1 signal kept); V900 design", tc="TC-COM-02", st="TBC", tbc="TBC-37")
S("COM-017", "SN-19", "The EVSE IDs in 584H/585H shall be the unit serial number (16 ASCII characters) and the protocol ID in 586H/587H shall be the firmware protocol identifier, both fixed at end-of-line.",
  tc="TC-MFG-01", a="SS-FW")
S("COM-018", "SN-19", "Received values outside the DBC range (e.g. requested_dc_output_current > 20 A) shall be limited to the EVSE limits and logged; they shall never raise the output above the EVSE ratings.", tc="TC-COM-04")

# ======== DCO additions
S("DCO-025", "SN-12", "The output shall never exceed the lowest of: 500H requested_dc_output_current, 508H available_dc_output_current, 20 A, and 750 W ÷ V_OUT; and never exceed 500H dc_output_voltage_limit_parameter + 2 % or 120 V + 2 %.",
  src=V2 + " 6.4.5.2, 6.4.8, 6.4.9", tc="TC-DCO-03", a="SS-DCDC, SS-FW", rk="H")
S("DCO-026", "SN-02", "The output power limit shall be 750 W ± 2 % at the vehicle connector, computed from measured V_OUT and I_OUT at least every 10 ms.", p="Power limit loop", mx=10, u="ms", tc="TC-DCO-01", a="SS-DCDC, SS-FW")

# ======== FLT: fault management (details in the Protection and Error_Codes sheets)
S("FLT-001", "SN-03", "The EVSE shall give every fault a reaction class and a recovery class as listed in the Protection sheet: reaction Info, Derate, Block start, Error shutdown (start ≤ 100 ms, ≥ 200 A/s) or Emergency shutdown (output < 1 A within 30 ms, ≤ 60 V within 1 s); recovery Auto (clears itself), E3 (recoverable, back to B4) or SHUTDOWN (non-recoverable, restart or service).",
  src=V2 + " 6.4.10.3, 6.4.10.4, Table 2; the V900 state machine (Fault state E2 / E3)", tc="TC-FLT-01", st="TBC", tbc="TBC-47")
S("FLT-002", "SN-03", "The EVSE shall implement every row of the Protection sheet: monitored variable, threshold, tolerance, persistence, reaction time, class, action, reset, CAN flags and code.", tc="TC-FLT-01", rk="H")
S("FLT-003", "SN-12", "On an Error or Emergency the EVSE shall in the next cycle set 508H ev_supply_equipment_stop_control = 1 and charging_system_error = 1 (charger or output fault) or ev_supply_equipment_malfunction = 1 (supply or internal fault), the matching 50AH fault bit, ev_supply_equipment_status = 0, ev_supply_equipment_ready = 0 and evse_charging_disable = 1.",
  src=V2 + " Table FF.3, EE.3.5", tc="TC-FLT-01")
S("FLT-004", "SN-12", "Fault flags shall stay set until the cause is gone and the reset condition of the Protection sheet is met; SHUTDOWN flags shall stay set until the restart or service reset.", tc="TC-FLT-01")
S("FLT-005", "SN-12", "An EV-reported fault (500H byte 0 error flags, 503H ev_charging_error, ac_voltage_error, ev_on_board_charger_error) shall cause an error shutdown within 100 ms with code E307; the EVSE shall set only ev_supply_equipment_stop_control, not its own fault bits.",
  src=V2 + " Table 2 (No. 4)", tc="TC-FLT-01")
S("FLT-006", "SN-03", "When several faults are active the highest class shall decide the reaction; every active fault shall be flagged and logged.", tc="TC-FLT-01")
S("FLT-007", "SN-03", "A supply or temperature fault in A shall be transmitted (ev_supply_equipment_malfunction = 1 and the 50AH bit) so a connecting scooter sees it, and no session shall start until it clears.", tc="TC-FLT-01", state="A, B1")
S("FLT-008", "SN-07", "Every fault shall be shown on the status light (fault pattern of its class) and in the app as code plus plain-language text (Error_Codes sheet) within 1 s.", p="Indication delay", mx=1, u="s", tc="TC-HMI-01", a="SS-FW, SS-HMI, SS-CON")
S("FLT-009", "SN-16", "Every fault shall be logged with time, code, state, V_IN, V_OUT, I_OUT, the hottest temperature and the scooter VIN.", tc="TC-LOG-01", a="SS-FW")
S("FLT-010", "SN-03", "The EVSE shall enter SHUTDOWN on: power-on self-test failure; 3 failed D1 tests in one session; absolute output overvoltage (> 150 V); output relay weld (service); 3 insulation trips in 24 h (service); 3 watchdog resets in 1 h (service); reverse current; a power-module fault that persists after 3 module restarts; Charger_OpReq = 0x03.",
  r="The V900 Fault state E3 (non-recoverable) list plus the Rev B lock-out causes. The split between recoverable and non-recoverable faults is a proposal still to confirm (TBC-47).", tc="TC-STM-10", state="SHUTDOWN", st="TBC", tbc="TBC-47")
S("FLT-012", "SN-03", "Faults whose reaction limit is 100 ms or less shall be detected independently of the 50 ms monitoring loop: in a protection task at least every 1 ms, and by hardware comparators for the absolute overvoltage, the hardware current limit and the independent relay path.",
  p="Protection task period", mx=1, u="ms", r="Timing_Budget: a fault seen only by the 50 ms loop would use up to 50 ms of the 30 ms emergency limit (TB-10…TB-15).", src="Derived (Timing_Budget)", tc="TC-FLT-01", a="SS-FW, SS-CTL", st="TBC", tbc="TBC-50", state="All")
S("FLT-011", "SN-03", "The EVSE shall enter SHUTDOWN within 100 ms of a non-recoverable fault being detected, from any state.", p="Entry time", mx=100, u="ms", src="V900 state machine (any state → Shutdown, 100 ms)", tc="TC-STM-10", state="Any → SHUTDOWN")

# ======== INT: controller ↔ power module (II-01)
S("INT-001", "SN-12", "The controller shall command the power module with Charger_OpReq (0x01 enable output, 0x02 disable output, 0x03 shutdown), Charger_CtrlMode (0x01 CC, 0x02 CV, 0x03 charge complete), current set-point (0.1 A) and voltage set-point (0.1 V) at least every 10 ms.",
  p="Command period", mx=10, u="ms", r="V900 internal commands; frame IDs not yet defined.", src="V900 state machine (internal commands)", tc="TC-INT-02", a="SS-CTL, SS-DCDC, SS-FW", st="TBC", tbc="TBC-35")
S("INT-002", "SN-12", "The power module shall report output voltage, output current, temperatures, status and fault bits to the controller at least every 5 ms.", p="Report period", mx=5, u="ms", tc="TC-INT-02", a="SS-DCDC", st="TBC", tbc="TBC-28, TBC-35")
S("INT-003", "SN-03", "The power module shall disable its output when it receives no valid command for 50 ms; the controller shall perform an error shutdown (code E310) when it receives no valid report for 50 ms.", p="Link timeout", mx=50, u="ms", tc="TC-INT-02", a="SS-CTL, SS-DCDC", st="TBC", tbc="TBC-35")
S("INT-004", "SN-12", "The current set-point shall be min(requested_dc_output_current, available_dc_output_current, 750 W ÷ V_OUT, derating limit); the voltage set-point shall be dc_output_voltage_target_parameter, capped at dc_output_voltage_limit_parameter and 120 V.", tc="TC-INT-02", a="SS-FW")
S("INT-005", "SN-12", "Charger_OpReq / Charger_CtrlMode per state shall be as in the States sheet: 0x02 disable in A–B4 and after the output is off; 0x01 enable in D1 (test), D2 and D3; CtrlMode 0x01 CC / 0x02 CV in D3; 0x03 charge complete in E1; 0x03 shutdown in SHUTDOWN and on supply loss.",
  tc="TC-INT-02", a="SS-FW", st="TBC", tbc="TBC-35")
S("INT-006", "SN-03", "A fault reported by the power module shall cause an error shutdown (code E311) and set the matching 50AH bit.", tc="TC-INT-02", a="SS-FW")

# ======== LOG: records and diagnostics
S("LOG-001", "SN-08", "Each session record shall hold: session ID, VIN, start and end time, start and end battery_soc, energy (0.01 kWh), maximum current, maximum connector temperature, number of pauses and retries, and end reason code.", tc="TC-LOG-01", a="SS-FW")
S("LOG-002", "SN-16", "The EVSE shall keep lifetime counters: energy delivered, sessions, relay operations per pole, power-on hours, charging hours, and count per fault code.", tc="TC-LOG-01", a="SS-FW")
S("LOG-003", "SN-16", "Records and counters shall be readable through the app (export as CSV) and, on the fleet variant, through OCPP diagnostics.", tc="TC-LOG-01", a="SS-FW, SS-CON")
S("LOG-004", "SN-16", "Timestamps shall be UTC with the configured offset; the clock shall be set from the app or OCPP and drift ≤ 2 min per month.", p="RTC drift", mx=2, u="min/month", tc="TC-CNX-01", a="SS-CON")
S("LOG-005", "SN-16", "A CAN trace of the last 60 s before any Error shutdown, Emergency shutdown or SHUTDOWN entry shall be stored (ring buffer) for service download.", p="Trace depth", mn=60, u="s", tc="TC-LOG-01", a="SS-FW", pr="D", st="TBC", tbc="TBC-44")

# ======== MFG: production and traceability
S("MFG-001", "SN-16", "Every unit shall pass an end-of-line test: earth continuity, dielectric strength (1 s), insulation resistance, V and I calibration, a full charging session with a scooter simulator (incl. key-ON pause and resume), status light and button, radio, firmware version and configuration check.",
  m="I", tc="TC-MFG-01", a="MFG", pr="M")
S("MFG-002", "SN-16", "End-of-line test time shall not exceed the specified value.", p="EOL time", mx=180, u="s", m="T", tc="TC-MFG-01", a="MFG", pr="D", st="TBC", tbc="TBC-45")
S("MFG-003", "SN-16", "Calibration data shall be stored with a CRC; a CRC or range error shall fail the power-on self-test.", tc="TC-MFG-01", a="SS-FW")
S("MFG-004", "SN-16", "Each unit shall carry a unique serial number (also sent in 584H/585H) and a QR label linking PCBA, power module and cable-assembly lots.", m="I", tc="TC-MFG-01", a="MFG, SS-MEC")
S("MFG-005", "SN-13", "Debug and programming ports shall be locked after end-of-line programming.", m="I, T", tc="TC-CYB-01", a="MFG, SS-FW")

# ======== PRD: product level
S("PRD-001", "SN-01", "The product shall be a wall-mounted home charger for the bundled LECCS scooters, 750 W DC, single tethered Type 7 connector, supplied from a domestic socket.", src="Programme", t="S", m="I", tc="TC-SYS-01", a="SYSTEM")
S("PRD-002", "SN-15", "Two variants shall be offered: V900-B (BLE app) and V900-W (BLE + Wi-Fi + OCPP 1.6J fleet variant), with identical charging behaviour.", src="Programme", t="S", m="I", tc="TC-SYS-01", a="SYSTEM", pr="D")
S("PRD-003", "SN-14", "The package shall contain the charger with tethered cable, wall bracket with fixings, quick guide (English, Hindi) and warranty card.", src="Programme", t="S", m="I", tc="TC-SYS-01", a="DOCS")
S("PRD-004", "SN-02", "A 2.56 kWh 16S LFP scooter pack shall charge from 20 % to 100 % in not more than the specified time at 230 V and 25 °C.", p="Charge time 20→100 %", mx=3.5, u="h",
  r="Simulator: 2 h 57 min at 750 W incl. the CV phase; 3.5 h leaves margin for the BMS taper.", src="Programme", t="S", tc="TC-PRD-01", a="SYSTEM")
S("PRD-005", "SN-10", "Warranty shall be 2 years; design life 8 years at 2 sessions per day (SYS-RAM-002).", src="Programme", t="S", m="A", tc="TC-RAM-01", a="SYSTEM")
S("PRD-006", "SN-09", "Unit production cost shall not exceed the programme target.", p="Cost target", u="INR", src="Programme", t="S", m="A", tc="TC-PRD-01", a="SYSTEM", st="TBC", tbc="TBC-46")
S("PRD-007", "SN-01", "The compatibility list (scooter models and BMS firmware versions that meet interface requirement IR-01) shall be published with each firmware release.", src="Programme", t="S", m="I", tc="TC-INT-01", a="DOCS", tbc="TBC-25")
S("PRD-008", "SN-07", "A first-time user shall be able to charge a paired scooter with no action other than plugging in; pairing a new scooter shall take ≤ 2 min with the app.", p="Pairing time", mx=2, u="min", src="Programme", t="S", m="D", tc="TC-PRD-01", a="SYSTEM")
