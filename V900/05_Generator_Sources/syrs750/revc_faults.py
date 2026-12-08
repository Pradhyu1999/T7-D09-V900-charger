# -*- coding: utf-8 -*-
"""Fault management data for the Fault_Management sheet of SE-SyRS-V900-001 Rev C (750 W).
One entry per Protection row: how the fault is entered with and without output, what the charger does while it is
active, when it clears, the state after it clears, the recovery class and the limit. Rule IDs refer to the States sheet."""
import revc_tables as TB

# ------------------------------------------------------------------ recovery classes
AUTO, AUTOX, AUTOP, REPLUG, BLOCK, DERATE, NRR, NRR3, NRS, POWER, INFO = (
    "Auto-recoverable", "Auto-recoverable, escalates", "Auto-recoverable via PAUSE", "Recoverable after re-plug", "Start blocked (auto)",
    "Derating only (auto)", "Non-recoverable: restart", "Non-recoverable after 3 attempts: restart", "Non-recoverable: service", "Restart at power-up (auto)", "Information")

ACT_E3 = ("E3 (AC-E3-01): output off, relays open, Charger_OpReq = 0x02; fault flags and ev_supply_equipment_stop_control = 1 held (FLT-003, FLT-004); "
          "reset condition checked every cycle; safe_to_unlatch_connector = 1 once < 1 A and ≤ 60 V; event logged (FLT-009)")
ACT_SD = ("SHUTDOWN (AC-SHUTDOWN-01): output locked off; charging_system_error = 1, ev_supply_equipment_stop_control = 1 and the 50AH bit held; "
          "CAN keeps transmitting; 60 s CAN trace frozen; the button shows the code again (AC-SHUTDOWN-05)")
AFTER_E3 = ("B4 (AC-E3-02 → EC-B4-02) when the cause is cleared and a 500H and a 503H with latch = 1 arrive after entering E3; the D1 tests run again before charging. "
            "A if the scooter is silent for 1.2 s (AC-E3-05)")
AFTER_RESTART = "Power cycle → INIT self-test → A, or PAUSE with an interrupted session inside its resume window (AC-SHUTDOWN-03, AC-INIT-03, AC-INIT-04); SHUTDOWN again if the self-test fails"
AFTER_SERVICE = "Service reset in the owner's app → INIT self-test → A (AC-SHUTDOWN-04, EC-INIT-02); the cause stays stored over power cycles until then"
LIM_E3 = "3 recoveries per session (SES-009); after the 3rd: E3 until the scooter leaves (AC-E3-03)"
LIM_ATT = "3rd failed attempt blocks the connection until the scooter is silent for 1.2 s (EC-A-03, AC-A-03)"
NO_SUP = ("Flags set, no start, state kept: A (AC-A-04), B1 (AC-B1-03, 6 s timer held), B4 (AC-B4-11, permission timer held), PAUSE (AC-PAUSE-08, window keeps running), "
          "E1 (AC-E1-04). B2–B3: handshake continues, start held at B4. SLEEP wakes to A (AC-SLEEP-02)")
NO_TEMP = "Trip level: flags set, no start: A (AC-A-04), B4 (AC-B4-11), PAUSE (AC-PAUSE-08), E1 (AC-E1-04)"
NO_INT = "Flags set; start held at B4 (AC-B4-11)"
NOT_IDLE = "— (only while the output is on)"
OUT_ERR = "D1: test voltage off → E3 (AC-D1-10). D2: → D4 → E3 (AC-D2-06). D3: error shutdown, start ≤ 100 ms, ≥ 200 A/s → D4 → E3 (AC-D3-11, AC-D4-07)"
OUT_EMG = "D1: test voltage off → E3 (AC-D1-10). D2 / D3: output < 1 A within 30 ms, relays open, ≤ 60 V within 1 s → D4 → E3 (AC-D2-06, AC-D3-12, AC-D4-07)"
OUT_D3E = "D3: error shutdown, start ≤ 100 ms, ≥ 200 A/s → D4 → E3 (AC-D3-11, AC-D4-07)"
ACT_DER = "Charging continues at the reduced current; the limit is re-evaluated, ≤ 1 change per 20 s (AC-D3-04)"
ACT_BLK = "No output; flag held while active"

CLASSES = [  # (class, what happens, while active, state after it clears, limit)
    (AUTO, "Error or emergency shutdown while the output is on (D1–D4) → E3. The charger restarts the same session by itself. With no output on, a supply or temperature fault only sets flags and holds the start.",
     ACT_E3, AFTER_E3 + ". No output was on: the held start continues", LIM_E3),
    (AUTOX, "As Auto-recoverable, plus a repeat counter that ends in SHUTDOWN.", ACT_E3 + " (E501: the controller reboots through INIT instead)",
     AFTER_E3 + ". E501: INIT → A or PAUSE", "E209: 3 trips in 24 h → SHUTDOWN (service). E310 / E311: 3 module restarts → SHUTDOWN (restart). E501: 3 resets in 1 h → SHUTDOWN (service)"),
    (AUTOP, "CAN loss: error shutdown → E3, then the paused-session rules (SES-010).", ACT_E3 + "; can_comm_fail = 1",
     "Scooter silent 1.2 s with a resumable session → PAUSE (AC-E3-04); same VIN back within the resume window → B3 (AC-PAUSE-04), D1 tests again. Frames back while still latched in E3 → B4 (AC-E3-02)",
     LIM_E3 + "; resume window 10 min (TBC-30)"),
    (REPLUG, "Found before the relays close; the charger waits in E3 and does not retry in this session.", ACT_E3, "A when the scooter leaves (AC-E3-05); the next plug-in is a new session", "—"),
    (BLOCK, "Found before any energy transfer. The charger holds the start, or ends the attempt and returns to A.", ACT_BLK,
     "The held step continues (B1 → B2, B4 → D1), or A and a new attempt with the next 500H", LIM_ATT + "; failed authentication blocks at once (I603)"),
    (DERATE, "Charging continues in D3 at a reduced current.", ACT_DER, "D3 at the full current again (restored in steps, ≤ 1 per 20 s)", "Escalates to the trip of the matching code (E103, E110, E108, E401, E402, E404)"),
    (NRR, "SHUTDOWN from any state within 100 ms (FLT-010, FLT-011).", ACT_SD, AFTER_RESTART, "—"),
    (NRR3, "D1 test failed: retried; the 3rd failure in one D1 start → SHUTDOWN.", "Attempts 1–2: test voltage off, no flag (AC-D1-04). Then " + ACT_SD, AFTER_RESTART, "3 attempts per D1 start"),
    (NRS, "SHUTDOWN; the cause is stored in NVM and survives power cycles.", ACT_SD + "; E212: safe_to_unlatch_connector = 0 while the connector side is > 60 V (AC-SHUTDOWN-02)", AFTER_SERVICE, "—"),
    (POWER, "The controller loses its supply or is held in reset; the relays drop out (fail-safe).", "Charger unpowered or in reset; session record saved within 20 ms (STM-032)",
     "INIT self-test at power-up → PAUSE if the interrupted session is inside its resume window (AC-INIT-04), else A (AC-INIT-03)", "—"),
    (INFO, "No fault reaction; the normal state flow handles it.", "—", "As in the row", "—"),
]

# ------------------------------------------------------------------ per Protection row
# key: Protection ID -> (recovery class, no output on, output on (D1–D4), while active, state after it clears, limit, status light / app, extra requirements)
FM = {
 "P-01": (AUTO, NO_SUP, OUT_ERR, ACT_E3, AFTER_E3 + ". No output was on: the held start continues", LIM_E3, "Supply fault (amber 1 Hz) with no output; Fault (red, 1 blink) in E3", "SYS-FLT-007"),
 "P-02": (AUTO, NO_SUP, OUT_EMG + ". Power module off within 10 ms", ACT_E3, AFTER_E3 + ". No output was on: the held start continues", LIM_E3, "Supply fault (amber 1 Hz) with no output; Fault (red, 1 blink) in E3", "SYS-FLT-007"),
 "P-03": (AUTO, NO_SUP, OUT_ERR, ACT_E3, AFTER_E3 + ". No output was on: the held start continues", LIM_E3, "Supply fault (amber 1 Hz) with no output; Fault (red, 1 blink) in E3", "SYS-FLT-007"),
 "P-04": (DERATE, NOT_IDLE, "D3: available_dc_output_current reduced to keep the input within rating (AC-D3-04)", ACT_DER, "D3 at the full current after V_IN > 210 V for 20 s", "Below 180 V for 1 s → E103", "Derated (amber chase)", ""),
 "P-05": (DERATE, NOT_IDLE, "D3: PFC limits the input current; lower current advertised (AC-D3-04)", ACT_DER, "D3 at the full current when the input current allows", "Above 5.5 A for 5 s → E110", "Derated (amber chase)", ""),
 "P-06": (AUTO, NOT_IDLE, "D2: → D4 → E3 (AC-D2-06). " + OUT_D3E, ACT_E3, AFTER_E3, LIM_E3, "Fault (red, 1 blink)", ""),
 "P-07": (AUTO, NO_SUP, OUT_ERR, ACT_E3, AFTER_E3 + ". No output was on: the held start continues", LIM_E3, "Supply fault (amber 1 Hz) with no output; Fault (red, 1 blink) in E3", "SYS-FLT-007"),
 "P-08": (POWER, "Charger loses power; relays drop out", "Output off; session record saved within 20 ms (STM-032)", "Charger unpowered; CAN may stop with the auxiliary supply",
          "Power back → INIT → PAUSE if the session is inside its resume window (AC-INIT-04, SES-004), else A (AC-INIT-03)", "—", "Off, then Starting up (white sweep)", "SYS-SES-004"),
 "P-09": (BLOCK, "Flags set (ev_supply_equipment_malfunction, earth_fault); no start: A (AC-A-04), B1 (AC-B1-03), B4 (AC-B4-11)",
          "— (not monitored while charging; PE presence circuit not in the current hardware, TBC-29)", ACT_BLK + "; re-checked continuously (2 s persistence)", "The held start continues (B1 → B2, B4 → D1)", "—", "Supply fault (amber 1 Hz)", "SYS-FLT-007"),
 "P-10": (AUTO, NO_TEMP, "D3: input current halved from 60 °C (AC-D3-04); trip at 70 °C → error shutdown → D4 → E3 (AC-D3-11)", ACT_E3,
          AFTER_E3 + " (below 50 °C)", LIM_E3, "Derated (amber) from 60 °C; Fault (red, 1 blink) in E3", ""),
 "P-11": (AUTO, "PFC limited cycle by cycle; above 100 ms: flags set, start held at B4 (AC-B4-11)", "PFC limited cycle by cycle (≤ 10 µs); above 100 ms → error shutdown → D4 → E3 (AC-D3-11)", ACT_E3,
          AFTER_E3 + " (1 s after the bulk voltage is normal)", LIM_E3, "Fault (red, 1 blink) in E3", ""),
 "P-12": (AUTO, NOT_IDLE, OUT_D3E, ACT_E3, AFTER_E3, LIM_E3, "Fault (red, 2 blinks)", ""),
 "P-13": (AUTO, NOT_IDLE, "Cycle-by-cycle current limit (≤ 10 µs); above 100 ms → D4 → E3 (AC-D2-06, AC-D3-11)", ACT_E3, AFTER_E3, LIM_E3, "Fault (red, 2 blinks)", ""),
 "P-14": (AUTO, NOT_IDLE, OUT_D3E, ACT_E3, AFTER_E3, LIM_E3, "Fault (red, 2 blinks)", ""),
 "P-15": (AUTO, NOT_IDLE, "D2 / D3: output < 1 A within 30 ms, relays open, discharge → D4 → E3 (AC-D2-06, AC-D3-12). Recovery split open (TBC-47)", ACT_E3, AFTER_E3, LIM_E3, "Fault (red, 2 blinks)", ""),
 "P-16": (NRR, "Safety path keeps the relays open → SHUTDOWN within 100 ms (FLT-011, EC-SHUTDOWN-01)", "≤ 30 ms: relays opened by the safety path, discharge → D4 → SHUTDOWN (AC-D3-13, AC-D4-08)", ACT_SD,
          AFTER_RESTART, "—", "Shutdown (red 4 Hz); app: switch off and on", "SYS-FLT-010, SYS-FLT-011"),
 "P-17": (AUTO, NOT_IDLE, OUT_D3E, ACT_E3, AFTER_E3, LIM_E3, "Fault (red, 2 blinks)", ""),
 "P-18": (NRR3, NOT_IDLE, "D1: test voltage off, discharge to ≤ 60 V, repeat within 1 s (AC-D1-04); 3rd failure → SHUTDOWN with short_circuit_detected = 1 (AC-D1-05, EC-SHUTDOWN-03)",
          "Attempts 1–2: no flag. After the 3rd: " + ACT_SD, AFTER_RESTART, "3 attempts per D1 start", "Connected (blue) during retries; then Shutdown (red 4 Hz)", "SYS-FLT-010"),
 "P-19": (NRR3, NOT_IDLE, "D1: relays stay open, repeat within 1 s (AC-D1-04); 3rd failure → SHUTDOWN with ev_supply_equipment_malfunction = 1 (AC-D1-05, EC-SHUTDOWN-03)",
          "Attempts 1–2: no flag. After the 3rd: " + ACT_SD, AFTER_RESTART, "3 attempts per D1 start", "Connected (blue) during retries; then Shutdown (red 4 Hz)", "SYS-FLT-010"),
 "P-20": (AUTOX, NOT_IDLE, OUT_D3E, ACT_E3, AFTER_E3, LIM_E3 + ". 3 trips within 24 h → SHUTDOWN (service) (AC-E3-06)", "Fault (red, 2 blinks); Shutdown (red 4 Hz) after the 3rd in 24 h", "SYS-FLT-010"),
 "P-21": (NRR, NOT_IDLE, "D2 / D3: relays open within 30 ms → D4 → SHUTDOWN (AC-D2-06, AC-D3-13, AC-D4-08)", ACT_SD, AFTER_RESTART, "—", "Shutdown (red 4 Hz); app: switch off and on", "SYS-FLT-010, SYS-FLT-011"),
 "P-22": (REPLUG, NOT_IDLE, "D1: relay closure blocked → E3 (AC-D1-02, EC-E3-02)", ACT_E3 + "; no recovery while the scooter stays",
          "A when the scooter leaves (AC-E3-05); the next plug-in is a new session", "—", "Fault (red, 2 blinks)", ""),
 "P-23": (NRS, NOT_IDLE, "D1 weld pre-check → SHUTDOWN (AC-D1-09). D4, 500 ms after the relays open → SHUTDOWN (AC-D4-03)",
          ACT_SD + "; cause stored in NVM; safe_to_unlatch_connector = 0 while the connector side is > 60 V (AC-SHUTDOWN-02); app alert", AFTER_SERVICE, "—", "Shutdown (red 4 Hz); app: contact service", "SYS-FLT-010, SYS-FLT-011"),
 "P-24": (AUTO, NOT_IDLE, "D2: output off before any current → E3 (AC-D2-03, EC-E3-02)", ACT_E3, AFTER_E3, LIM_E3, "Fault (red, 2 blinks)", ""),
 "P-25": (AUTO, NOT_IDLE, "D2–D4: output < 1 A within 30 ms of the frame → D4 → E3 (AC-D2-06, AC-D3-12)", ACT_E3,
          "B4 when the scooter re-latches (503H latch = 1 received after entering E3, AC-E3-02); A if it leaves (AC-E3-05)", LIM_E3, "Fault (red, 3 blinks)", ""),
 "P-26": (AUTOP, "— (only in a session, D1–D4)", "D1 → E3 (AC-D1-08). D2 / D3: error shutdown, start ≤ 100 ms after the 1000 ms timeout, ≥ 200 A/s → D4 → E3 (AC-D2-05, AC-D3-09)",
          ACT_E3 + "; can_comm_fail = 1", "Scooter silent 1.2 s with a resumable session → PAUSE (AC-E3-04); same VIN back within 10 min → B3 (AC-PAUSE-04), D1 again; frames back while latched in E3 → B4 (AC-E3-02); window over → A (AC-PAUSE-07)",
          LIM_E3 + "; resume window 10 min (TBC-30)", "Fault (red, 3 blinks); then Paused (blue slow blink)", "SYS-SES-010"),
 "P-27": (BLOCK, "B1 / B2: charging_system_error = 1 for 2 s → A (AC-B1-04, AC-B2-04); failed attempt + 1 (EC-A-03)", NOT_IDLE, ACT_BLK + " (2 s)",
          "A; the next 500H starts a new attempt (AC-A-02)", LIM_ATT, "Connected (blue), then Ready", ""),
 "P-28": (BLOCK, "B2: ev_incompatibility kept at 1, values re-checked every frame (AC-B2-03); after 6 s → A with charging_system_error = 1 for 2 s (AC-B2-04). B2A: → A at once (AC-B2A-06). PAUSE: incompatible for 6 s → A (AC-PAUSE-06)",
          NOT_IDLE, ACT_BLK, "B2A if the values become compatible within the 6 s (AC-B2-02); otherwise A", LIM_ATT, "Connected (blue), then Ready", ""),
 "P-29": (AUTO, "B4: start held while the flag is set (AC-B4-11)", "D1: → E3 (AC-D1-10). D2: → D4 → E3 (AC-D2-06). D3: error shutdown ≥ 200 A/s → D4 → E3; only ev_supply_equipment_stop_control set (AC-D3-10, FLT-005)",
          ACT_E3 + " (the charger sets none of its own fault bits)", "B4 when the scooter clears its flags (AC-E3-02); A if it leaves. A scooter stop with CAN off and the flag set ends the session (AC-D4-09)", LIM_E3, "Fault (red, 3 blinks)", "SYS-FLT-005"),
 "P-30": (AUTO, NOT_IDLE, "D3: < 1 A within 30 ms, relays opened by the safety path → D4 → E3 (AC-D3-12). Recovery split open (TBC-47)", ACT_E3,
          "B4 when the scooter is back with latch = 1 (frames received after entering E3, AC-E3-02); A if it was pulled out (AC-E3-05)", LIM_E3, "Fault (red, 3 blinks)", ""),
 "P-31": (BLOCK, "B3: charging_system_error = 1 for 2 s → A (AC-B3-02); failed attempt + 1 (EC-A-05)", NOT_IDLE, ACT_BLK + " (2 s)", "A; the next 500H starts a new attempt (AC-A-02)", LIM_ATT, "Connected (blue), then Ready", ""),
 "P-32": (AUTO, NO_TEMP + "; B1 start threshold 80 °C (W406)", "D3: derate from 85 °C (AC-D3-04); trip at 95 °C → error shutdown → D4 → E3 (AC-D3-11)", ACT_E3,
          AFTER_E3 + " (below 80 °C)", LIM_E3, "Derated (amber) from 85 °C; Fault (red, 4 blinks) in E3", ""),
 "P-33": (AUTO, NO_TEMP, "D3: derate from 110 °C (AC-D3-04); trip at 125 °C → error shutdown → D4 → E3 (AC-D3-11)", ACT_E3, AFTER_E3 + " (below 100 °C)", LIM_E3, "Derated (amber) from 110 °C; Fault (red, 4 blinks) in E3", ""),
 "P-34": (DERATE, NOT_IDLE, "D3: power reduced so the outer surface stays ≤ 60 °C (AC-D3-04)", ACT_DER, "D3 at the full current when the surface model allows", "—", "Derated (amber chase)", ""),
 "P-35": (AUTO, NOT_IDLE, "D3: current reduced linearly from 70 °C (AC-D3-04); trip at 90 °C → error shutdown → D4 → E3 (AC-D3-11)", ACT_E3, AFTER_E3 + " (below 60 °C)", LIM_E3,
          "Derated (amber) from 70 °C; Fault (red, 4 blinks) in E3", ""),
 "P-36": (DERATE, "Flag only; the next charge is limited to 10 A", "D3: available current capped at 10 A (AC-D3-04)", ACT_DER, "Full current when the sensor reading is back in range", "—", "Derated (amber chase)", ""),
 "P-37": (BLOCK, "B1: over_temperature = 1, ev_supply_equipment_malfunction = 1; 6 s handshake timer held; re-checked every 1 s (AC-B1-02)", NOT_IDLE, ACT_BLK,
          "B2 when below 80 °C (AC-B1-01): the handshake continues", "— (waits while the scooter stays)", "Supply fault (amber 1 Hz)", ""),
 "P-38": (AUTOX, "Any state: outputs off within 100 ms by the safety path; the controller reboots → INIT", "As left: relays opened by the safety path within 100 ms; reboot → INIT",
          "Reboot: INIT self-test (≤ 3 s)", "INIT → PAUSE if a session was interrupted inside its resume window (AC-INIT-04), else A (AC-INIT-03)",
          "3 resets within 1 h → SHUTDOWN (service) (FLT-010)", "Starting up (white sweep); Shutdown (red 4 Hz) after the 3rd in 1 h", "SYS-FLT-010"),
 "P-39": (NRR, "INIT: any check fails or not finished in 3 s → SHUTDOWN (AC-INIT-05, EC-SHUTDOWN-02)", "— (INIT only)", ACT_SD, AFTER_RESTART, "—", "Shutdown (red 4 Hz); app: switch off and on", "SYS-FLT-010"),
 "P-40": (POWER, "Relay coils lose supply (relays open, fail-safe); the supervisor holds the controller in reset", "As left: relays drop out within 1 ms", "Controller in reset",
          "Rails back ≥ 90 % → INIT self-test → PAUSE (AC-INIT-04) or A (AC-INIT-03)", "—", "Off, then Starting up (white sweep)", ""),
 "P-41": (AUTOX, NO_INT, "Module disables itself 50 ms after the last command. D1: → E3 (AC-D1-10). D2: → D4 → E3 (AC-D2-06). D3: → D4 → E3 (AC-D3-11)", ACT_E3,
          AFTER_E3 + " (link back)", LIM_E3 + ". 3 module restarts without success → SHUTDOWN (restart) (AC-E3-06, FLT-010)", "Fault (red, 3 blinks)", "SYS-FLT-010"),
 "P-42": (AUTOX, NO_INT, "D3: current reduced first; if it persists → error shutdown ≤ 100 ms → D4 → E3 (AC-D3-11)", ACT_E3, AFTER_E3 + " (module fault cleared)",
          LIM_E3 + ". 3 module restarts without success → SHUTDOWN (restart) (AC-E3-06, FLT-010)", "Derated (amber), then Fault (red, 3 blinks)", "SYS-FLT-010"),
 "P-43": (INFO, NOT_IDLE, "D3: normal shutdown ≥ 100 A/s, start ≤ 30 ms → D4 → E1 (AC-D3-07, AC-D4-04)", "—", "E1 (Complete); A when the scooter's CAN stops (AC-E1-02)", "—", "Complete (green)", ""),
 "P-44": (INFO, "No state change; schedules and limits kept; events buffered", "Charging continues", "—", "—", "—", "No change; app shows offline", ""),
 "P-45": (BLOCK, "B2A: ev_authentication_status = 1 Failed for 2 s → A (AC-B2A-05, EC-A-04); connection blocked", NOT_IDLE, ACT_BLK + " (2 s)",
          "A; blocked until the scooter is silent for 1.2 s or the owner approves the VIN (AC-A-03)", "Blocked at once", "Ready; app: scooter refused", ""),
 "P-46": (INFO, "B4: request_to_unlock_latch = 1 with safe_to_unlatch_connector = 1 (AC-B4-07)", NOT_IDLE, "—",
          "Scooter unlatches → B1 for one more handshake (AC-B4-08); after a second timeout: wait for the scooter to leave", "2 unlock requests per connection", "Waiting for scooter (blue steady)", ""),
 "P-47": (INFO, NOT_IDLE, "D3 scooter stop: 200 A/s → D4 → PAUSE when the CAN stops for 1.2 s below 100 % (AC-D3-06, AC-D4-06)", "—",
          "PAUSE: same VIN within 10 min → B3 (AC-PAUSE-04); otherwise A (AC-PAUSE-07)", "Resume window 10 min (TBC-30)", "Paused (blue slow blink)", ""),
 "P-48": (INFO, "PAUSE: different VIN or no VIN within 5 s → paused session closed → B2A (AC-PAUSE-05)", NOT_IDLE, "—", "B2A: the new scooter is authenticated", "—", "Waiting for approval if the VIN is unknown", ""),
 "P-49": (BLOCK, "B4: no start, waits (AC-B4-05)", NOT_IDLE, ACT_BLK, "D1 when ev_charging_position = 0 and permission is given (AC-B4-01)", "—", "Waiting for scooter (blue steady)", ""),
 "P-50": (INFO, "B1–B4, E1, E3: no 500H for 1.2 s with the output off → A (EC-A-02)", "D1 → A (EC-A-02)", "—", "A: standby values; attempt counter and connection block reset", "—", "Ready (green dim)", ""),
}
assert set(FM) == {p[0] for p in TB.PROT}, set(FM) ^ {p[0] for p in TB.PROT}

# first data row of the per-fault table on the Fault_Management sheet (title 1–4, section 6, class header 7, classes from 8, gap, section, header)
FM0 = 8 + len(CLASSES) + 3

GROUP = {"1": "Supply", "2": "Output", "3": "Scooter / CAN", "4": "Temperature", "5": "Internal", "6": "Session"}

# ------------------------------------------------------------------ fault reaction by state
STATE_COLS = ["Supply or temperature fault (no output on)", "Error-class fault", "Emergency-class fault", "Non-recoverable fault", "CAN timeout (E304)", "Scooter-reported error (E307)"]
NR_GEN = "SHUTDOWN within 100 ms (FLT-011, EC-SHUTDOWN-01 'any state'; no row in this state, OP-3)"
BY_STATE = [
 ("INIT", "— (self-test only)", "—", "—", "Any self-test failure → SHUTDOWN, E502 (AC-INIT-05)", "— (no CAN in INIT, AC-INIT-02)", "—"),
 ("A", "Flags set, no start, stay (AC-A-04)", "Supply faults as left; others need the output on", "E102 as left", "SHUTDOWN (AC-A-07)", "—", "—"),
 ("SLEEP", "Wakes → A (AC-SLEEP-02), then as A", "As left", "As left", "Wakes → A → SHUTDOWN (AC-SLEEP-02, AC-A-07)", "—", "—"),
 ("UNAV", "Sessions already blocked; flags shown", "As left", "As left", NR_GEN, "—", "—"),
 ("B1", "Stay, 6 s timer held (AC-B1-02 W406, AC-B1-03)", "As left", "—", NR_GEN, "Silent 1.2 s → A (AC-B1-05)", "—"),
 ("B2", "Handshake continues; start held at B4", "As left", "—", NR_GEN, "Silent 1.2 s → A (AC-B2-05)", "—"),
 ("B2A", "Handshake continues; start held at B4", "As left", "—", NR_GEN, "Silent 1.2 s → A (AC-B2A-07)", "—"),
 ("B3", "Latch check continues; start held at B4", "As left", "—", NR_GEN, "Silent 1.2 s → A (AC-B3-03)", "—"),
 ("B4", "Stay, no start, permission timer held (AC-B4-11)", "As left", "—", NR_GEN, "Silent 1.2 s → A (AC-B4-10)", "Stay, no start (AC-B4-11)"),
 ("D1", "Test voltage off → E3 (AC-D1-10)", "Test voltage off → E3 (AC-D1-10)", "Test voltage off → E3 (AC-D1-10)",
  "3rd failed test → SHUTDOWN (AC-D1-05); weld pre-check → SHUTDOWN (AC-D1-09); others: FLT-011", "→ E3 (AC-D1-08)", "→ E3 (AC-D1-10)"),
 ("D2", "→ D4 → E3 (AC-D2-06)", "→ D4 → E3 (AC-D2-06)", "< 1 A in 30 ms → D4 → E3 (AC-D2-06)", "→ D4 → SHUTDOWN (AC-D2-06, AC-D4-08)", "→ D4 → E3 (AC-D2-05)", "→ D4 → E3 (AC-D2-06)"),
 ("D3", "Derate (AC-D3-04); trip → D4 → E3 (AC-D3-11)", "≥ 200 A/s → D4 → E3 (AC-D3-11, AC-D4-07)", "< 1 A in 30 ms → D4 → E3 (AC-D3-12, AC-D4-07)",
  "→ D4 → SHUTDOWN (AC-D3-13, AC-D4-08)", "≥ 200 A/s → D4 → E3 (AC-D3-09); silent → PAUSE (AC-E3-04)", "≥ 200 A/s → D4 → E3 (AC-D3-10)"),
 ("PAUSE", "Flags set; resume held, window keeps running (AC-PAUSE-08)", "As left", "—", NR_GEN, "— (scooter already silent)", "—"),
 ("D4", "Ramp-down continues", "Output off → E3 (AC-D4-07); new fault during a normal ramp-down: OP-1", "Output off → E3 (AC-D4-07); OP-1",
  "Output off → SHUTDOWN (AC-D4-08); weld → SHUTDOWN (AC-D4-03)", "—", "Scooter stop, CAN off, flag set → A (AC-D4-09)"),
 ("E1", "Flags set only (AC-E1-04)", "As left", "—", NR_GEN, "Silent 1.2 s → A (AC-E1-02)", "—"),
 ("E3", "Waits for the reset condition (AC-E3-01)", "Waits for the reset condition (AC-E3-01)", "Waits for the reset condition (AC-E3-01)",
  "→ SHUTDOWN, also when a repeat count is reached (AC-E3-06)", "Silent 1.2 s → PAUSE (AC-E3-04) or A (AC-E3-05)", "Waits until the scooter clears its flags (AC-E3-02)"),
 ("SHUTDOWN", "Flags held, output locked off (AC-SHUTDOWN-01)", "As left", "As left", "Restart → INIT (AC-SHUTDOWN-03); service reset → INIT (AC-SHUTDOWN-04)", "Keeps transmitting", "—"),
]
assert [x[0] for x in BY_STATE] == [s["st"] for s in TB.STATES], ([x[0] for x in BY_STATE], [s["st"] for s in TB.STATES])

OPEN = [
 ("OP-1", "Fault during a ramp-down", "A new fault during a normal ramp-down (D4 after a user, end-of-charge or scooter stop) has no row. FLT-006 (highest class decides) applies, but the end state is not defined: going to E3 would let the recovery restart a charge the user stopped.",
  "Emergency fault: force < 1 A within 30 ms. Recoverable fault: flags set and logged, the stop still decides the end state (E1, PAUSE or A). Non-recoverable: SHUTDOWN (AC-D4-08).", "Open: decide at SRR"),
 ("OP-2", "Recovery split", "Recovery split TBC-47: the V900 state-machine drawing makes DC overvoltage / overcurrent, scooter-reported errors and current collapse non-recoverable; this sheet keeps them auto-recoverable with the 3-per-session limit.",
  "Safety engineer to confirm against HARA H-04, H-06, H-14.", "Open: TBC-47, SRR"),
 ("OP-3", "Non-recoverable fault per state", "Non-recoverable faults in UNAV, B1–B4, PAUSE and E1 rely on the generic rule (FLT-011, EC-SHUTDOWN-01 'any state'); those states have no action condition of their own.",
  "Add one 'Non-recoverable fault → SHUTDOWN' action condition per state, or accept the generic rule and test it in each state (TC-STM-10).", "Open"),
 ("OP-4", "Earth fault (PE)", "Earth fault / PE absent (E107) needs a PE presence circuit that is not in the current hardware, and is not monitored while charging.", "Hardware decision (TBC-29).", "Open: TBC-29"),
 ("OP-5", "Live output after a stop", "After a stop, a 72 V scooter that keeps its contactor closed holds the connector above 60 V; D4 has no time limit, so the charger can wait there for ever.",
  "After 2 s: E3 with a new code ('scooter kept the output live'), safe_to_unlatch_connector = 0 until ≤ 60 V, no automatic restart, A when the scooter leaves.", "Open: decision pending"),
 ("C-20", "Fixed (Changes C-20)", "Found while building this sheet and fixed in the States sheet: (1) a fault in B4 did not hold the start (FLT-007): new AC-B4-11; (2) D1 had no row for a supply, temperature, internal or scooter fault during the tests: new AC-D1-10 → E3; (3) P-40 auxiliary-rail undervoltage: recovery stated as a restart through INIT.",
  "Done", "Closed"),
]

# ------------------------------------------------------------------ the six lead columns (requirement ID, CAN signal, category, fault name, trigger, recovery condition)
import re as _re
_M508 = {"charging_system_error": "508H charging_system_error = 1",
         "charging_system_error + ev_supply_equipment_malfunction": "508H charging_system_error = 1, ev_supply_equipment_malfunction = 1",
         "ev_authentication_status = 1": "508H ev_authentication_status = 1 (Failed) for 2 s",
         "ev_incompatibility": "508H ev_incompatibility = 1",
         "ev_supply_equipment_malfunction": "508H ev_supply_equipment_malfunction = 1",
         "ev_supply_equipment_stop_control": "508H ev_supply_equipment_stop_control = 1",
         "request_to_unlock_latch = 1": "508H request_to_unlock_latch = 1; 50AH safe_to_unlatch_connector = 1",
         "— (ev_supply_equipment_stop_control = 1 only)": "508H ev_supply_equipment_stop_control = 1 only; no charger fault bit (FLT-005)", "—": ""}
_CAN_OVR = {"W104": "508H available_dc_output_current reduced (no fault flag)", "W105": "508H available_dc_output_current reduced (no fault flag)",
            "W403": "508H available_dc_output_current reduced (no fault flag)", "W405": "508H available_dc_output_current capped at 10 A (no fault flag)",
            "E305": "508H charging_system_error = 1 for 2 s", "E309": "508H charging_system_error = 1 for 2 s",
            "E306": "508H ev_incompatibility = 1 (kept); charging_system_error = 1 for 2 s at the 6 s timeout",
            "I602": "— (no CAN change)", "I605": "PAUSE values: 508H ev_authentication_status = 2, evse_charging_disable = 1, ev_supply_equipment_status = 0",
            "I606": "508H ev_authentication_status = 0 (new session)", "I607": "— (no flag; the charger waits)", "—": "— (standby values in the next cycle)"}
_RESET = {"Cause gone": "Cause gone (value back within the limit)", "Next attempt": "Nothing to clear: the next 500H starts a new attempt",
          "Next recovery attempt": "Input current within the limit at the next recovery attempt", "—": "Nothing to clear",
          "Auto": "Value back within the limit", "Reboot": "Controller rebooted and the power-on self-test passed", "Next start": "Nothing to clear: the next start is normal"}

def req_id(p):
    ids = _re.findall(r"SYS-[A-Z]{3}-\d{3}", p[18]) + _re.findall(r"SYS-[A-Z]{3}-\d{3}", FM[p[0]][7])
    ids = list(dict.fromkeys(ids))
    if not ids:
        return "SYS-FLT-002 (Protection row " + p[0] + "; derived: " + p[18].replace("Derived (", "").rstrip(")") + ")"
    return ", ".join(ids)

def can_signal(p):
    code = p[17] if p[17] != "—" else "—"
    if code in _CAN_OVR: return _CAN_OVR[code]
    out = [_M508[p[14]]] if _M508.get(p[14]) else []
    b = p[15]
    if b not in ("—", "— (no 50AH bit)"):
        out.append("50AH " + (b.replace(" (while still powered)", " = 1 (while the charger still has power)") if "(" in b else b + " = 1"))
    if code == "E212": out.append("50AH safe_to_unlatch_connector = 0 while the connector side is > 60 V")
    return "\n".join(out) or "—"

def category(p):
    code = p[17]
    return GROUP.get(code[1], "Session") if code != "—" else "Session"

def fault_name(p):
    return (p[17] + " " if p[17] != "—" else "") + p[2]

def trigger(p):
    t = f"{p[3]}: {p[5]}"
    if p[7] not in ("—", "") and p[7] not in p[5]: t += f", for {p[7]}"
    return t + f". Monitored in: {p[9]}"

def recovery_cond(p):
    cl = FM[p[0]][0]; code = p[17]
    reset = _RESET.get(p[13], p[13])
    if cl == NRR: return "Not recoverable: power cycle with a passing self-test"
    if cl == NRR3: return "Attempts 1–2 retry automatically. After the 3rd: not recoverable; power cycle with a passing self-test"
    if cl == NRS: return "Not recoverable: service reset from the owner's app (the cause survives power cycles)"
    if cl == POWER: return reset + ("" if "self-test" in reset else "; the power-on self-test passes")
    if cl == REPLUG: return "Scooter unplugged (silent for 1.2 s); the next plug-in is a new session"
    if cl in (AUTO, AUTOX):
        s = reset + ". To resume a stopped charge: a 500H and a 503H with latch = 1 received after entering E3, and fewer than 3 recoveries this session"
        if cl == AUTOX: s += (" (E501: reboot instead)" if code == "E501" else "") + "; repeat limit not reached"
        return s
    if cl == AUTOP: return reset + ". To resume: the same scooter (VIN) back within the 10 min resume window, or frames back while still latched in E3"
    return reset
