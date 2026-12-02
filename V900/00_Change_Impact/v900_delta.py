# -*- coding: utf-8 -*-
"""
V900 DELTA FILE  -  everything that changes when the T7-D09 V2 baseline is built without a control pilot (CP)
and without any proximity-pilot (PP) sensing in the charger.

Baseline : T7-D09 900 W DC-only charger, Draft IS 17017-31 Version 2 (SOR SE-SOR-T7D-001 Rev A amd 1,
           SyRS SE-SyRS-T7D-001 Rev A amd 1, DVP SE-DVP-T7D-001, DFMEA SE-FMEA-T7D-001, DBC SE-CAN-T7D-001).
Variant  : V900 Rev B = same power stage, enclosure, app, CAN protocol and authentication, but
           - NO control pilot: no CP-PS, no RP, no CP detection; CP contact (6) left unconnected;
           - NO PP feedback: PP-R stays in the connector for the scooter's own PP-Detect, but the charger does not sense PP.
           The charger knows a scooter is connected only from its CAN frames.
           (Rev A of V900 had a PP sense circuit; Rev B removes it. Rev A delta kept in work/v900_delta_revA.py.)

How it is used
  build_v900.py loads the baseline data modules and builders, applies the changes below and writes the V900
  document set. build_impact.py turns the same data into the Change Impact Analysis workbook (V900-CIA-001).
  Every change carries an ID (V-nn), the baseline item it touches, the reason and the impact class.

Assumptions (stated, open):
  A-V900-1  The DC-DC module measures output voltage and current for its own CC / CV control and makes them available to the
            controller (TBC-28). Without it, V900 cannot regulate, report 509H, stop on current collapse or check safe-to-unlatch.
  A-V900-2  The connector latch is on the scooter inlet and reported by the scooter in 503H (LECCS); the charger has no latch sense.
  A-V900-3  The current V900 hardware has no supply-PE check; SYS-PRT-017 stays a requirement and is open (TBC-29).

Impact classes: SAF safety · CMP compliance · INT interoperability · HW hardware · FW firmware · VER verification · DOC documentation
"""

META = dict(
    name="V900", date="02-Dec-2026", rev="B",
    title="V900 - 900 W DC-only charger, Type 7 connector, CAN-only detection (no CP, no PP sense)",
    subtitle="900 W DC-only charger, Type 7 connector, CAN-only detection (no CP, no PP sense) - Model V900",
    baseline="T7-D09 Rev A amd 1 (Draft IS 17017-31 V2): SE-SOR-T7D-001, SE-SyRS-T7D-001, SE-DVP-T7D-001, SE-EVT/DVT-T7D-001, SE-FMEA-T7D-001, SE-CAN-T7D-001",
    cia_doc="V900-CIA-001",
)

CONCEPT = [
    ("Detection", "The charger has no CP and does not sense PP. PP-R (150 Ω, PP to PE) stays in the connector so the scooter's own PP-Detect can see the plug. "
                  "The scooter starts CAN when it detects PP; the charger stays silent on CAN in state A and starts its session on the first valid EV frame."),
    ("End of session", "Unplugging is seen as silence: the scooter stops CAN when it loses PP. When no EV frame arrives for 1.2 s and the output is not energised, the charger returns to A."),
    ("Permission", "CP Wait / Permission bands are replaced by digital permission only: 503H latched (reported by the scooter's inlet) AND 500H B1 b0 charging enabled AND handshake / authentication passed."),
    ("Emergency", "CP < 3.9 V for 30 ms has no equivalent in the charger. On withdrawal under load the scooter opens its contactor on loss of its PP detection (interface requirement IR-01) "
                  "and the charger's current-collapse detector (I < 10 % of the setpoint for 5 ms) opens the relays; > 150 V and the watchdog stay as before."),
    ("What is lost", "There is no hardwired link between charger and scooter at all: no CP, and no PP at the charger. Connection, permission and stop are all digital except the current collapse. "
                     "At worst-case pull speed the DC contacts part about 2 ms after PP (Calcs I), faster than any electrical stop: the latch held by the scooter is the real protection. Hazard H-14 records this."),
    ("Interoperability", "Only scooters that start CAN on their own PP detection and do not require CP will charge. A standard Type 7 (IS 17017-31) vehicle waits for CP and never sends CAN, "
                         "so the V900 stays silent in state A and never energises (SAF-009)."),
    ("Compliance", "V900 cannot claim conformity to IS 17017-31 (Part 31 requires CP): deviation D-01. The standard does not require the EVSE to sense PP, so removing PP sensing is not a further deviation."),
    ("Unchanged", "Power stage, 900 W / 20 A ratings, enclosure and thermal design, app / OCPP, all CAN frames and the DBC, VIN authentication, insulation monitoring."),
    ("Open hardware points", "TBC-28: output V / I from the DC-DC module (needed for regulation, 509H, current collapse, safe-to-unlatch). TBC-29: no supply-PE check in the current hardware."),
]

# ------------------------------------------------------------------------------------------------ global text substitutions
GLOBAL_SUBS = [
    ("Type 7 (LECCS) 900 W DC-only EVSE - Model T7-D09", META["subtitle"]),
    ("900 W Type 7 DC-only EVSE", "900 W DC-only charger (Type 7 connector, CAN-only detection)"),
    ("T7-D09", "V900"), ("T7D09", "V900"), ("T7D", "V900"),
]

# ------------------------------------------------------------------------------------------------ requirement changes (SYS)
SRC_D01 = "V900 deviation D-01 (no CP); no PP sense; Draft IS 17017-31 V2 Annex AA / EE adapted"
SYS_CHANGES = [
    dict(cid="V-01", id="SYS-CHG-001", action="Delete", reason="No CP supply in V900.", imp="HW CMP"),
    dict(cid="V-02", id="SYS-CHG-002", action="Delete", reason="No RP resistor in V900.", imp="HW CMP"),
    dict(cid="V-03", id="SYS-CHG-004", action="Modify", imp="SAF FW CMP",
         reason="CP Wait band no longer exists and the charger does not sense PP; the EV's CAN frames are the only sign of a connected vehicle.",
         f=dict(stmt="The EVSE shall not permit energy transfer before it has received valid frames from the EV and completed the handshake and authentication.",
                param="", mn=None, nom=None, mx=None, unit="", cond="No CP, no PP sense in V900", src=SRC_D01, status="Draft",
                rat="V900 has no hardwired detection; until the EV has identified itself on CAN nothing proves a vehicle is connected.",
                pf="No energy transfer without a completed handshake and authentication.")),
    dict(cid="V-04", id="SYS-CHG-005", action="Modify", imp="SAF FW CMP",
         reason="CP Permission band no longer exists; permission comes from CAN with the latch reported by the scooter.",
         f=dict(stmt="The EVSE shall permit energy transfer only when the EV reports the connector latched (503H B0 b1) and charging enabled (500H B1 b0), the handshake and authentication are complete, and all other conditions are met.",
                src=SRC_D01, rat="Replaces the CP Permission band; connection and permission are now both digital (see H-14).",
                pf="Energy transfer only with latch and enable set; any one missing blocks it.")),
    dict(cid="V-05", id="SYS-CHG-006", action="Delete", imp="SAF FW",
         reason="CP Error band has no V900 equivalent: no PP sense. A damaged cable shows as no CAN (scooter's PP-Detect open) or as a current collapse."),
    dict(cid="V-06", id="SYS-CHG-007", action="Modify", imp="SAF HW INT",
         reason="CP emergency (< 3.9 V, 30 ms) has no charger-side equivalent; withdrawal under load is stopped by the scooter's contactor and the charger's current-collapse detector.",
         f=dict(stmt="On connector withdrawal under load, current shall stop within the specified time: the scooter opens its battery contactor on loss of its PP detection (interface requirement IR-01) and the EVSE stops on the current collapse (SYS-PRT-018).",
                param="Stop time", mn=None, nom=None, mx=30, unit="ms", cond="From PP separation, at 20 A", src="V900 interface agreement IR-01 (TBC-25); SYS-PRT-018", status="TBC",
                rat="Without CP or PP sense the charger cannot see the connector open; the scooter sees PP first (first-break contact). Calcs I shows the latch, not this stop, prevents arcing at fast pull speeds.",
                pf="Current < 1 A within 30 ms of PP separation at 20 A with each listed scooter.")),
    dict(cid="V-06", id="SYS-CHG-016", action="Modify", imp="SAF",
         reason="Emergency triggers named in the rationale change.",
         f=dict(rat="30 ms emergency stop limits the arc and shock energy on withdrawal, latch loss or the EV opening its contactor (no CP, no PP sense in V900).")),
    dict(cid="V-07", id="SYS-CHG-009", action="Modify", imp="FW INT",
         reason="CAN start no longer gated by CP or PP; the scooter starts CAN first.",
         f=dict(stmt="The EVSE shall stay silent on CAN until it receives a valid frame from the EV and shall then start its cyclic transmission within one cycle.",
                src="Draft IS 17017-31 V2 EE.2.1 (B1 → B2); V900", rat="The scooter starts CAN on its own PP detection; the charger has no detection of its own (no CP, no PP sense).")),
    dict(cid="V-08", id="SYS-CHG-012", action="Modify", imp="SAF FW",
         reason="Two independent permissions (CP + CAN) become CAN only, backed by hardware stop paths.",
         f=dict(stmt="The EVSE shall energise the connector only when the digital communication permits energy transfer and the independent hardware stop paths (current collapse, over-voltage) are armed.",
                src=SRC_D01, rat="There is no hardwired permission in V900; the hardware stop paths limit the consequence of a wrong CAN permission (H-14).")),
    dict(cid="V-09", id="SYS-SAF-002", action="Modify", imp="SAF HW",
         reason="Hardware shutdown inputs change: CP emergency out, current collapse in.",
         f=dict(stmt="Current-collapse (EV contactor open or connector withdrawn) and absolute-overvoltage shutdown shall not depend on the application processor.")),
    dict(cid="V-10", id="SYS-ISO-011", action="Modify", imp="HW",
         reason="No CP circuit; PP is not connected to the charger electronics.",
         f=dict(stmt="CAN circuits shall be separated from mains-referenced circuits by double or reinforced insulation; the PP contact shall not connect to EVSE electronics.")),
    dict(cid="V-11", id="SYS-FUN-006", action="Modify", imp="INT CMP",
         reason="Without CP or PP sense only scooters with matching firmware can charge; any-vehicle interoperability is given up.",
         f=dict(stmt="The EVSE shall complete DC sessions with every vehicle on the V900 compatibility list (EV starts CAN on its own PP detection, requires no CP and meets IR-01).",
                type="Stakeholder", src="Programme (V900)", rat="V900 is a dedicated charger for the bundled scooter family.",
                pf="100 % successful sessions with each listed scooter model.")),
    dict(cid="V-12", id="SYS-FUN-001", action="Modify", imp="DOC",
         reason="Connector stays Type 7; CP contact unconnected; PP not sensed.",
         f=dict(stmt="The EVSE shall supply one EV at a time through a single tethered Type 7 vehicle connector with the d.c. interface; the CP contact is not connected and PP is not sensed by the EVSE.")),
    dict(cid="V-13", id="SYS-CBL-001", action="Modify", imp="HW",
         reason="Contact 6 (CP) unwired; contact 7 (PP) only to PP-R.",
         f=dict(stmt="The vehicle connector shall conform to Standard Sheets 7B and 7C of IS 17017-2-7:2023 with contacts 1, 2, 5, 8 and 9 wired to the cable, contact 7 (PP) wired to PP-R only, and contact 6 (CP), if fitted for mechanical compatibility, left unconnected.")),
    dict(cid="V-14", id="SYS-CHG-008", action="Modify", imp="FW",
         reason="State machine keeps Annex EE states but detection, permission and session end are digital.",
         f=dict(src="Draft IS 17017-31 V2 Annex EE, adapted for CAN-only detection (V900 StateMachine sheet)")),
    dict(cid="V-15", id="SYS-CER-001", action="Modify", imp="CMP",
         reason="V900 cannot be type-tested as fully conforming to IS 17017-31.",
         f=dict(stmt="Each model shall be type-tested by an accredited laboratory to IS 17017-2-7 (connector), IS 17017-21-2 (EMC) and the applicable clauses of IS 17017-31, with deviation D-01 (no control pilot) declared in the test plan.",
                status="TBC", rat="Part 31 requires CP; the deviation must be visible to the lab and to BIS.")),
    dict(cid="V-16", id="SYS-CER-002", action="Modify", imp="CMP",
         reason="Certification route for a charger with a declared deviation is open.",
         f=dict(stmt="The certification route (BIS / QCO / CRS, or certification as part of the vehicle) for a charger with deviation D-01 shall be agreed before DVT.",
                status="TBC", src="BIS; V900 D-01")),
    dict(cid="V-17", id="SYS-CHG-021", action="Add", imp="HW",
         reason="Makes explicit that PP belongs to the scooter only.", after="SYS-CHG-020",
         f=dict(parent="SN-03", stmt="The PP contact shall connect only to PP-R in the vehicle connector; the EVSE electronics shall not connect to, drive or load PP.",
                rat="PP is the scooter's detection signal; V900 does not sense it, and any load on it would shift the scooter's PP-Detect.",
                src="V900 design", type="Derived", prio="M", method="I", tc="TC-SYS-01", alloc="SS-CBL", risk="L", status="Draft", pf="Inspection: PP wired to PP-R only.")),
    dict(cid="V-18", id="SYS-CHG-022", action="Add", imp="FW",
         reason="Without wire detection the end of a session (unplug) is seen as silence on CAN.", after="SYS-CHG-021",
         f=dict(parent="SN-03", stmt="The EVSE shall return to state A when it has received no EV frame for the specified time while its output is not energised.",
                param="No-frame time", mx=1.2, unit="s", cond="Output not energised", rat="The scooter stops CAN when it loses PP; 1.2 s is longer than the 1 s CAN timeout so a fault is reported first during a session.",
                src="V900 design", type="Derived", prio="M", method="T", tc="TC-CHG-01", alloc="SS-FW", risk="M", status="Draft", pf="")),
    dict(cid="V-19", id="SYS-CHG-023", action="Add", imp="HW",
         reason="Makes the unconnected CP contact explicit.", after="SYS-CHG-022",
         f=dict(parent="SN-01", stmt="The EVSE shall leave the CP contact unconnected: not driven, loaded or monitored, and open in the cable assembly.",
                rat="Stops a half-built CP circuit being mistaken for a compliant one.", src="V900 D-01", type="Derived", prio="M", method="I", tc="TC-SYS-01",
                alloc="SS-CBL", risk="L", status="Draft", pf="Inspection shows CP contact unwired; no CP circuit on the PCB.")),
    dict(cid="V-20", id="SYS-PRT-018", action="Add", imp="SAF HW",
         reason="Replaces the hardwired EV stop path that CP S2 provided, and is the charger's only hardwired sign of a withdrawal.", after="SYS-PRT-017",
         f=dict(parent="SN-12", stmt="The EVSE shall perform an emergency shutdown when the output current collapses under load (below 10 % of the regulated setpoint for more than 5 ms with a setpoint above 2 A): EV contactor opened or connector withdrawn.",
                param="Stop time", mx=30, unit="ms", cond="Output current from the DC-DC module measurement (TBC-28)",
                rat="Without CP or PP sense the current collapse is the charger's only hardwired sign that the scooter has opened its contactor or the connector has been pulled.",
                src="V900 design; H-14", type="Derived", prio="M", method="T", tc="TC-CHG-04", alloc="SS-CTL, SS-FW", risk="H", status="TBC", pf="")),
    dict(cid="V-21", id="SYS-SAF-009", action="Add", imp="SAF INT",
         reason="A standard Type 7 EV fits the connector; it must never be energised.", after="SYS-SAF-008",
         f=dict(parent="SN-03", stmt="The EVSE shall not energise a vehicle that does not complete the handshake and authentication; a vehicle that never starts CAN shall leave the EVSE silent in state A.",
                rat="A standard IS 17017-31 vehicle waits for CP that never comes and never sends CAN; nothing must happen.", src="V900 D-01", type="Derived", prio="M",
                method="T", tc="TC-INT-01", alloc="SS-FW", risk="M", status="Draft", pf="Standard Type 7 EV: EVSE stays silent, no energy transfer.")),
    dict(cid="V-74", id="SYS-PRT-012", action="Modify", imp="SAF FW",
         reason="V900 has no charger-side latch sense; the latch is on the scooter inlet and reported in 503H.",
         f=dict(stmt="The EVSE shall not energise the connector unless the EV reports the connector latched (503H B0 b1 = 1).",
                rat="LECCS places the latch on the vehicle inlet; the scooter reports it. V900 has no latch feedback of its own (A-V900-2).")),
    dict(cid="V-74", id="SYS-PRT-013", action="Modify", imp="SAF FW",
         reason="Unlatch detection comes from the scooter's 503H; withdrawal under load from the current collapse.",
         f=dict(stmt="The EVSE shall perform an emergency shutdown when the EV reports the connector unlatched during energy transfer or the output current collapses (SYS-PRT-018).",
                rat="503H arrives every 100 ms, so unlatch detection takes up to about 130 ms; the current collapse covers a real withdrawal faster.")),
    dict(cid="V-75", id="SYS-PRT-017", action="Modify", imp="SAF HW",
         reason="Current V900 hardware has no supply-PE check; the requirement stays and is open.",
         f=dict(status="TBC", rat="Kept as a requirement: V900 hardware has no PE detection circuit today (A-V900-3, TBC-29). Add one, or declare a deviation with a safety-case argument.")),
    dict(cid="V-76", id="SYS-CHG-018", action="Modify", imp="SAF HW",
         reason="Safe-to-unlatch needs output V and I; V900 takes them from the DC-DC module.",
         f=dict(cond="I and V from the DC-DC module measurement (TBC-28)", status="TBC")),
]

SSR_CHANGES = [
    dict(cid="V-22", id="CTL-001", action="Modify", imp="HW FW", reason="CP-PS design requirement replaced by CAN-only detection.",
         f=dict(parent="SYS-CHG-009", stmt="The CAN interface shall listen in state A and report the first valid EV frame to the state machine within the specified time.",
                param="Detection latency", mn=None, nom=None, mx=10, unit="ms", cond="", rat="Replaces CP and PP detection hardware.")),
    dict(cid="V-23", id="CTL-002", action="Delete", imp="HW SAF", reason="CP emergency comparator removed; there is no PP window comparator in V900."),
    dict(cid="V-24", id="CTL-003", action="Modify", imp="HW SAF", reason="Hardware shutdown inputs change.",
         f=dict(stmt="Current-collapse (EV contactor open or withdrawal) and > 150 V signals shall cut relay coil drive through hardware within the specified time.")),
    dict(cid="V-25", id="CTL-006", action="Add", imp="HW SAF", reason="Hardware part of SYS-PRT-018.",
         f=dict(parent="SYS-PRT-018", stmt="A current-collapse detector shall compare the measured output current with the regulated setpoint and assert the emergency input within the specified time.",
                param="Detection", mn=None, nom=None, mx=5, unit="ms", cond="Setpoint > 2 A; I < 10 % of setpoint; current from the DC-DC module (TBC-28)", rat="SF-07; SF-01.", method="T", status="TBC")),
]

NEED_CHANGES = [
    dict(cid="V-26", id="SN-01", reason="V900 charges the bundled scooter family only.", imp="INT",
         new=("SN-01", "EV user / OEM", "Charge the bundled scooter models (CAN-only detection interface, V900 compatibility list) by DC through one tethered Type 7 connector.", "M")),
    dict(cid="V-27", id="SN-04", reason="Full IS 17017-31 conformity is not possible without CP.", imp="CMP",
         new=("SN-04", "Regulator", "Be certifiable for sale in India, with deviation D-01 (no control pilot) from IS 17017-31 declared; meet IS 17017-2-7, -21-2 and radio approvals.", "M")),
]
SUBSYS_CHANGES = [
    dict(cid="V-28", id="SS-CTL", reason="CP interface removed; no PP sense; current-collapse detector added.", imp="HW",
         new=("SS-CTL", "Charge controller", "CAN-only detection (no CP, no PP sense), current-collapse detector, isolated CAN, state machine, independent safety path, watchdog, sensors, event log")),
]

# ------------------------------------------------------------------------------------------------ analysis tables (SOR / SyRS)
PIN_CHANGES = [
    dict(cid="V-29", key=5, reason="PE also carries PP-R for the scooter's PP-Detect.", imp="HW",
         new=(5, "PE", "Protective", "Fault-current rated, 2.5 mm²", "Bonded to plug earth pin; continuity ≤ 0.1 Ω; PP-R 150 Ω to PP in connector (for the scooter)", "Protective earth", "As before", "ISO-012, CHG-003")),
    dict(cid="V-30", key=6, reason="No CP circuit.", imp="HW CMP",
         new=(6, "CP", "Signal", "—", "NOT CONNECTED in V900: contact may be fitted for mechanical compatibility; no CP-PS, RP or CP detection", "—", "—", "CHG-023")),
    dict(cid="V-31", key=7, reason="PP is used by the scooter only; V900 does not sense it.", imp="HW SAF",
         new=(7, "PP", "Signal", "30 V / 2 A", "PP-R 150 Ω ±5 % to PE in connector, for the scooter's PP-Detect; NOT connected to EVSE electronics in V900",
              "Scooter-side detection", "Scooter-side (first-break contact)", "CHG-003, CHG-021")),
]

STATE_PP = {"A": "No EV frames (CAN silent)", "B1": "EV frames OK", "B2": "EV frames OK", "B3": "EV frames OK", "B4": "EV frames OK", "D1": "EV frames OK", "D2": "EV frames OK",
            "D3": "EV frames OK; current collapse armed", "D4": "EV frames OK", "E1": "EV frames OK → silent", "E2": "EV frames OK or lost", "E3": "Any"}
STATE_EDITS = [
    ("A", 9, "PP + CP detect → B1", "First valid EV frame → B1"),
    ("B1", 2, "CP and PP detect a vehicle", "First valid EV frame received (scooter starts CAN on its own PP detection)"),
    ("B4", 3, "Wait for EV charging-enabled (500H B1 b0) and CP Permission;", "Wait for EV charging-enabled (500H B1 b0) with latch confirmed (503H);"),
    ("B4", 9, "Enabled + Permission + schedule due → D1", "Enabled + latch + schedule due → D1"),
    ("B4", 11, "CP error → E3", "EV error / CAN timeout → E3"),
    ("D1", 2, "Charging enabled, Permission", "Charging enabled, latch confirmed"),
    ("D3", 10, "CAN 1 s; CP; OV/OC/OT monitors", "CAN 1 s; current collapse; OV/OC/OT monitors"),
    ("E1", 9, "EV unplugged → A", "No EV frame for 1.2 s (unplugged) → A"),
    ("E2", 9, "Unplug → A", "No EV frame for 1.2 s → A"),
]
STATE_CHANGE = dict(cid="V-32", reason="CP column and CP-based transitions replaced by CAN-only detection.", imp="FW")

PROT_CHANGES = [
    dict(cid="V-33", key="P-22", delete=True, reason="CP error band has no V900 equivalent (no PP sense).", imp="SAF FW"),
    dict(cid="V-34", key="P-23", delete=True, reason="CP emergency has no charger-side equivalent; covered by P-40 (current collapse) and the scooter contactor.", imp="SAF HW"),
    dict(cid="V-35", key="P-26", reason="Handshake timer now starts on the first EV frame.", imp="FW",
         new=("P-26", "Handshake timeout", "Time from first EV frame", "Firmware timer", "> 6 s without handshake", "±50 ms", "6 s", "No energisation",
              "Abort", "Return to E2", "Auto-retry ≤ 3", "—", "EVCommunicationError", "E305", "SYS-CHG-010, SYS-SAF-009")),
    dict(cid="V-36", key="P-40", add=True, reason="New protection for SYS-PRT-018.", imp="SAF HW",
         new=("P-40", "Current collapse (EV contactor opened / connector withdrawn)", "Measured I_OUT vs setpoint", "Current-collapse comparator (module current, TBC-28)",
              "I_OUT < 10 % of setpoint for > 5 ms (setpoint > 2 A)", "±0.1 A", "5 ms", "Stop ≤ 30 ms", "Emergency", "Safety path opens relays; log event", "New session",
              "508H B0 b0", "EVCommunicationError", "E308", "SYS-PRT-018, SYS-CHG-007")),
    dict(cid="V-77", key="P-41", add=True, reason="Session end without wire detection.", imp="FW",
         new=("P-41", "EV silent (session end)", "Time since last EV frame", "Firmware timer", "> 1.2 s with output not energised", "±10 ms", "1.2 s", "—",
              "Info", "Return to state A; keep last code", "Automatic", "—", "—", "—", "SYS-CHG-022")),
]

SF_CHANGES = [
    dict(cid="V-37", key="SF-01", reason="CP emergency → scooter contactor + current collapse.", imp="SAF",
         new=("SF-01", "Withdrawal under load: scooter opens its contactor on PP-Detect loss (IR-01); charger opens relays on current collapse", "≤ 30 ms", "CHG-007, PRT-018")),
    dict(cid="V-38", key="SF-02", reason="Latch loss now reported by the scooter (503H).", imp="SAF",
         new=("SF-02", "Latch loss under load reported in 503H → open relays", "≤ 130 ms (CAN cycle)", "PRT-013")),
    dict(cid="V-39", key="SF-06", reason="CP permission → digital permission.", imp="SAF",
         new=("SF-06", "No energisation unless the EV reports latch, D1 tests passed and CAN permits", "Continuous", "PRT-012, CHG-012")),
    dict(cid="V-40", key="SF-07", add=True, reason="New safety function for SYS-PRT-018.", imp="SAF",
         new=("SF-07", "Current collapse (EV contactor opened or connector withdrawn) → open relays", "≤ 30 ms", "PRT-018")),
]

HARA_CHANGES = [
    dict(cid="V-41", key="H-04", reason="Emergency path now scooter contactor, current collapse and the scooter-held latch.", imp="SAF",
         new=("H-04", "Arcing at contacts on unplug under load", "Forced removal during transfer", "Latch defeated or broken; firmware fault", "Burns, connector damage", 3, 3,
              "SG-04: No current through contacts at separation", "Latch held by the scooter until safe-to-unlatch; scooter opens its contactor on PP-Detect loss (IR-01); charger stops on current collapse ≤ 30 ms",
              "PRT-012/013/018, CHG-007, SAF-002/003", 2)),
    dict(cid="V-42", key="H-14", add=True, reason="New hazard from removing CP and PP sensing.", imp="SAF",
         new=("H-14", "No hardwired link between charger and scooter (no CP, no PP at the charger)",
              "Scooter BMS needs the charger to stop while CAN is disturbed, or the charger keeps a stale session after unplug",
              "V900 removes CP and charger-side PP sensing", "Overcharge, arcing at the EV contactor or connector, battery thermal event", 4, 3,
              "SG-14: Charger stops within 1 s of any EV stop request and within 30 ms of a current collapse",
              "CAN stop flag and 1 s timeout (E304); current-collapse detector (SF-07); voltage limit checked in hardware (P-13 / P-14); EV contactor as final barrier; latch held by the scooter",
              "PRT-018, COM-006, CHG-015, PRT-004/005/006, SAF-009", 2)),
]

COMPL_CHANGES = [
    dict(cid="V-43", key="cl.6.4.6", reason="No CP continuity monitoring.", imp="CMP",
         new=("IS 17017-31:2024", "cl.6.4.6", "CP continuity monitoring", "A", "Not implemented: no CP. Withdrawal stop by scooter contactor + current collapse (SF-01)", "NC - deviation D-01", "CHG-007, PRT-018", "TC-CHG-01")),
    dict(cid="V-44", key="cl.6.4.8", reason="Energisation gate without CP.", imp="CMP",
         new=("IS 17017-31:2024", "cl.6.4.8", "Energisation and control of supply", "A", "CAN permission gate (no CP); hardware current-collapse and OV paths", "NC - deviation D-01", "CHG-012, DCO-005…012", "TC-CHG-02, TC-DCO-02")),
    dict(cid="V-45", key="Annex B", reason="CP circuit and bands absent.", imp="CMP",
         new=("IS 17017-31:2024", "Annex B", "CP / PP circuit, bands, latch", "A", "PP-R and latch per Annex B (PP used by the scooter only); CP-PS, RP and bands not implemented", "NC - deviation D-01", "CHG-003, CHG-021, CHG-023", "TC-CHG-01")),
    dict(cid="V-46", key="Table 702", reason="Contact 6 fitted but unwired.", imp="CMP",
         new=("IS 17017-2-7:2023", "Table 702", "Pin assignment of d.c. interface; L1/N optional", "A", "Contacts 1, 2, 5, 7-9 wired (7 to PP-R only); contact 6 (CP) fitted, not connected", "C (contact fitted)", "FUN-003, CBL-001", "TC-CON-01")),
]

TC_CHANGES = [
    dict(cid="V-47", key="TC-CHG-01", reason="CP measurements replaced by CAN-only detection tests.", imp="VER",
         new=("TC-CHG-01", "CAN-only detection, session end and withdrawal stop (V900)", "Type", "T", "Scooter emulator (CAN + PP-Detect + contactor), DC load, scope",
              "EVSE silent until the first EV frame; PP not connected to EVSE electronics; back to A after 1.2 s of EV silence; withdrawal at 20 A",
              "Within SYS-CHG-007/009/021/022", "NABL lab")),
    dict(cid="V-48", key="TC-INT-01", reason="Interoperability limited to listed scooters plus a negative test.", imp="VER INT",
         new=("TC-INT-01", "Vehicle compatibility campaign (V900)", "PVT", "T", "Each listed scooter model + one standard Type 7 EV",
              "DC sessions, faults, scheduled start, withdrawal timing (IR-01); standard EV plugged in", "100 % sessions with listed scooters; IR-01 met; standard EV never energised (EVSE stays silent)", "Internal / OEM")),
]

INTIF_CHANGES = [dict(cid="V-49", key="II-04", reason="CP and PP lines not connected to the controller.", imp="HW",
                      new=("II-04", "SS-CBL → SS-CTL", "Connector temperature only (CP and PP not connected; latch status comes from the EV in 503H)", "Hardwired", "1 kHz sampling", "Safety-related"))]

TBC_ADD = [
    dict(cid="V-50", reason="Detection and withdrawal stop now depend on the scooter's behaviour, which Part 31 does not define for a charger without CP.", imp="HW SAF INT",
         new=("TBC-25", "Scooter interface requirement IR-01", "Scooter starts CAN ≤ 500 ms after its PP detection; opens its contactor ≤ 20 ms after PP-Detect loss; stops CAN when unplugged",
              "CHG-007/009/022, SAF-009", "Withdrawal stop and session start / end depend on it; must be in the scooter interface agreement", "Systems Eng + scooter OEM")),
    dict(cid="V-51", reason="No route yet for a charger with a declared Part 31 deviation.", imp="CMP",
         new=("TBC-26", "Certification route with deviation D-01", "Type test to applicable Part 31 clauses with D-01 declared; BIS route agreed before DVT",
              "CER-001/002", "Market entry date; may force CP back in", "Compliance")),
    dict(cid="V-52", reason="Residual risk of H-14 needs a safety-case decision.", imp="SAF",
         new=("TBC-27", "Acceptance of residual risk H-14", "No hardwired link; stop relies on CAN, the current collapse and the scooter contactor; residual index 8 (Serious)",
              "PRT-018, SAF-009", "Safety case; may require a hardwired EV stop or PP sense", "Safety Eng")),
    dict(cid="V-78", reason="Assumption A-V900-1: the controller needs output V and I.", imp="HW SAF",
         new=("TBC-28", "Output V / I measurement from the DC-DC module", "Module measures V and I for CC / CV and reports them to the controller every ≤ 5 ms (assumed)",
              "PRT-018, CHG-018, COM-002, MTR-001", "Without it: no current-collapse stop, no 509H values, no safe-to-unlatch check; V900 would need added sensing", "HW Lead")),
    dict(cid="V-79", reason="Assumption A-V900-3: current hardware has no PE check.", imp="SAF HW CMP",
         new=("TBC-29", "Supply PE check", "Current V900 hardware has no PE detection circuit",
              "PRT-017", "A session can start without PE; add a PE check or declare a deviation with a safety-case argument", "HW Lead + Compliance")),
]
RISK_ADD = [
    dict(cid="V-53", imp="CMP", reason="Compliance risk.",
         new=("R-11", "No CP: IS 17017-31 non-conformance blocks BIS / type approval or OEM acceptance", 3, 5,
              "Agree certification route before DVT (TBC-26); keep the CP circuit footprint on the PCB (not populated) so the T7-D09 build can restore it", "Compliance")),
    dict(cid="V-54", imp="INT", reason="Interoperability risk.",
         new=("R-12", "Standard Type 7 EVs plugged into V900 will not charge: customer confusion and returns", 3, 3,
              "Label 'For <scooter> models only'; app explains; compatibility list; SAF-009 fail-safe", "Product Mgmt")),
    dict(cid="V-55", imp="SAF INT", reason="Withdrawal-stop risk.",
         new=("R-13", "Withdrawal under load relies on the scooter's contactor and the charger's current collapse: if the scooter is slow, the DC contacts part under load and arc", 2, 4,
              "Latch held by the scooter until safe-to-unlatch; IR-01 timing in the interface agreement and verified at DV-INT-01; current collapse verified at DV-SAF-02", "Safety Eng")),
]

# ------------------------------------------------------------------------------------------------ verification (DVP, plans)
TEST_CHANGES = [
    dict(cid="V-56", id="DV-CTL-01", reason="CP tests replaced by CAN-only detection tests.", imp="VER",
         name="CAN-only detection and session end (V900)", std="V900 SyRS CHG-007/009/021/022; scooter emulator (CAN + PP-Detect)",
         acc="EVSE silent on CAN until the first EV frame, B1 ≤ 100 ms after it; no electrical connection to PP; back to A ≤ 1.5 s after the EV goes silent; withdrawal at 20 A stops ≤ 30 ms"),
    dict(cid="V-57", id="DV-CTL-03", reason="Adds the current-collapse emergency.", imp="VER",
         acc="Times ≤ Calcs H limits at 20 / 10 / 5 A; EV contactor opening and withdrawal (current collapse) stop the output ≤ 30 ms"),
    dict(cid="V-58", id="DV-INT-01", reason="Compatibility list plus negative test.", imp="VER INT",
         name="Vehicle compatibility (V900)",
         acc="100 % successful DC sessions with each listed scooter model (faults, scheduled start, paired-VIN auto-start); IR-01 timing met; a standard Type 7 EV is never energised (EVSE stays silent)"),
    dict(cid="V-59", id="DV-SAF-02", reason="New safety functions SF-01 and SF-07.", imp="VER SAF",
         acc="Relays open ≤ 30 ms with app MCU halted for current collapse (EV contactor / withdrawal) and > 150 V; latch loss (503H) stops ≤ 130 ms; aux-rail loss drops relays; self-test detects faults"),
]
PLAN_SUBS = [
    ("CP error / CAN loss (error), CP < 3.9 V / unlatch / > 150 V (emergency)", "EV error / CAN loss (error), withdrawal / EV contactor open (current collapse) / unlatch / > 150 V (emergency)"),
    ("CP/PP emulation", "scooter emulator (CAN + PP-Detect + contactor, no CP)"),
]
PLAN_CHANGE = dict(cid="V-60", reason="EVT / DVT procedures and test equipment no longer use CP or PP sense.", imp="VER")

DFMEA_CHANGES = [
    dict(cid="V-61", key="CP generator", reason="CP-PS removed; detection is the first EV frame.", imp="HW FW",
         new=dict(ss="SS-CTL", el="CAN detection (first EV frame)", fn="Detect the scooter by its first valid CAN frame; end the session when it goes silent", req="SYS-CHG-009/022; SSR-CTL-001",
                  fe="No charge (scooter not detected) or a stale session kept after unplug", S=5,
                  fm="Frame missed, bus-off or transceiver fault; silence not recognised", fc="Transceiver failure; firmware fault",
                  pc="Bus-off recovery; 1.2 s no-frame rule (CHG-022)", O=3, dc="DV-CTL-01", D=3,
                  pa="", da="", own="FW Lead", due="EVT", O2=3, D2=3)),
    dict(cid="V-62", key="CP emergency comparator", reason="CP comparator removed; the scooter's contactor is now part of the withdrawal stop.", imp="SAF INT",
         new=dict(ss="SS-CTL", el="Scooter contactor response (interface IR-01)", fn="Scooter opens its contactor ≤ 20 ms after PP-Detect loss", req="SYS-CHG-007; TBC-25",
                  fe="DC contacts part under load: arcing, connector damage", S=8, fm="Scooter opens late or not at all", fc="Scooter firmware or contactor driver",
                  pc="Interface agreement IR-01; latch held until safe-to-unlatch", O=3, dc="DV-INT-01 withdrawal test with each listed scooter", D=4,
                  pa="Add IR-01 to the scooter OEM acceptance tests", da="Withdrawal test at DVT", own="Systems Eng", due="DVT", O2=2, D2=3)),
    dict(cid="V-63", key="FM-065", add=True, reason="New failure modes of the current-collapse detector.", imp="HW SAF",
         new=dict(ss="SS-CTL", el="Current-collapse detector", fn="Detect a current collapse (EV contactor opened or connector withdrawn)", req="SYS-PRT-018; SSR-CTL-006",
                  fe="Arcing / overvoltage at the EV contactor or connector; no stop when needed", S=9, fm="Fails to detect (threshold or filter wrong)",
                  fc="Module current measurement slow or offset (TBC-28)", pc="Comparator on the measured current vs setpoint, 5 ms filter", O=3, dc="DV-SAF-02 with EV-emulator contactor", D=3,
                  pa="Second detection in firmware (current vs setpoint) as diagnostic", da="Fault injection at DVT", own="HW Lead", due="DVT", O2=2, D2=2,
                  id="FM-065", cls="CC")),
]

# ------------------------------------------------------------------------------------------------ builder source patches
CALC_PP_INPUTS = '''I("PP_LEAD", "PP contact lead: travel from PP break to DC contact break", "", 2.0, "mm", "TBC-25 (connector drawing)", "0.0")
I("V_WD", "Withdrawal speed, worst case (forced pull)", "", 1.0, "m/s", "Assumption", "0.0")
I("T_EV_DET", "Scooter PP-Detect debounce", "", 5, "ms", "IR-01 (TBC-25)")
I("T_EV_OPEN", "Scooter contactor opening time", "", 10, "ms", "IR-01 (TBC-25)")
I("T_CC_DET", "Charger current-collapse detection", "", 5, "ms", "SYS-PRT-018")
I("T_RELAY", "Charger relay opening time", "", 10, "ms", "SSR-CTL-003")
'''
CALC_PP_BLOCK = '''H("I. CONNECTOR WITHDRAWAL UNDER LOAD (V900: NO CP, NO PP SENSE)")
Fm("T_LEAD", "Time from PP break to DC contact break", "", "={PP_LEAD}/{V_WD}", "ms", "mm ÷ (m/s) = ms", "0.0")
Fm("T_EV_STOP", "Scooter stop after PP break", "", "={T_EV_DET}+{T_EV_OPEN}", "ms", "", "0")
Fm("T_CH_STOP", "Charger stop after the current collapses", "", "={T_CC_DET}+{T_RELAY}", "ms", "", "0")
Fm("V_WD_MAX", "Fastest pull the scooter stop can beat", "", "={PP_LEAD}/{T_EV_STOP}", "m/s", "", "0.00")
Fm("CHK_WD", "Current stopped before the DC contacts part at the worst-case pull?", "", '=IF({T_EV_STOP}<={T_LEAD},"OK","NO - latch must prevent withdrawal under load")', "", "", "@", "SYS-CHG-007")
'''
SOR_DATASHEET_PP = '''    ("4  DETECTION AND PROXIMITY (V900: NO CP, NO PP SENSE)", None),
    ("PP-R", "Proximity resistor (in connector, for the scooter)", "PP to PE", 142.5, 150, 157.5, "Ω", "CHG-003"),
    ("PP", "PP contact at the charger", "", "", "Not connected to EVSE electronics", "", "—", "CHG-021"),
    ("CP", "Control pilot", "Contact 6", "", "Not connected", "", "—", "CHG-023"),
    ("t_det", "First valid EV frame to state B1", "", "", "", 100, "ms", "CHG-009"),
    ("t_end", "Session end: no EV frame, output off", "", "", 1.2, "", "s", "CHG-022"),
    ("t_wd", "Withdrawal under load: current stopped", "Scooter contactor + current collapse", "", "", 30, "ms", "CHG-007, PRT-018"),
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
         'SUB = "900 W DC-only charger for Light Electric Vehicles, Type 7 connector, CAN-only detection (no CP, no PP sense) - Model V900"'),
        ('DOC_NO = "SE-SOR-V900-001"; REV = "A"; DATE = "26-Nov-2026"', 'DOC_NO = "SE-SOR-V900-001"; REV = "B"; DATE = "02-Dec-2026"'),
        ('("System of interest", "Type 7 (LECCS) 900 W DC-only wall-mounted EVSE: single tethered connector (d.c. interface)',
         '("System of interest", "900 W DC-only wall-mounted charger with Type 7 connector, CAN-only detection (no control pilot, deviation D-01; no PP sense): single tethered connector (d.c. interface)'),
        ("@@BLOCK@@      [(\"A\", DATE, \"Initial issue. Architecture@@TO@@      [24, 26, 60, 2, 22, 30])",
         '      [("A", DATE, "Initial issue of the V900 SOR, generated from SE-SOR-T7D-001 Rev A amd 1 with v900_delta.py: no control pilot; PP sense in the charger", "", "Systems Eng", ""),\n'
         '       ("B", DATE, "No PP feedback in V900 hardware: PP sense removed, detection by CAN only (first EV frame), session end on CAN silence, withdrawal stop by the scooter contactor (IR-01) and the current-collapse detector; '
         'latch status from 503H; TBC-28 (module V / I) and TBC-29 (PE check) opened. Changes V-01…V-79 in V900-CIA-001", "", "Systems Eng", "")],\n'),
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
        ('"Pilot error / after timeout"', '"CAN loss / after timeout"'),
        ('''    ("K-07", "CP-PS at 12 V ±1 V can put open-circuit CP above the 12 V Wait-band limit. The design value of 11.6 V ±0.3 V removes this (Calcs I)."),''',
         '''    ("K-07", "V900 has no CP and does not sense PP: it learns of a scooter only from its CAN frames and of a withdrawal only from the current collapse. At a worst-case 1 m/s pull the DC contacts part about 2 ms after PP (Calcs I), faster than any electrical stop, so the latch held by the scooter until safe-to-unlatch is the real protection against arcing."),'''),
        ("fanless thermal, sun derating, warranty, life, envelope, CP margins", "fanless thermal, sun derating, warranty, life, envelope, withdrawal timing"),
        ("DC power 30–120 V / ≤ 20 A, CP/PP, CAN 500 kbit/s (IF-03/04).", "DC power 30–120 V / ≤ 20 A, CAN 500 kbit/s; no CP, PP for the scooter only (IF-03/04)."),
        ('"Entry condition", "EVSE actions", "CP band",', '"Entry condition", "EVSE actions", "Detection (CAN)",'),
        ('for a 900 W Type 7 (LECCS) DC-only EVSE. It is the design', 'for the V900 900 W DC-only charger (Type 7 connector, CAN-only detection: no control pilot, no PP sense). It is the design'),
        ("governing EVSE standard IS 17017-31:2024.\"),", "governing EVSE standard IS 17017-31:2024, from which V900 deviates by having no control pilot (D-01, V900-CIA-001).\"),"),
    ],
    "sor/shared.py": [("Pilot & sequence", "Detection & sequence")],
    "vv/build_dvp.py": [('"CTL": "Pilot, sequence & CAN"', '"CTL": "Detection, sequence & CAN"'), ('"CHG": "Pilot & sequence"', '"CHG": "Detection & sequence"')],
    "vv/common.py": [('DATE = "26-Nov-2026"', 'DATE = "02-Dec-2026"'), ('rev="A"', 'rev="B"')],
    "vv/tests.py": [("# ---------------- Control pilot, sequence, CAN", "# ---------------- Detection, sequence, CAN")],
    "syrs/build_syrs.py": [
        ('DOC = "SE-SyRS-V900-001"; REV = "A"', 'DOC = "SE-SyRS-V900-001"; REV = "B"'),
        ('V900 900 W DC-only EVSE with tethered Type 7 (LECCS) connector, d.c. interface;', 'V900 900 W DC-only charger with tethered Type 7 connector, d.c. interface, CAN-only detection (no control pilot, deviation D-01; no PP sense);'),
        ('("CP Permission band, worst case", "5.37–6.25 V", "Inside > 4 to ≤ 8 V band", "CHG-001/002"),',
         '("Withdrawal under load", "PP leads the DC contacts by about 2 ms at 1 m/s; scooter stop 15 ms", "Latch must prevent withdrawal under load (Calcs I)", "CHG-007, PRT-018"),'),
        ('"Type 7 light EVs (e-2W, e-3W) with DC inlet per IS 17017-2-7 and Part 31 communication (Draft V2 Annex EE / FF), pack voltage 30–120 V", "Vehicles needing > 120 V or > 20 A"',
         '"Bundled scooter models on the V900 compatibility list: Type 7 DC inlet, Draft V2 Annex FF CAN started on the scooter\'s own PP detection, no CP, interface IR-01; pack 30–120 V", "Standard Type 7 EVs that require CP (never energised, SAF-009); vehicles needing > 120 V or > 20 A"'),
        ("BMS implementing Part 31 Draft V2 Annex EE / FF (DBC SE-CAN-V900-001).", "BMS implementing Draft V2 Annex EE / FF without CP; the scooter starts CAN on its own PP detection and opens its contactor ≤ 20 ms after PP-Detect loss (IR-01, TBC-25). Latch status reported in 503H."),
        ("@@BLOCK@@r = table(wh, 5, [\"Rev\", \"Date\", \"Description\", \"Affected documents\", \"Author\"], [@@TO@@setup(wh, DOC, REV, land=False)",
         '''r = table(wh, 5, ["Rev", "Date", "Description", "Affected documents", "Author"], [
    ("A", "02-Dec-2026", "First issue of the V900 SyRS: generated from SE-SyRS-T7D-001 Rev A amd 1 with v900_delta.py (no control pilot; PP sense in the charger).", "-", "System Engineer"),
    ("B", "02-Dec-2026", f"No PP feedback in V900 hardware: CAN-only detection; withdrawal stop by the scooter contactor (IR-01) and the current collapse. {N_SYS} system requirements, {N_SSR} subsystem requirements, {N_TBC} TBC items.", "All V900 documents", "System Engineer")], WH, center=(1, 2))
r += 2; sec(wh, r, "Changes against the T7-D09 V2 baseline (full list with old and new text: Change Impact Analysis V900-CIA-001)", 5); r += 1
table(wh, r, ["CR", "Date", "Change", "Affected documents", "Reason"], [
    ("V-01…V-21, V-74…V-76", "02-Dec-2026", "System requirements: CHG-001/002/006 deleted; CHG-004/005/007/008/009/012/016/018, PRT-012/013/017, SAF-002, ISO-011, FUN-001/006, CBL-001, CER-001/002 modified; CHG-021…023, PRT-018, SAF-009 added.", "SyRS, SOR, DVP", "No control pilot (D-01) and no PP sense"),
    ("V-22…V-28", "02-Dec-2026", "Subsystem requirements CTL-001/003 modified, CTL-002 deleted, CTL-006 added; needs SN-01 and SN-04 reworded; SS-CTL scope changed.", "SyRS, SOR", "CAN-only detection"),
    ("V-29…V-55, V-77…V-79", "02-Dec-2026", "Pins, state machine, protection P-22/23 deleted, P-26/40/41, safety functions SF-01/02/06/07, hazards H-04/H-14, compliance, test cases, TBC-25…29, risks R-11…13.", "SOR, SyRS", "Safety and compliance consequences"),
    ("V-56…V-63", "02-Dec-2026", "DVP tests DV-CTL-01/03, DV-INT-01, DV-SAF-02; EVT / DVT procedures; DFMEA lines for CAN detection, the scooter contactor and the current-collapse detector.", "DVP, EVT, DVT, DFMEA", "Verification of the new design"),
], WH, center=(1, 2))
'''),
    ],
}
SRC_PATCH_INFO = dict(cid="V-64", reason="Calcs I (CP divider) replaced by the withdrawal timing budget; datasheet section 4; key result K-07; StateMachine column; SyRS key values, scope and A-02.", imp="HW DOC")

# ------------------------------------------------------------------------------------------------ items outside the generated workbooks
OTHER_IMPACTS = [
    ("V-65", "CAN database (DBC) and CAN matrix", "SE-CAN-T7D-001", "None: CP and PP are not CAN signals; every frame, signal and timing is unchanged.", "Frames and signals reused unchanged (LECCS_IS17017-31_V2_V900.dbc; only names and comments differ)."),
    ("V-66", "CANoe simulation", "T7D09_LECCS_CANoe package", "Charger node used CP for display and the plug state for detection.",
     "V900 package Rev B: detection on the first EV frame, session end on CAN silence, current-collapse emergency (withdrawal, EV contactor), PP-R-open and standard-EV cases; test module TC-12…16."),
    ("V-67", "Fig. 11 system flow with CAN IDs", "T7-D09 Fig. 11 Rev B", "CP rows (Wait / Permission / Error) and CP emergency.", "Fig. 11-V900 Rev B."),
    ("V-68", "Vehicle interface circuit", "Draft V2 Fig. AA.1", "CP-PS, RP and CP-D removed; PP to the scooter only; current-collapse detector added.", "Fig. 12-V900 Rev B (interface, withdrawal timeline, safety chain)."),
    ("V-69", "Figs 02, 04, 05, 07, 08, 09, 10 (architecture, flows, sequence)", "T7-D09 figure set", "Show CP blocks, CP bands or CP emergency.", "Open: redraw for V900. Fig. 03 is done (Fig. 3-V900 Rev B)."),
    ("V-70", "Interactive CAN simulator", "Artifact 'Ideal CAN Session Simulator'", "Bus view prints CP voltage; sequence text mentions CP bands.", "V900 simulator Rev B (CAN-only detection text)."),
    ("V-71", "SyRS shared doc", "T7-D09 SyRS (Claude doc)", "Describes the CP-based design.", "No change: it stays the T7-D09 document. V900 uses the generated workbook."),
    ("V-72", "Scooter firmware (OEM)", "EV side (outside this baseline)", "Scooter must start CAN on its own PP detection, must not require CP and must open its contactor ≤ 20 ms after PP loss (IR-01).", "Interface agreement with the scooter OEM (TBC-25); compatibility list."),
    ("V-73", "Bill of materials", "T7-D09 controller BOM", "Removes CP-PS supply, RP, CP ADC and CP comparator; no PP sense; adds the current-collapse comparator on the module current.",
     "Net cost reduction; keep the CP footprint (DNP) to allow a T7-D09 build from the same PCB (R-11)."),
]

DEVIATIONS = [
    ("D-01", "No control pilot", "IS 17017-31:2024 cl.6.4.6, cl.6.4.8, Annex B; Draft V2 Annex AA (Table AA.1, AA.2), Annex EE (CP column of Table EE.1, B1 detection)",
     "V900 has no CP-PS, RP or CP detection. Detection by the first EV frame; emergency on withdrawal by the scooter contactor (IR-01) and the current collapse. The charger does not sense PP (not required of an EVSE by the standard).",
     "V900 cannot claim conformity to IS 17017-31 or LECCS interoperability. Type test with declared deviation; route TBC-26.", "V-01…V-08, V-43…V-45"),
    ("D-02", "Restricted vehicle compatibility", "IS 17017-31 scope (any compliant EV); SYS-FUN-006 of the baseline",
     "Only scooters that start CAN on their own PP detection, do not need CP and meet IR-01 will charge.",
     "Standard Type 7 EVs physically fit but are never energised (SAF-009: the EVSE stays silent). Product must be labelled and sold for the listed scooters only.", "V-11, V-21, V-26, V-48, V-58"),
]
