# T7-D09 V2 and V900: document and simulation package

Issued 02-Dec-2026. This package holds two variants of the same 900 W DC-only home charger for the bundled scooter. Both use a Type 7 connector and the CAN layer of Draft IS 17017-31 Version 2.

| Folder | Variant | Detection | Standard claim |
|---|---|---|---|
| `T7-D09_V2/` | Baseline, Rev A amd 1 | Control pilot (CP) + proximity pilot (PP) + CAN | IS 17017-31 (Draft V2 Annex AA / EE / FF) |
| `V900/` | Derived variant, Rev B | CAN only: **no CP, no PP sense** in the charger | Deviation D-01 declared; only scooters on the V900 compatibility list (D-02) |

## CAN_Matrix

`LECCS_V2_CAN_Matrix_T7-D09_V900_RevB.xlsx` covers both variants, because their frames are identical. It has:

- messages with bus load;
- all 150 signals;
- an 8 x 8 bit map of every frame;
- the value tables;
- a live **Decoder**: type an ID and 8 hex bytes from a trace to see every signal;
- a live **Encoder**: type values or meanings to get the 8 bytes;
- error codes, and real trace frames decoded step by step.

`build_matrix.py` regenerates the workbook from `spec.py`.

## T7-D09_V2

| Folder | Contents |
|---|---|
| `01_Requirements` | SOR and technical specification (SE-SOR-T7D-001), System Requirements Specification (SE-SyRS-T7D-001) |
| `02_Verification` | DVP&R (SE-DVP-T7D-001), EVT plan, DVT plan, DFMEA (SE-FMEA-T7D-001) |
| `03_Figures` | Fig. 01-11: context, power architecture, state machines, flows, sequence, V-model, system flow with CAN IDs |
| `04_CAN` | Protocol DBC (SE-CAN-T7D-001) and the CANoe package: CAPL nodes, test module TC-01…12, control DBC, 9 ASC traces, CAN matrix, README with CANoe setup |
| `05_Simulator` | Interactive CAN session simulator, a single offline HTML file you open in a browser |

## V900

| Folder | Contents |
|---|---|
| `00_Change_Impact` | **v900_delta.py**: the file that defines every change against T7-D09 V2 (V-01…V-79). **V900-CIA-001**: the change impact workbook (register with old and new text, requirement detail, ripple to tests / safety / DFMEA, deviations, affected documents, unchanged items, open items) |
| `01_Requirements` | SOR (SE-SOR-V900-001 Rev B) and SyRS (SE-SyRS-V900-001), generated from the V2 sources plus the delta. **SyRS Rev C** (`V900_SyRS_SE-SyRS-V900-001_RevC.xlsx`) is the current design: 750 W, the charger transmits first, key-ON pause / resume, connector latched after a full charge. 287 system and 53 subsystem requirements, one state requirement per state (State_Requirements: pre-condition, actions, next states and faults in one cell, every CAN signal written as CAN ID, signal name and value, SYS-STA-001…017), plus sheets for states (17) with entry and action conditions (151 rows, each with a priority class and rank), transitions (45), automatic state-machine checks (State_Checks, 16 checks), a timing budget (22 reaction chains), protection (50 rows), fault management (Fault_Management: for every fault how it is entered, what the charger does while it is active, when it clears, the state after it clears and whether it is auto-recoverable or non-recoverable; fault reaction by state; open points), a CAN matrix in the customer format (CAN_Matrix: requirement ID, CAN ID, TX/RX, message, signal, scope, cycle and state for all 82 signals, traced to SyRS requirements and state rules), error codes, parameters (82) and the status light. `V900_State_Table_SE-SyRS-V900-001_RevC.json` is the same state table in machine-readable form; the simulator is built from it. Rev B is kept for reference |
| `02_Verification` | DVP&R, EVT plan, DVT plan, DFMEA for V900 |
| `03_Figures` | Fig. 3-V900 (charger state machine, CAN-only detection), Fig. 11-V900 (system flow with CAN IDs, no CP), Fig. 12-V900 (interface, withdrawal timing, safety chain), Fig. 13-V900 (DFMEA boundary diagram), system block diagram, charging flow (750 W, key-ON resume) and signal timing per state. All five working diagrams are also in one multi-page draw.io file, `V900_All_Diagrams.drawio` (System Block, Charging Flow, State Machine, State Machine with CAN names, Timing Diagram). The diagrams also come as separate editable draw.io files and reflect the 750 W / key-ON resume decisions, which are in SyRS Rev C but not yet in the SOR, DVP or DFMEA (still Rev B) |
| `04_CAN` | **V900 CAN matrix SE-CAN-V900-001 Rev B** (`V900_CAN_Matrix_SE-CAN-V900-001_RevB.xlsx`: messages, signals, signal / node matrix, byte layout, value tables, signal values per state, timing, faults, name mapping, open items; current design, LECCS names). Protocol DBC and the V900 CANoe package: CAN-only charger node, test module TC-01…16, 12 ASC traces, CAN matrix, plots. Frame layout as in V2; message and signal names as in the LECCS repo DBC `IS_17017_31_Updated.dbc` (Dec 2026, see below) |
| `05_Generator_Sources` | Python sources that rebuild the V900 set from the V2 sources and the delta. `syrs750/` builds SyRS Rev C from the Rev B data plus `revc_reqs.py` (requirement edits and new requirements) and `revc_tables.py` (states, transitions, protection, parameters, status light, error codes, tests, TBC items), `revc_states.py` (entry and action conditions), `revc_faults.py` (fault management sheet), `revc_statereq.py` (state requirements sheet, built from the States rows), `revc_canmatrix.py` (CAN matrix sheet, read from `04_CAN/V900_LECCS_CANoe/tools/spec.py` and checked against the DBC), `check_states.py` (state-machine checks SC-01…SC-16 and the JSON export) and `revc_timing.py` (timing budget). `simc/` builds the Rev C simulator: `build_simc.py` combines `engine_c.js` (the model) with the DBC and the state-table JSON and inlines it into `page_c.html`; `node test_engine.js` runs the 21 scenarios and `node check_d4_idle.js` checks that every way out of ramp-down ends in idle |
| `06_Simulator` | **`V900_Charger_Simulator_RevC.html`**: the current reference simulator, a single offline HTML file. It runs the 151 entry and action conditions of SyRS Rev C (bound to the table by ID, so the build fails if code and table differ), with a scooter model that follows IR-01, a live state diagram, fault injection, strip charts, a rule log, a decoded CAN trace (save as Vector ASC or CSV), timing checks against the Timing_Budget, 21 scenarios that can be saved as JSON test vectors, and a Live CAN mode for the bench (SLCAN USB–CAN adapter over Web Serial in Chrome or Edge; acts as the charger, the scooter or a monitor; not yet tried with hardware). `V900_Interactive_CAN_Simulator.html` is the earlier session simulator, kept for reference. It follows the current design (750 W, the charger transmits first, detection by CAN with no CP and no PP sense, key-ON pause and resume without re-authentication, connector latched after a full charge until key ON). Signal names, value names and scaling are generated from the DBC by `05_Generator_Sources/sim/make_sim.py` |

## Key differences in V900

Rev B reflects the actual V900 hardware: no CP, no PP feedback, no latch sense, no output V/I sense in the charger.

- **Detection:** the first valid EV frame. The cable's PP-R goes to the scooter only; the scooter starts CAN on its own PP-Detect.
- **Permission:** 503H latch = 1 (reported by the scooter, which drives the latch) and 500H charging enabled.
- **End of session:** no EV frame for 1.2 s with the output off → state A.
- **Emergency path:** current-collapse detector (E308) covers both the scooter opening its contactor under load and a pull under load (the scooter opens its contactor ≤ 20 ms after losing PP, IR-01). E301 / E302 are not used.
- **Withdrawal under load:** on a fast pull the DC pins part about 2 ms after PP, before anything can stop the current. The connector latch is the real protection (SOR Calcs I).
- **Standard Type 7 EVs:** never start CAN, so they see only the charger's standby frames and are never energised (SAF-009). Since SyRS Rev C the charger transmits from power ON (deviation D-03).
- **CAN:** frame layout unchanged.
- **Signal names (Dec 2026):** the V900 DBC, CANoe package, CAN matrix, simulator and diagrams use the message and signal names of the LECCS repo DBC `IS_17017_31_Updated.dbc` (for example `se_param_1`, `ev_supply_equipment_ready`, `available_dc_output_current`). ID, protocol ID and VIN frames carry one text signal each. Two V1 signals of the original `IS_17017-31.dbc` are kept at byte 1 bit 4 (`wait_request_to_delay_energy_transfer`, `waiting_state_before_charging_start`). `digital_communication_toggle` and `control_protocol_number` appear in two messages, so always name the message with them. The old-to-new mapping is in `V900/05_Generator_Sources/can/leccs_names.py`. The T7-D09 V2 set and the Rev B workbooks still use the earlier names.
- **Open decisions** (V900-CIA-001, sheet Open_Items):
  - TBC-25: scooter interface requirement IR-01 (CAN start, contactor ≤ 20 ms on PP loss);
  - TBC-26: certification route;
  - TBC-27: acceptance of the residual risk H-14;
  - TBC-28: output V / I from the DC-DC module (assumed);
  - TBC-29: supply PE check (missing in current hardware).
- **Open decisions in SyRS Rev C** (sheet TBC): short-circuit test voltage (TBC-33: Draft V2 3–15 V across 1000 Ω vs 58.4 V in the flow), mains limits (TBC-03, TBC-17), resume window (TBC-30), B4 permission timeout (TBC-31), safe-to-unlatch level (TBC-34), fault recovery split (TBC-47), end-of-charge criterion (TBC-48).

## Not in this zip

- **T7-D09 SyRS shared doc:** an online document. The V2 SyRS workbook holds the same content.
- **V2 figures 01-02 and 04-10:** V900 has not redrawn them yet (change impact row V-69). Fig. 3 and the simulator are done for V900.

## Status

- All workbooks recalculate with 0 formula errors.
- SyRS quality gates: 13 pass; 8 compound statements are marked for review at SRR. SyRS Rev C: 21 pass; 6 compound statements inherited from Rev B are marked for review at SRR. State-machine checks: 16 of 16 pass. Timing budget: 22 of 22 chains within their limits (4 tight).
- CAN reference models: 0 failed checks (V2: 9 scenarios; V900: 12 scenarios, 173 checks).
- Rev C simulator: 21 of 21 scenarios pass. Building it, the ramp-down-to-idle check and the fault-management review found 16 problems in the state requirements; all are fixed in SyRS Rev C (sheet Changes, C-15 to C-20) except TBC-25 (the scooter re-sends its VIN after every CAN start), which is open with the scooter maker.
- CAPL: lint is clean. The code has not been compiled in CANoe yet.

## Public release notes

- **Classification:** these documents were released publicly on 02-Dec-2026. Each workbook is marked "Public".
- **Fictitious identifiers:** the charger serial numbers, scooter VINs and EV IDs in the simulation are made up. The exception is `LECCS_V2_HappyFlow_Reference_PCAN.asc`, which is the public reference trace from github.com/chargeforbharat/LECCS.
- **Engineering drafts:** the documents are drafts based on Draft IS 17017-31 Version 2. They are not certified or type-tested. Check them against the published standard before using them in a product.
- **Placeholders:** names and signatures in the approval tables are left as `[Name]`.
