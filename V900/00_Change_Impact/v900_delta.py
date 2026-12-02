# -*- coding: utf-8 -*-
"""
V900 DELTA FILE  -  everything that changes when the T7-D09 V2 baseline is built without a control pilot (CP).

Baseline : T7-D09 900 W DC-only charger, Draft IS 17017-31 Version 2 (SOR SE-SOR-T7D-001 Rev A amd 1,
           SyRS SE-SyRS-T7D-001 Rev A amd 1, DVP SE-DVP-T7D-001, DFMEA SE-FMEA-T7D-001, DBC SE-CAN-T7D-001).
Variant  : V900 = same power stage, enclosure, app, CAN protocol and authentication, but
           NO control pilot: no CP-PS, no RP, no CP detection; CP contact (6) left unconnected.
           The charger detects the scooter only through the proximity pilot (PP) and CAN.

How it is used
  build_v900.py loads the baseline data modules and builders, applies the changes below and writes the V900
  document set. build_impact.py turns the same data into the Change Impact Analysis workbook (V900-CIA-001).
  Every change carries an ID (V-nn), the baseline item it touches, the reason and the impact class.

Impact classes: SAF safety · CMP compliance · INT interoperability · HW hardware · FW firmware · VER verification · DOC documentation
"""

META = dict(
    name="V900", date="02-Dec-2026", rev="A",
    title="V900 - 900 W DC-only charger, Type 7 connector, PP-only (no control pilot)",
    subtitle="900 W DC-only charger, Type 7 connector, PP-only (no CP) - Model V900",
    baseline="T7-D09 Rev A amd 1 (Draft IS 17017-31 V2): SE-SOR-T7D-001, SE-SyRS-T7D-001, SE-DVP-T7D-001, SE-EVT/DVT-T7D-001, SE-FMEA-T7D-001, SE-CAN-T7D-001",
    cia_doc="V900-CIA-001",
)

CONCEPT = [
    ("Detection", "The scooter's PP-Detect circuit drives a small current through PP-R (150 Ω, PP to PE, inside the charger connector). The V900 adds a passive, "
                  "isolated, high-impedance (≥ 1 MΩ) sense of V(PP–PE): about 0.65 V when plugged into the bundled scooter, 0 V when unplugged, about 5 V if PP-R is open."),
    ("Start of communication", "The charger starts CAN when PP is valid, or as soon as it receives a frame from the scooter. Draft V2 EE.2.1 (B1 → B2) already allows "
                               "either side to start CAN on receiving the other's CAN; the scooter starts CAN on PP detection."),
    ("Permission", "CP Wait / Permission bands are replaced by: PP valid (hardwired) AND 503H latched AND 500H B1 b0 charging enabled AND handshake / authentication passed."),
    ("Emergency", "CP < 3.9 V for 30 ms is replaced by PP outside the valid window (hardware window comparator, 20 ms filter, into the independent safety path; relays open ≤ 30 ms), latch loss, "
                  "and a new current-collapse detector that stops the charger within 30 ms when the scooter opens its battery contactor under load."),
    ("What is lost", "The scooter can no longer stop the charger through a wire (CP S2 switch). Its stop paths are CAN (stop flag, 1 s timeout) and its own contactor. "
                     "Diversity of the permission chain drops from CP + CAN to PP (presence only) + CAN (permission). New hazard H-14 records this."),
    ("Interoperability", "Only scooters whose firmware starts CAN on PP and does not require CP will charge. A standard Type 7 (IS 17017-31) vehicle sees no CP, never "
                         "enables charging, and the V900 stops on the 6 s handshake timeout (E305) without energising (SAF-009)."),
    ("Compliance", "V900 cannot claim conformity to IS 17017-31 (Part 31 requires CP). Deviation D-01 is declared; the certification route must be agreed before DVT (TBC-26)."),
    ("Unchanged", "Power stage, 900 W / 20 A ratings, enclosure and thermal design, app / OCPP, all CAN frames and the DBC, VIN authentication, latch, insulation monitoring, PE check."),
]

# ------------------------------------------------------------------------------------------------ global text substitutions
# applied (in this order) to every baseline module and builder source before execution
GLOBAL_SUBS = [
    ("Type 7 (LECCS) 900 W DC-only EVSE - Model T7-D09", META["subtitle"]),
    ("900 W Type 7 DC-only EVSE", "900 W DC-only charger (Type 7 connector, PP-only)"),
    ("T7-D09", "V900"), ("T7D09", "V900"), ("T7D", "V900"),
]

# ------------------------------------------------------------------------------------------------ requirement changes (SYS)
SRC_D01 = "V900 deviation D-01 (no CP); Draft IS 17017-31 V2 Annex AA / EE adapted"
SYS_CHANGES = [
    # id, action, fields (only those that change), reason, impact classes
    dict(cid="V-01", id="SYS-CHG-001", action="Delete", reason="No CP supply in V900.", imp="HW CMP"),
    dict(cid="V-02", id="SYS-CHG-002", action="Delete", reason="No RP resistor in V900.", imp="HW CMP"),
    dict(cid="V-03", id="SYS-CHG-004", action="Modify", imp="SAF FW CMP",
         reason="CP Wait band no longer exists; energy transfer is blocked while PP is not valid.",
         f=dict(stmt="The EVSE shall not permit energy transfer while the PP sense voltage is outside the valid window.",
                param="V_PP valid window", mn=0.45, nom=None, mx=0.90, unit="V", cond="Scooter PP-Detect source 5 V via 1 kΩ (TBC-25)", src=SRC_D01, status="TBC",
                rat="Without CP, PP is the only hardwired proof that the scooter is connected; outside the window the connection is not proven.",
                pf="No energy transfer for any V_PP outside 0.45-0.90 V.")),
    dict(cid="V-04", id="SYS-CHG-005", action="Modify", imp="SAF FW CMP",
         reason="CP Permission band no longer exists; permission comes from CAN with PP valid and latch confirmed.",
         f=dict(stmt="The EVSE shall permit energy transfer only when PP is valid, the EV reports the connector latched (503H B0 b1) and charging enabled (500H B1 b0), and all other conditions are met.",
                src=SRC_D01, rat="Replaces the CP Permission band; the EV's permission is now only digital (see H-14).",
                pf="Energy transfer only with PP valid, latch and enable set; any one missing blocks it.")),
    dict(cid="V-05", id="SYS-CHG-006", action="Modify", imp="SAF FW HW",
         reason="CP Error band replaced by a PP fault band (PP-R open or out of band).",
         f=dict(stmt="The EVSE shall begin an error shutdown within the specified time when the PP sense voltage is in the fault band (above 2.0 V, or between the not-connected and valid bands).",
                src=SRC_D01, status="TBC", rat="An open PP-R reads about 5 V and an intermediate value means a damaged cable or contact; both end the session.",
                pf="Error shutdown starts ≤ 100 ms after V_PP enters the fault band.")),
    dict(cid="V-06", id="SYS-CHG-007", action="Modify", imp="SAF HW",
         reason="CP emergency (< 3.9 V, 30 ms) replaced by PP-loss emergency.",
         f=dict(stmt="The EVSE shall perform an emergency shutdown when the PP sense voltage leaves the valid window for longer than the specified time during energy transfer.",
                param="Persistence", mn=None, nom=None, mx=30, unit="ms", cond="", src=SRC_D01, status="TBC",
                rat="PP is a short contact that breaks first on withdrawal; its loss is the earliest hardwired sign of unplugging or cable damage.",
                pf="Relays open ≤ 30 ms after V_PP leaves 0.45-0.90 V at 20 A.")),
    dict(cid="V-06", id="SYS-CHG-016", action="Modify", imp="SAF",
         reason="Emergency triggers named in the rationale change.",
         f=dict(rat="30 ms emergency stop limits the arc and shock energy on PP loss, latch loss or the EV opening its contactor (no CP in V900).")),
    dict(cid="V-07", id="SYS-CHG-009", action="Modify", imp="FW INT",
         reason="CAN start no longer gated by CP.",
         f=dict(stmt="The EVSE shall start CAN transmission when PP is valid or when it receives a frame from the EV.",
                src="Draft IS 17017-31 V2 EE.2.1 (B1 → B2); V900 D-01", rat="Draft V2 already lets either side start CAN on the other's CAN; the scooter starts on PP detection.")),
    dict(cid="V-08", id="SYS-CHG-012", action="Modify", imp="SAF FW",
         reason="Two independent permissions (CP + CAN) become PP (presence) + CAN (permission).",
         f=dict(stmt="The EVSE shall energise the connector only when the hardwired PP sense is valid and the digital communication permits energy transfer.",
                src=SRC_D01, rat="PP sense and CAN are independent channels, but PP proves only connection, not EV permission; the loss of diversity is recorded as H-14.")),
    dict(cid="V-09", id="SYS-SAF-002", action="Modify", imp="SAF HW",
         reason="Hardware shutdown inputs change: CP emergency out, PP loss and EV-contactor-open in.",
         f=dict(stmt="PP-loss, latch-loss, EV-contactor-open and absolute-overvoltage shutdown shall not depend on the application processor.")),
    dict(cid="V-10", id="SYS-ISO-011", action="Modify", imp="HW",
         reason="No CP circuit to separate.",
         f=dict(stmt="PP and CAN circuits shall be separated from mains-referenced circuits by double or reinforced insulation.")),
    dict(cid="V-11", id="SYS-FUN-006", action="Modify", imp="INT CMP",
         reason="Without CP only scooters with matching firmware can charge; any-vehicle interoperability is given up.",
         f=dict(stmt="The EVSE shall complete DC sessions with every vehicle on the V900 compatibility list (EV starts CAN on PP detection and does not require CP).",
                type="Stakeholder", src="Programme (V900)", rat="V900 is a dedicated charger for the bundled scooter family.",
                pf="100 % successful sessions with each listed scooter model.")),
    dict(cid="V-12", id="SYS-FUN-001", action="Modify", imp="DOC",
         reason="Connector stays Type 7; CP contact unconnected.",
         f=dict(stmt="The EVSE shall supply one EV at a time through a single tethered Type 7 vehicle connector with the d.c. interface; the CP contact is not connected.")),
    dict(cid="V-13", id="SYS-CBL-001", action="Modify", imp="HW",
         reason="Contact 6 (CP) unwired.",
         f=dict(stmt="The vehicle connector shall conform to Standard Sheets 7B and 7C of IS 17017-2-7:2023 with contacts 1, 2, 5, 7, 8 and 9 wired and contact 6 (CP), if fitted for mechanical compatibility, left unconnected.")),
    dict(cid="V-14", id="SYS-CHG-008", action="Modify", imp="FW",
         reason="State machine keeps Annex EE states but detection and permission no longer use CP.",
         f=dict(src="Draft IS 17017-31 V2 Annex EE, adapted for PP-only detection (V900 StateMachine sheet)")),
    dict(cid="V-15", id="SYS-CER-001", action="Modify", imp="CMP",
         reason="V900 cannot be type-tested as fully conforming to IS 17017-31.",
         f=dict(stmt="Each model shall be type-tested by an accredited laboratory to IS 17017-2-7 (connector), IS 17017-21-2 (EMC) and the applicable clauses of IS 17017-31, with deviation D-01 (no control pilot) declared in the test plan.",
                status="TBC", rat="Part 31 requires CP; the deviation must be visible to the lab and to BIS.")),
    dict(cid="V-16", id="SYS-CER-002", action="Modify", imp="CMP",
         reason="Certification route for a charger with a declared deviation is open.",
         f=dict(stmt="The certification route (BIS / QCO / CRS, or certification as part of the vehicle) for a charger with deviation D-01 shall be agreed before DVT.",
                status="TBC", src="BIS; V900 D-01")),
    dict(cid="V-17", id="SYS-CHG-021", action="Add", imp="HW",
         reason="New PP sense must not disturb the scooter's PP-Detect.", after="SYS-CHG-020",
         f=dict(parent="SN-03", stmt="The EVSE PP sense input shall present at least the specified impedance between PP and PE.",
                param="Z_in (PP-PE)", mn=1, unit="MΩ", cond="Isolated, DC to 1 kHz", rat="A low impedance would load the scooter's PP-Detect and shift its reading.",
                src="V900 design (Calcs I)", type="Derived", prio="M", method="T", tc="TC-CHG-01", alloc="SS-CTL", risk="M", status="Draft", pf="")),
    dict(cid="V-18", id="SYS-CHG-022", action="Add", imp="HW FW SAF",
         reason="PP classification replaces the CP band detection.", after="SYS-CHG-021",
         f=dict(parent="SN-03", stmt="The PP sense shall classify V_PP as not connected (< 0.30 V), valid (0.45-0.90 V) or fault (> 2.0 V or between bands) within the specified time.",
                param="Classification time", mx=10, unit="ms", cond="Thresholds ±0.02 V", rat="Gives the state machine and the safety path a single, debounced PP state.",
                src="V900 design (Calcs I)", type="Derived", prio="M", method="T", tc="TC-CHG-01", alloc="SS-CTL", risk="H", status="TBC", pf="")),
    dict(cid="V-19", id="SYS-CHG-023", action="Add", imp="HW",
         reason="Makes the unconnected CP contact explicit.", after="SYS-CHG-022",
         f=dict(parent="SN-01", stmt="The EVSE shall leave the CP contact unconnected: not driven, loaded or monitored, and open in the cable assembly.",
                rat="Stops a half-built CP circuit being mistaken for a compliant one.", src="V900 D-01", type="Derived", prio="M", method="I", tc="TC-SYS-01",
                alloc="SS-CBL", risk="L", status="Draft", pf="Inspection shows CP contact unwired; no CP circuit on the PCB.")),
    dict(cid="V-20", id="SYS-PRT-018", action="Add", imp="SAF HW",
         reason="Replaces the hardwired EV stop path that CP S2 provided.", after="SYS-PRT-017",
         f=dict(parent="SN-12", stmt="The EVSE shall perform an emergency shutdown when the EV opens its battery contactor under load (output current below 10 % of the commanded value for more than 5 ms with a command above 2 A).",
                param="Stop time", mx=30, unit="ms", rat="Without CP the scooter's own contactor is its last-resort stop; the charger must follow it at once to avoid arcing and overvoltage.",
                src="V900 design; H-14", type="Derived", prio="M", method="T", tc="TC-CHG-04", alloc="SS-CTL, SS-FW", risk="H", status="Draft", pf="")),
    dict(cid="V-21", id="SYS-SAF-009", action="Add", imp="SAF INT",
         reason="A standard Type 7 EV fits the connector; it must never be energised.", after="SYS-SAF-008",
         f=dict(parent="SN-03", stmt="The EVSE shall end any attempt that does not complete the handshake and authentication without CP on the 6 s handshake timeout (E305), without energising the connector.",
                rat="A standard IS 17017-31 vehicle waits for CP that never comes; the attempt must end safely.", src="V900 D-01", type="Derived", prio="M",
                method="T", tc="TC-INT-01", alloc="SS-FW", risk="M", status="Draft", pf="Standard Type 7 EV: no energy transfer, E305 within 6 s.")),
]

SSR_CHANGES = [
    dict(cid="V-22", id="CTL-001", action="Modify", imp="HW", reason="CP-PS design requirement replaced by the PP sense front end.",
         f=dict(parent="SYS-CHG-021", stmt="The PP sense shall be an isolated differential amplifier with an input impedance of at least the specified value and a 1 kHz low-pass filter.",
                param="Z_in", mn=1, nom=None, mx=None, unit="MΩ", cond="", rat="Calcs I: keeps the scooter's PP-Detect reading undisturbed.")),
    dict(cid="V-23", id="CTL-002", action="Modify", imp="HW SAF", reason="CP emergency comparator replaced by the PP window comparator.",
         f=dict(parent="SYS-CHG-007, SYS-CHG-022", stmt="The PP window comparator shall trip at 0.30 / 0.45 / 0.90 / 2.0 V and drive the emergency input through a 20 ms filter, so that with the 10 ms hardware path the relays open within 30 ms.",
                param="", mn=None, nom=None, mx=None, unit="")),
    dict(cid="V-24", id="CTL-003", action="Modify", imp="HW SAF", reason="Hardware shutdown inputs change.",
         f=dict(stmt="PP-loss, latch-loss, EV-contactor-open and > 150 V signals shall cut relay coil drive through hardware within the specified time.")),
    dict(cid="V-25", id="CTL-006", action="Add", imp="HW SAF", reason="Hardware part of SYS-PRT-018.",
         f=dict(parent="SYS-PRT-018", stmt="A hardware current-collapse detector shall compare output current with the commanded value and assert the emergency input within the specified time.",
                param="Detection", mn=None, nom=None, mx=5, unit="ms", cond="Command > 2 A; I_OUT < 10 % of command", rat="Calcs I; SF-07.", method="T", status="Draft")),
]

NEED_CHANGES = [
    dict(cid="V-26", id="SN-01", reason="V900 charges the bundled scooter family only.", imp="INT",
         new=("SN-01", "EV user / OEM", "Charge the bundled scooter models (PP-only interface, V900 compatibility list) by DC through one tethered Type 7 connector.", "M")),
    dict(cid="V-27", id="SN-04", reason="Full IS 17017-31 conformity is not possible without CP.", imp="CMP",
         new=("SN-04", "Regulator", "Be certifiable for sale in India, with deviation D-01 (no control pilot) from IS 17017-31 declared; meet IS 17017-2-7, -21-2 and radio approvals.", "M")),
]
SUBSYS_CHANGES = [
    dict(cid="V-28", id="SS-CTL", reason="CP interface removed; PP sense and current-collapse detector added.", imp="HW",
         new=("SS-CTL", "Charge controller", "PP sense interface (no CP), current-collapse detector, isolated CAN, state machine, independent safety path, watchdog, sensors, event log")),
]

# ------------------------------------------------------------------------------------------------ analysis tables (SOR / SyRS)
PIN_CHANGES = [
    dict(cid="V-29", key=5, reason="PE is now the reference of PP only.", imp="HW",
         new=(5, "PE", "Protective", "Fault-current rated, 2.5 mm²", "Bonded to plug earth pin; continuity ≤ 0.1 Ω; PP-R 150 Ω to PP in connector", "Protective earth / PP reference", "As before", "ISO-012, CHG-003")),
    dict(cid="V-30", key=6, reason="No CP circuit.", imp="HW CMP",
         new=(6, "CP", "Signal", "—", "NOT CONNECTED in V900: contact may be fitted for mechanical compatibility; no CP-PS, RP or CP detection", "—", "—", "CHG-023")),
    dict(cid="V-31", key=7, reason="PP is now also sensed by the charger.", imp="HW SAF",
         new=(7, "PP", "Signal", "30 V / 2 A", "PP-R 150 Ω ±5 % to PE in connector; scooter PP-Detect 5 V via 1 kΩ (TBC-25); EVSE isolated sense ≥ 1 MΩ; windows 0.30 / 0.45-0.90 / 2.0 V; emergency ≤ 30 ms on loss",
              "Sensed (detection)", "Sensed (emergency)", "CHG-003, CHG-007, CHG-021/022")),
]

# state machine: column 4 (CP band) becomes PP sense; other text edits per state
STATE_PP = {"A": "PP not connected (< 0.30 V)", "B1": "PP valid", "B2": "PP valid", "B3": "PP valid", "B4": "PP valid", "D1": "PP valid", "D2": "PP valid",
            "D3": "PP valid (loss → emergency ≤ 30 ms)", "D4": "PP valid", "E1": "PP valid", "E2": "PP valid or fault", "E3": "Any"}
STATE_EDITS = [   # (state, field index, old text, new text)
    ("A", 9, "PP + CP detect → B1", "PP valid or first EV frame → B1"),
    ("B1", 2, "CP and PP detect a vehicle", "PP valid (scooter PP-Detect) or first EV frame received"),
    ("B4", 3, "Wait for EV charging-enabled (500H B1 b0) and CP Permission;", "Wait for EV charging-enabled (500H B1 b0) with PP valid and latch confirmed;"),
    ("B4", 9, "Enabled + Permission + schedule due → D1", "Enabled + PP valid + schedule due → D1"),
    ("B4", 11, "CP error → E3", "PP fault → E3 (E301)"),
    ("D1", 2, "Charging enabled, Permission", "Charging enabled, PP valid"),
    ("D3", 10, "CAN 1 s; CP; OV/OC/OT monitors", "CAN 1 s; PP window; current collapse; OV/OC/OT monitors"),
]
STATE_CHANGE = dict(cid="V-32", reason="CP column and CP-based transitions replaced by PP sense.", imp="FW")

PROT_CHANGES = [
    dict(cid="V-33", key="P-22", reason="CP error band → PP fault band.", imp="SAF FW",
         new=("P-22", "PP fault band", "V_PP", "PP sense ADC", "> 2.0 V (PP-R open) or between bands", "±0.02 V", "≤ 100 ms (debounce 10 ms)", "Start ≤ 100 ms at ≥ 200 A/s",
              "Error", "Ramp down; open relays", "Re-plug", "508H B0 b0", "EVCommunicationError", "E301", "SYS-CHG-006")),
    dict(cid="V-34", key="P-23", reason="CP emergency → PP-loss emergency.", imp="SAF HW",
         new=("P-23", "PP loss (emergency)", "V_PP", "Hardware window comparator", "Outside 0.45-0.90 V", "±0.02 V", "20 ms (HW filter)", "Stop ≤ 30 ms",
              "Emergency", "Safety path opens relays", "Re-plug", "—", "EVCommunicationError", "E302", "SYS-CHG-007")),
    dict(cid="V-35", key="P-26", reason="Handshake timer now starts on PP valid or first EV frame.", imp="FW",
         new=("P-26", "Handshake timeout", "Time from PP valid / first EV frame", "Firmware timer", "> 6 s without handshake", "±50 ms", "6 s", "No energisation",
              "Abort", "Return to E2", "Re-plug / auto-retry ≤ 3", "—", "EVCommunicationError", "E305", "SYS-CHG-010, SYS-SAF-009")),
    dict(cid="V-36", key="P-40", add=True, reason="New protection for SYS-PRT-018.", imp="SAF HW",
         new=("P-40", "EV contactor opened under load", "I_OUT vs commanded current", "Hardware current-collapse detector", "I_OUT < 10 % of command for > 5 ms (command > 2 A)",
              "±0.1 A", "5 ms", "Stop ≤ 30 ms", "Emergency", "Safety path opens relays; log event", "New session", "508H B0 b0", "EVCommunicationError", "E308", "SYS-PRT-018")),
]

SF_CHANGES = [
    dict(cid="V-37", key="SF-01", reason="CP emergency → PP loss.", imp="SAF", new=("SF-01", "PP loss (outside 0.45-0.90 V, 20 ms filter) → open relays", "≤ 30 ms", "CHG-007, CHG-016")),
    dict(cid="V-38", key="SF-02", reason="PP loss moved to SF-01.", imp="SAF", new=("SF-02", "Latch loss under load → open relays", "≤ 30 ms", "PRT-013")),
    dict(cid="V-39", key="SF-06", reason="CP permission → PP valid.", imp="SAF",
         new=("SF-06", "No energisation unless latch verified, D1 tests passed, PP valid and CAN permits", "Continuous", "PRT-012, CHG-012")),
    dict(cid="V-40", key="SF-07", add=True, reason="New safety function for SYS-PRT-018.", imp="SAF",
         new=("SF-07", "EV contactor opened under load (current collapse) → open relays", "≤ 30 ms", "PRT-018")),
]

HARA_CHANGES = [
    dict(cid="V-41", key="H-04", reason="Emergency path now PP-loss and latch-loss.", imp="SAF",
         new=("H-04", "Arcing at contacts on unplug under load", "Forced removal during transfer", "Latch defeated or broken; firmware fault", "Burns, connector damage", 3, 3,
              "SG-04: No current through contacts at separation", "Latch interlock; emergency shutdown ≤ 30 ms on PP loss or latch loss via HW path",
              "PRT-012/013, CHG-007, SAF-002/003", 2)),
    dict(cid="V-42", key="H-14", add=True, reason="New hazard from removing CP.", imp="SAF",
         new=("H-14", "EV cannot stop energy transfer by a hardwired signal (no CP)",
              "Scooter BMS needs the charger to stop while CAN is disturbed or the charger CAN stack is hung",
              "V900 removes the CP S2 permission / emergency path", "Overcharge, arcing at the EV contactor, battery thermal event", 4, 3,
              "SG-14: Charger stops within 1 s of any EV stop request and within 30 ms of the EV opening its contactor",
              "CAN stop flag and 1 s timeout (E304); current-collapse detector (SF-07); voltage limit checked in hardware (P-13 / P-14); EV contactor as final barrier",
              "PRT-018, COM-006, CHG-015, PRT-004/005/006, SAF-009", 2)),
]

COMPL_CHANGES = [   # match on (clause) -> new tuple
    dict(cid="V-43", key="cl.6.4.6", reason="No CP continuity monitoring.", imp="CMP",
         new=("IS 17017-31:2024", "cl.6.4.6", "CP continuity monitoring", "A", "Not implemented: no CP. PP-loss emergency (SF-01) instead", "NC - deviation D-01", "CHG-007, CHG-022", "TC-CHG-01")),
    dict(cid="V-44", key="cl.6.4.8", reason="Energisation gate without CP.", imp="CMP",
         new=("IS 17017-31:2024", "cl.6.4.8", "Energisation and control of supply", "A", "PP valid + CAN permission gate (no CP)", "NC - deviation D-01", "CHG-012, DCO-005…012", "TC-CHG-02, TC-DCO-02")),
    dict(cid="V-45", key="Annex B", reason="CP circuit and bands absent.", imp="CMP",
         new=("IS 17017-31:2024", "Annex B", "CP / PP circuit, bands, latch", "A", "PP-R and latch per Annex B; CP-PS, RP and bands not implemented", "NC - deviation D-01", "CHG-003, CHG-021…023", "TC-CHG-01")),
    dict(cid="V-46", key="Table 702", reason="Contact 6 fitted but unwired.", imp="CMP",
         new=("IS 17017-2-7:2023", "Table 702", "Pin assignment of d.c. interface; L1/N optional", "A", "Contacts 1, 2, 5, 7-9 wired; contact 6 (CP) fitted, not connected", "C (contact fitted)", "FUN-003, CBL-001", "TC-CON-01")),
]

TC_CHANGES = [
    dict(cid="V-47", key="TC-CHG-01", reason="CP measurements replaced by PP sense tests.", imp="VER",
         new=("TC-CHG-01", "PP sense characteristics and windows (V900)", "Type", "T", "Scooter PP-Detect emulator, DMM, scope",
              "Measure PP-R and sense impedance; sweep V_PP through not-connected, valid and fault bands; verify 30 ms emergency on PP loss",
              "Within SYS-CHG-021/022 and Calcs I", "NABL lab")),
    dict(cid="V-48", key="TC-INT-01", reason="Interoperability limited to listed scooters plus a negative test.", imp="VER INT",
         new=("TC-INT-01", "Vehicle compatibility campaign (V900)", "PVT", "T", "Each listed scooter model + one standard Type 7 EV",
              "DC sessions, faults, scheduled start; standard EV plugged in", "100 % sessions with listed scooters; standard EV never energised (E305)", "Internal / OEM")),
]

INTIF_CHANGES = [dict(cid="V-49", key="II-04", reason="CP line removed.", imp="HW",
                      new=("II-04", "SS-CBL → SS-CTL", "PP sense, latch sense, connector temperature (CP not connected)", "Hardwired", "1 kHz sampling", "Safety-related"))]

TBC_ADD = [
    dict(cid="V-50", reason="PP windows depend on the scooter's PP-Detect circuit, which Part 31 does not define.", imp="HW SAF",
         new=("TBC-25", "Scooter PP-Detect source and PP windows", "5.0 V ±5 % via 1 kΩ ±1 % in the scooter; windows 0.30 / 0.45-0.90 / 2.0 V",
              "CHG-004/006/007/021/022", "Detection margin and noise immunity; must be fixed in the scooter interface agreement", "Systems Eng + scooter OEM")),
    dict(cid="V-51", reason="No route yet for a charger with a declared Part 31 deviation.", imp="CMP",
         new=("TBC-26", "Certification route with deviation D-01", "Type test to applicable Part 31 clauses with D-01 declared; BIS route agreed before DVT",
              "CER-001/002", "Market entry date; may force CP back in", "Compliance")),
    dict(cid="V-52", reason="Residual risk of H-14 needs a safety-case decision.", imp="SAF",
         new=("TBC-27", "Acceptance of residual risk H-14", "EV stop relies on CAN and the EV contactor; residual index 8 (Serious)",
              "PRT-018, SAF-009", "Safety case; may require an extra hardwired EV stop", "Safety Eng")),
]
RISK_ADD = [
    dict(cid="V-53", imp="CMP", reason="Compliance risk.",
         new=("R-11", "No CP: IS 17017-31 non-conformance blocks BIS / type approval or OEM acceptance", 3, 5,
              "Agree certification route before DVT (TBC-26); keep the CP circuit footprint on the PCB (not populated) so the T7-D09 build can restore it", "Compliance")),
    dict(cid="V-54", imp="INT", reason="Interoperability risk.",
         new=("R-12", "Standard Type 7 EVs plugged into V900 will not charge: customer confusion and returns", 3, 3,
              "Label 'For <scooter> models only'; app explains; compatibility list; SAF-009 fail-safe", "Product Mgmt")),
    dict(cid="V-55", imp="HW SAF", reason="Signal-integrity risk.",
         new=("R-13", "Small PP sense signal (about 0.65 V) disturbed by converter noise: false detection or nuisance emergency stops", 2, 4,
              "Isolated differential sense, 1 kHz filter, layout review; DV-CTL-01 with noise injection", "HW Lead")),
]

# ------------------------------------------------------------------------------------------------ verification (DVP, plans)
TEST_CHANGES = [
    dict(cid="V-56", id="DV-CTL-01", reason="CP tests replaced by PP sense tests.", imp="VER",
         name="PP sense characteristics (V900)", std="V900 Calcs I; Draft IS 17017-31 V2 Table AA.2 (PP-R); scooter PP-Detect emulator",
         acc="PP-R 150 Ω ±5 %; Z_in ≥ 1 MΩ; windows 0.30 / 0.45-0.90 / 2.0 V ±0.02 V; emergency ≤ 30 ms on PP loss; no false trip with converter at 20 A and EFT on mains"),
    dict(cid="V-57", id="DV-CTL-03", reason="Adds the current-collapse emergency.", imp="VER",
         acc="Times ≤ Calcs H limits at 20 / 10 / 5 A; PP loss and EV contactor opening stop the output ≤ 30 ms"),
    dict(cid="V-58", id="DV-INT-01", reason="Compatibility list plus negative test.", imp="VER INT",
         name="Vehicle compatibility (V900)",
         acc="100 % successful DC sessions with each listed scooter model (faults, scheduled start, paired-VIN auto-start); a standard Type 7 EV is never energised and ends with E305"),
    dict(cid="V-59", id="DV-SAF-02", reason="New safety functions SF-01 (PP) and SF-07.", imp="VER SAF",
         acc="Relays open ≤ 30 ms with app MCU halted for PP loss, latch loss, EV contactor opening and > 150 V; aux-rail loss drops relays; self-test detects faults"),
]
PLAN_SUBS = [   # text substitutions in plans.py
    ("CP error / CAN loss (error), CP < 3.9 V / unlatch / > 150 V (emergency)", "PP fault / CAN loss (error), PP loss / unlatch / EV contactor open / > 150 V (emergency)"),
    ("CP/PP emulation", "scooter PP-Detect emulation (no CP)"),
]
PLAN_CHANGE = dict(cid="V-60", reason="EVT / DVT procedures and test equipment no longer use CP.", imp="VER")

DFMEA_CHANGES = [
    dict(cid="V-61", key="CP generator", reason="CP-PS removed; PP sense front end added.", imp="HW",
         new=dict(ss="SS-CTL", el="PP sense amplifier", fn="Detect the scooter PP-Detect source through PP-R", req="SYS-CHG-021/022; SSR-CTL-001",
                  fe="No charge (false not-connected) or charging without a proven connection (false valid)", S=8,
                  fm="Offset / gain drift or noise pick-up shifts the V_PP reading", fc="Small 0.65 V signal; converter common-mode noise",
                  pc="Isolated differential sense, 1 kHz filter, ≥ 0.13 V window margins (Calcs I)", O=4, dc="DV-CTL-01 incl. noise injection", D=3,
                  pa="Layout review of PP sense routing and isolation", da="Noise-injection test at EVT", own="HW Lead", due="EVT", O2=3, D2=3)),
    dict(cid="V-62", key="CP emergency comparator", reason="CP comparator replaced by the PP window comparator.", imp="HW SAF",
         new=dict(ss="SS-CTL", el="PP emergency comparator", fn="Stop within 30 ms of PP loss (20 ms filter)", req="SYS-CHG-007; SSR-CTL-002",
                  fe="No emergency stop on unplug or cable damage", S=10, fm="Comparator stuck", fc="Component failure",
                  pc="Comparator exercised before each D2 (TBC)", O=2, dc="DV-SAF-02", D=3)),
    dict(cid="V-63", key="FM-065", add=True, reason="New failure modes of the current-collapse detector.", imp="HW SAF",
         new=dict(ss="SS-CTL", el="Current-collapse detector", fn="Detect the EV opening its contactor under load", req="SYS-PRT-018; SSR-CTL-006",
                  fe="Arcing / overvoltage at the EV contactor; no stop when the scooter needs it", S=9, fm="Fails to detect (threshold or filter wrong)",
                  fc="Current-sensor offset; filter too slow", pc="Hardware comparator on the shunt, 5 ms filter", O=3, dc="DV-SAF-02 with EV-emulator contactor", D=3,
                  pa="Second detection in firmware (current vs command) as diagnostic", da="Fault injection at DVT", own="HW Lead", due="DVT", O2=2, D2=2,
                  id="FM-065", cls="CC")),
]

# ------------------------------------------------------------------------------------------------ builder source patches
# (file key, old text, new text); applied after GLOBAL_SUBS
CALC_PP_INPUTS = '''I("VPP_EV", "Scooter PP-Detect source voltage", "V_EV,PP", 5.0, "V", "TBC-25 (scooter OEM)", "0.00")
I("VPP_TOL", "PP-Detect source tolerance", "", 0.05, "—", "TBC-25", "0%")
I("R_EVPP", "Scooter PP-Detect series resistance", "R_EV", 1000, "Ω", "TBC-25")
I("R_EVPP_TOL", "PP-Detect resistor tolerance", "", 0.01, "—", "TBC-25", "0%")
I("R_PPR", "PP-R nominal (in charger connector)", "PP-R", 150, "Ω", "Draft V2 Table AA.2")
I("R_PPR_TOL", "PP-R tolerance", "", 0.05, "—", "Draft V2 Table AA.2", "0%")
I("R_SENSE", "EVSE PP sense input impedance (minimum)", "Z_in", 1000000, "Ω", "SYS-CHG-021", "#,##0")
I("PP_LO", "PP valid window, low threshold", "", 0.45, "V", "SYS-CHG-022", "0.00")
I("PP_HI", "PP valid window, high threshold", "", 0.90, "V", "SYS-CHG-022", "0.00")
I("PP_FLT", "PP fault threshold (PP-R open)", "", 2.0, "V", "SYS-CHG-022", "0.0")
'''
CALC_PP_BLOCK = '''H("I. PROXIMITY PILOT SENSE (V900, NO CONTROL PILOT): WINDOW MARGINS")
Fm("RPP_EFF", "PP-R in parallel with the sense input", "", "={R_PPR}*{R_SENSE}/({R_PPR}+{R_SENSE})", "Ω", "", "0.0")
Fm("VPP_NOM", "V_PP plugged, nominal", "", "={VPP_EV}*{RPP_EFF}/({R_EVPP}+{RPP_EFF})", "V", "Scooter source → PP-R ∥ Z_in", "0.000")
Fm("VPP_MIN", "V_PP plugged, minimum", "", "=({VPP_EV}*(1-{VPP_TOL}))*{R_PPR}*(1-{R_PPR_TOL})/({R_EVPP}*(1+{R_EVPP_TOL})+{R_PPR}*(1-{R_PPR_TOL}))", "V", "Worst-case tolerances", "0.000")
Fm("VPP_MAX", "V_PP plugged, maximum", "", "=({VPP_EV}*(1+{VPP_TOL}))*{R_PPR}*(1+{R_PPR_TOL})/({R_EVPP}*(1-{R_EVPP_TOL})+{R_PPR}*(1+{R_PPR_TOL}))", "V", "Worst-case tolerances", "0.000")
Fm("VPP_OPEN", "V_PP with PP-R open, minimum", "", "=({VPP_EV}*(1-{VPP_TOL}))*{R_SENSE}/({R_EVPP}*(1+{R_EVPP_TOL})+{R_SENSE})", "V", "Fault case", "0.00")
Fm("PPM_LO", "Margin above the 0.45 V threshold", "", "={VPP_MIN}-{PP_LO}", "V", "", "0.000")
Fm("PPM_HI", "Margin below the 0.90 V threshold", "", "={PP_HI}-{VPP_MAX}", "V", "", "0.000")
Fm("CHK_PP", "Plugged V_PP always inside the valid window?", "", '=IF(AND({PPM_LO}>0,{PPM_HI}>0),"OK","FAIL")', "", "", "@", "SYS-CHG-022")
Fm("CHK_PPO", "PP-R open always above the fault threshold?", "", '=IF({VPP_OPEN}>{PP_FLT},"OK","FAIL")', "", "", "@", "SYS-CHG-022")
'''
SOR_DATASHEET_PP = '''    ("4  PROXIMITY PILOT (V900: NO CONTROL PILOT)", None),
    ("PP-R", "Proximity resistor (in connector)", "PP to PE", 142.5, 150, 157.5, "Ω", "CHG-003"),
    ("Z_in,PP", "PP sense input impedance", "Isolated", 1, "", "", "MΩ", "CHG-021"),
    ("V_PP", "PP voltage, plugged into a listed scooter", "All tolerances", L("VPP_MIN"), L("VPP_NOM"), L("VPP_MAX"), "V", "Calcs I"),
    ("V_PP,valid", "PP valid window", "", 0.45, "", 0.9, "V", "CHG-004, CHG-022"),
    ("V_PP,nc", "Not connected", "", "", "", 0.3, "V", "CHG-022"),
    ("V_PP,flt", "Fault band (PP-R open)", "", 2.0, "", "", "V", "CHG-006"),
    ("t_PP,em", "PP loss to relays open (20 ms filter + HW path)", "", "", "", 30, "ms", "CHG-007, SSR-CTL-002"),
    ("CP", "Control pilot", "Contact 6", "", "Not connected", "", "—", "CHG-023"),
'''
SRC_PATCHES = {
    "sor/build.py": [
        ('''I("VCP_NOM", "CP-PS nominal (standard)", "", 12, "V", "Part 31 Annex B")
I("VCP_TOL", "CP-PS tolerance (standard)", "", 1, "V", "Part 31 Annex B")
I("VCP_DNOM", "CP-PS nominal (design)", "", 11.6, "V", "SSR-CTL-001", "0.0")
I("VCP_DTOL", "CP-PS tolerance (design)", "", 0.3, "V", "SSR-CTL-001", "0.0")
I("RP", "RP nominal", "RP", 887, "Ω", "Part 31 Table 4")
I("RP_TOL", "RP tolerance", "", 0.05, "—", "Part 31 Table 4", "0%")
I("RCP", "EV CP-R in Permission state", "CP-R", 887, "Ω", "Part 31 Table 3")
I("RCP_TOL", "EV CP-R tolerance (assumed)", "", 0.05, "—", "Assumption", "0%")
''', CALC_PP_INPUTS),
        ("@@BLOCK@@H(\"I. CONTROL PILOT DIVIDER: WORST-CASE BAND MARGINS\")@@TO@@title(wc, \"6. Design Calculations\")", CALC_PP_BLOCK + "\n"),
        ('SUB = "Type 7 (LECCS) 900 W DC-only EVSE for Light Electric Vehicles - Model V900"',
         'SUB = "900 W DC-only charger for Light Electric Vehicles, Type 7 connector, PP-only (no control pilot) - Model V900"'),
        ('DOC_NO = "SE-SOR-V900-001"; REV = "A"; DATE = "26-Nov-2026"', 'DOC_NO = "SE-SOR-V900-001"; REV = "A"; DATE = "02-Dec-2026"'),
        ('("System of interest", "Type 7 (LECCS) 900 W DC-only wall-mounted EVSE: single tethered connector (d.c. interface)',
         '("System of interest", "900 W DC-only wall-mounted charger with Type 7 connector, PP-only detection (no control pilot, deviation D-01): single tethered connector (d.c. interface)'),
        ("@@BLOCK@@      [(\"A\", DATE, \"Initial issue. Architecture@@TO@@      [24, 26, 60, 2, 22, 30])",
         '      [("A", DATE, "Initial issue of the V900 SOR. Generated from SE-SOR-T7D-001 Rev A amd 1 (T7-D09, Draft IS 17017-31 V2) with delta file v900_delta.py: '
         'no control pilot; PP sense, PP-loss emergency and current-collapse detector added; changes V-01…V-73 and deviations D-01 / D-02 listed in V900-CIA-001", "", "Systems Eng", "")],\n'),
        ('''    ("4  CONTROL PILOT & PROXIMITY", None),
    ("V_CP-PS", "CP supply (standard)", "Open circuit", 11, 12, 13, "V", "CHG-001"),
    ("V_CP-PS,d", "CP supply (design)", "Open circuit", 11.3, 11.6, 11.9, "V", "SSR-CTL-001"),
    ("RP", "CP series resistor", "", 842.65, 887, 931.35, "Ω", "CHG-002"),
    ("PP-R", "Proximity resistor (in connector)", "PP to PE", 142.5, 150, 157.5, "Ω", "CHG-003"),
    ("V_CP,W", "Wait band", "", ">8", "", 12, "V", "CHG-004"),
    ("V_CP,P", "Permission band", "", ">4", L("VCP_NOM_P"), 8, "V", "CHG-005"),
    ("V_CP,P,wc", "Permission voltage, worst case (design)", "All tolerances", L("VCP_MIN_D"), "", L("VCP_MAX_D"), "V", "Calcs I"),
    ("V_CP,E", "Error band", "Or > V_CP-PS", 0, "", 4, "V", "CHG-006"),
    ("V_CP,em", "Emergency threshold", "Persistence 30 ms", "", "", 3.9, "V", "CHG-007"),
''', SOR_DATASHEET_PP),
        ('"Pilot error / after timeout"', '"PP fault / after timeout"'),
        ('''    ("K-07", "CP-PS at 12 V ±1 V can put open-circuit CP above the 12 V Wait-band limit. The design value of 11.6 V ±0.3 V removes this (Calcs I)."),''',
         '''    ("K-07", "Without CP the only hardwired presence signal is the scooter's PP-Detect source through PP-R: about 0.65 V. Worst-case tolerances leave at least 0.13 V to the 0.45-0.90 V window and an open PP-R reads above 4.7 V (Calcs I). Noise immunity must be proven at DV-CTL-01 (R-13)."),'''),
        ("fanless thermal, sun derating, warranty, life, envelope, CP margins", "fanless thermal, sun derating, warranty, life, envelope, PP sense margins"),
        ("DC power 30–120 V / ≤ 20 A, CP/PP, CAN 500 kbit/s (IF-03/04).", "DC power 30–120 V / ≤ 20 A, PP only (no CP), CAN 500 kbit/s (IF-03/04)."),
        ('"Entry condition", "EVSE actions", "CP band",', '"Entry condition", "EVSE actions", "PP sense",'),
        ('for a 900 W Type 7 (LECCS) DC-only EVSE. It is the design', 'for the V900 900 W DC-only charger (Type 7 connector, PP-only, no control pilot). It is the design'),
        ("governing EVSE standard IS 17017-31:2024.\"),", "governing EVSE standard IS 17017-31:2024, from which V900 deviates by having no control pilot (D-01, V900-CIA-001).\"),"),
    ],
    "sor/shared.py": [("Pilot & sequence", "PP detection & sequence")],
    "vv/build_dvp.py": [('"CTL": "Pilot, sequence & CAN"', '"CTL": "PP detection, sequence & CAN"'), ('"CHG": "Pilot & sequence"', '"CHG": "PP detection & sequence"')],
    "vv/common.py": [('DATE = "26-Nov-2026"', 'DATE = "02-Dec-2026"')],
    "vv/tests.py": [("# ---------------- Control pilot, sequence, CAN", "# ---------------- PP detection, sequence, CAN")],
    "syrs/build_syrs.py": [
        ('V900 900 W DC-only EVSE with tethered Type 7 (LECCS) connector, d.c. interface;', 'V900 900 W DC-only charger with tethered Type 7 connector, d.c. interface, PP-only detection (no control pilot, deviation D-01);'),
        ('("CP Permission band, worst case", "5.37–6.25 V", "Inside > 4 to ≤ 8 V band", "CHG-001/002"),',
         '("PP sense voltage plugged, worst case", "0.587–0.721 V", "Inside the 0.45–0.90 V valid window (Calcs I)", "CHG-021/022"),'),
        ('"Type 7 light EVs (e-2W, e-3W) with DC inlet per IS 17017-2-7 and Part 31 communication (Draft V2 Annex EE / FF), pack voltage 30–120 V", "Vehicles needing > 120 V or > 20 A"',
         '"Bundled scooter models on the V900 compatibility list: Type 7 DC inlet, Draft V2 Annex FF CAN, CAN started on PP detection without CP; pack 30–120 V", "Standard Type 7 EVs that require CP (never energised, SAF-009); vehicles needing > 120 V or > 20 A"'),
        ("BMS implementing Part 31 Draft V2 Annex EE / FF (DBC SE-CAN-V900-001).", "BMS implementing Draft V2 Annex EE / FF without CP and a PP-Detect source of 5 V via 1 kΩ (TBC-25)."),
        ("@@BLOCK@@r = table(wh, 5, [\"Rev\", \"Date\", \"Description\", \"Affected documents\", \"Author\"], [@@TO@@setup(wh, DOC, REV, land=False)",
         '''r = table(wh, 5, ["Rev", "Date", "Description", "Affected documents", "Author"], [
    ("A", "02-Dec-2026", f"First issue of the V900 SyRS: generated from SE-SyRS-T7D-001 Rev A amd 1 with delta file v900_delta.py (no control pilot). {N_SYS} system requirements, {N_SSR} subsystem requirements, {N_TBC} TBC items.", "-", "System Engineer")], WH, center=(1, 2))
r += 2; sec(wh, r, "Changes against the T7-D09 V2 baseline (full list with old and new text: Change Impact Analysis V900-CIA-001)", 5); r += 1
table(wh, r, ["CR", "Date", "Change", "Affected documents", "Reason"], [
    ("V-01…V-21", "02-Dec-2026", "System requirements: CHG-001/002 deleted; CHG-004…009, CHG-012, SAF-002, ISO-011, FUN-001/006, CBL-001, CER-001/002 modified; CHG-021…023, PRT-018, SAF-009 added.", "SyRS, SOR, DVP", "No control pilot (deviation D-01)"),
    ("V-22…V-28", "02-Dec-2026", "Subsystem requirements CTL-001…003 modified, CTL-006 added; needs SN-01 and SN-04 reworded; SS-CTL scope changed.", "SyRS, SOR", "PP sense replaces CP"),
    ("V-29…V-55", "02-Dec-2026", "Pins, state machine, protection P-22/23/26/40, safety functions SF-01/02/06/07, hazards H-04/H-14, compliance, test cases, TBC-25…27, risks R-11…13.", "SOR, SyRS", "Safety and compliance consequences of D-01"),
    ("V-56…V-63", "02-Dec-2026", "DVP tests DV-CTL-01/03, DV-INT-01, DV-SAF-02; EVT / DVT procedures; DFMEA lines for the PP sense and the current-collapse detector.", "DVP, EVT, DVT, DFMEA", "Verification of the new design"),
], WH, center=(1, 2))
'''),
    ],
}
SRC_PATCH_INFO = dict(cid="V-64", reason="Calcs I (CP divider) replaced by PP sense margins; datasheet section 4; key result K-07; StateMachine column; SyRS key values, scope and A-02.", imp="HW DOC")

# ------------------------------------------------------------------------------------------------ items outside the generated workbooks
OTHER_IMPACTS = [
    # cid, item, baseline document, impact, V900 action / status
    ("V-65", "CAN database (DBC) and CAN matrix", "SE-CAN-T7D-001", "None: CP is not a CAN signal; every frame, signal and timing is unchanged.", "Frames and signals reused unchanged (LECCS_IS17017-31_V2_V900.dbc; only names and comments differ)."),
    ("V-66", "CANoe simulation", "T7D09_LECCS_CANoe package", "Charger node used CP for display and the scooter's plug state for detection.",
     "New V900 package: PP sense model (0 / 0.65 / 5 V), PP-loss emergency, PP-R-open fault, EV contactor-open fault, standard-EV (needs CP) fault; test module TC-13…15 added."),
    ("V-67", "Fig. 11 system flow with CAN IDs", "T7-D09 Fig. 11 Rev B", "CP rows (Wait / Permission / Error) and CP emergency.", "New Fig. 11-V900."),
    ("V-68", "Vehicle interface circuit", "Draft V2 Fig. AA.1", "CP-PS, RP and CP-D removed; PP sense and current-collapse detector added.", "New Fig. 12-V900 (interface and safety chain)."),
    ("V-69", "Figs 02, 03, 05, 07, 08, 09 (architecture, state machines, flows, sequence)", "T7-D09 figure set", "Show CP blocks, CP bands or CP emergency.", "Open: redraw for V900 (not generated in this issue)."),
    ("V-70", "Interactive CAN simulator", "Artifact 'Ideal CAN Session Simulator'", "Bus view prints CP voltage; sequence text mentions CP bands.", "Open: V900 mode to be added (CAN content is unchanged)."),
    ("V-71", "SyRS shared doc", "T7-D09 SyRS (Claude doc)", "Describes the CP-based design.", "No change: it stays the T7-D09 document. V900 uses the generated workbook."),
    ("V-72", "Scooter firmware (OEM)", "EV side (outside this baseline)", "Scooter must start CAN on PP detection and must not require CP; PP-Detect source fixed at 5 V / 1 kΩ.", "Interface agreement with the scooter OEM (TBC-25); compatibility list."),
    ("V-73", "Bill of materials", "T7-D09 controller BOM", "Removes CP-PS supply, RP, CP ADC and CP comparator; adds isolated PP amplifier, window comparator and current-collapse comparator.",
     "Net cost change small; keep the CP footprint (DNP) to allow a T7-D09 build from the same PCB (R-11)."),
]

DEVIATIONS = [
    ("D-01", "No control pilot", "IS 17017-31:2024 cl.6.4.6, cl.6.4.8, Annex B; Draft V2 Annex AA (Table AA.1, AA.2), Annex EE (CP column of Table EE.1, B1 detection)",
     "V900 has no CP-PS, RP or CP detection; detection by PP sense and CAN; emergency by PP loss, latch loss and current collapse.",
     "V900 cannot claim conformity to IS 17017-31 or LECCS interoperability. Type test with declared deviation; route TBC-26.", "V-01…V-08, V-43…V-45"),
    ("D-02", "Restricted vehicle compatibility", "IS 17017-31 scope (any compliant EV); SYS-FUN-006 of the baseline",
     "Only scooters whose firmware starts CAN on PP and does not need CP will charge.",
     "Standard Type 7 EVs physically fit but are never energised (SAF-009, E305). Product must be labelled and sold for the listed scooters only.", "V-11, V-21, V-26, V-48, V-58"),
]
