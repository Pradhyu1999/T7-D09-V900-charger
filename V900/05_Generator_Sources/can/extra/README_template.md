# V900 LECCS V2 – DBC and CANoe simulation (Rev B: CAN-only detection, no CP, no PP sense)

This package is the CANoe simulation for the **V900**. The V900 is the T7-D09 900 W DC-only charger built **without a control pilot (CP)** and, from Rev B, **without PP sensing in the charger**. The charger knows a scooter is there only when the scooter starts talking on CAN. The CP removal is deviation D-01 from IS 17017-31; the change impact analysis is V900-CIA-001 Rev B.

- **Protocol basis:** unchanged. Draft IS 17017-31 Version 2 (Jul-30 draft), Annex EE (DC sequence) and Annex FF (CAN), from github.com/chargeforbharat/LECCS.
- **CAN database:** same frames, bit positions, scaling and cycle times as the T7-D09 DBC (22 frames; checked with cantools). CP and PP are not CAN signals, so nothing on the bus changes.
- **Names (Dec 2026):** message and signal names follow the LECCS repo DBC `IS_17017_31_Updated.dbc` (for example `se_param_1`, `ev_supply_equipment_ready`, `available_dc_output_current`). ID, protocol ID and VIN frames carry one text signal each (`ev_vin_wmi` and so on), and two V1 signals of the original `IS_17017-31.dbc` are kept at byte 1 bit 4 (`wait_request_to_delay_energy_transfer` in 500H, `waiting_state_before_charging_start` in 508H, always 0 in the model). `digital_communication_toggle` and `control_protocol_number` exist in two messages, so CAPL uses them only through a message (`m508.digital_communication_toggle`). The mapping from the earlier names is in `tools/leccs_names.py`. The ASC traces are unchanged byte for byte.
- **What changes:** how the charger detects, permits and stops. The simulation control DBC also changes.

## What is different from the T7-D09 package

| Item | T7-D09 | V900 Rev B |
|---|---|---|
| Vehicle detection | CP falls to the Wait band; PP | First valid EV frame. The scooter starts CAN on its own PP-Detect (the cable PP-R goes to the scooter only) |
| Permission to energise | CP Permission band + 500H enable | 503H latch + 500H enable (digital only) |
| PP / CP fault before energising | CP Error band → E301 | Not detectable by the charger. With PP-R open the scooter never starts CAN, so the charger stays silent in A. E301 / E302 are not used |
| Unplug under load | CP / PP lost → stop | PP breaks first at the scooter; the scooter opens its contactor ≤ 20 ms (interface IR-01); the charger sees the current collapse → relays open (**E308**), ≤ 30 ms in total |
| Scooter opens its contactor under load | (CP S2 would stop the charger) | Current-collapse detector: I < 10 % of the regulated value for 5 ms → relays open (**E308**) |
| End of session | CP back to 12 V | No EV frame for 1.2 s with the output off → state A (last error code kept for display) |
| Standard Type 7 EV that needs CP | Charges | Waits for CP and never starts CAN → the charger stays silent in A, never energised |
| `EnvEVSE_CP_V` | CP voltage | Removed. New output `EnvEV_Contactor` |
| Charger fault 6 | – | PP-R open in the cable (the scooter reads "not connected") |
| Scooter faults 4 / 5 | – | 4 = contactor opens under load without a CAN stop; 5 = standard EV that needs CP |
| Test module | TC-01 … TC-12 | TC-01 … TC-16 (TC-12 changed; TC-13 to TC-16 new) |

The sources are generated from the T7-D09 package by `tools/make_v900_can.py`. Every change is a text patch, so the two packages cannot drift apart unnoticed.

**Safety note.** Without CP and without PP sense, nothing in the charger reacts to the connector being pulled until the current collapses. The protection against arcing on a fast pull is the connector latch (driven from 503H), backed by the scooter's contactor response (IR-01) and the charger's current-collapse detector. See SOR Calcs I and open items TBC-25 to TBC-29.

## Contents

| Folder / file | What it is |
|---|---|
| `dbc/LECCS_IS17017-31_V2_V900.dbc` | Protocol database. Frame layout as in the T7-D09 DBC; message and signal names as in the LECCS repo DBC `IS_17017_31_Updated.dbc`. |
| `dbc/V900_SimControl.dbc` | Simulation controls and outputs as environment variables (no frames). |
| `capl/EVSE_V900.can` | Charger node: CAN-only detection, current-collapse emergency through a modelled hardware path, 1.2 s CAN-silence end of session, Annex EE state machine, VIN authentication, short-circuit test, 900 W / 20 A power stage with derating. |
| `capl/EV_Scooter_V900.can` | Scooter node. It starts CAN on its own PP detection and opens its contactor within 20 ms of losing PP. Pack model, BMS CC/CV, latch and contactor sequence. Fault 4 opens the contactor under load; fault 5 is a standard EV that waits for CP. |
| `capl/V900_TestModule.can` | Automated test module, TC-01 to TC-16, linked to DVP tests and SYS requirements. It takes about 5 minutes. |
| `traces/V900_S1…S12_*.asc` | {N_SCEN} reference scenarios produced from the same logic. |
| `traces/LECCS_V2_HappyFlow_Reference_PCAN.asc` | The real V2 session from the repo, for comparison. |
| `docs/V900_LECCS_V2_CAN_Matrix_SE-CAN-V900-001_RevA.xlsx` | Communication matrix: bus, messages, signals, sequence, error codes (E308 for V900), notes and test map. |
| `docs/V900_Emergency_Stops_S9_S11.png` | The two emergency stops at 4 ms resolution. |
| `docs/V900_S1_FullCharge_Session.png` | A full simulated session. |
| `tools/` | Python sources: `refmodel.py` and `scenarios.py` (reference model and checks), `gen_dbc.py` (DBCs), `capl_lint.py`, `plot_v900.py`, and `make_v900_can.py` (the patch list against the T7-D09 package). |

## Set up in CANoe (about 5 minutes)

The steps are the same as for the T7-D09 package. Only the file names change.

1. **Create the configuration.** Unzip to a short path, for example `C:\V900_CAN\`. Choose **File → New**, pick the template **CAN 500 kBaud 1 channel**, and save it as `V900_LECCS.cfg`.
2. **Add the databases.** In **Simulation Setup**, right-click **Databases** and add both files from `dbc\`. Accept creating nodes **EV** and **EVSE**.
3. **Assign the CAPL programs.** Set node **EVSE** to `capl\EVSE_V900.can` and node **EV** to `capl\EV_Scooter_V900.can`.
4. **Choose the bus mode.** Use **Simulated Bus**, or one VN channel in loopback.
5. **Compile all nodes.**
6. **Run it.** Start the measurement, click into the **Write** window, press **h** for the keys, then **p** to plug in.
7. **Graphics (recommended).** Add `dc_output_current`, `requested_dc_output_current`, `EnvEVSE_State`, `EnvEVSE_ErrorCode` and `EnvEV_Contactor`.
8. **Automated tests.** In **Test Setup**, insert a **CAPL Test Module** with `capl\V900_TestModule.can`, compile, start the measurement and run the module. Keep both simulation nodes active, and don't press keys during the run.

## Controls

| Key | Action | Key | Action |
|---|---|---|---|
| `p` | plug / unplug | `a` | owner approves an unknown VIN |
| `s` | rider stops charging | `x` | stop from the charger |
| `v` | VIN: paired / unknown / none | `m` | 'any vehicle' mode |
| `e` | scooter fault: none / high battery temp / CAN silent / wrong protocol / **contactor opens under load** / **standard EV needs CP** | `f` | charger fault: none / DC OV / short-circuit test / over-temp / insulation / CAN silent / **PP-R open** |
| `b` | pack LFP ⇄ NMC (while unplugged) | `u` / `d` | mains +5 V / −5 V |
| `+` / `-` | start SoC ±10 % | `t` / `g` | ambient +5 / −5 °C |
| `k` | battery time scale | `r` | clear all injected faults |

Try these in order: **p** (normal session), then **e** ×4 during charging (contactor opens → E308), then **r**, **p**, **p** and **p** again during charging to unplug (E308, then state A after 1.2 s). For the PP-R fault, press **f** ×6 before plugging in (the scooter stays silent, the charger stays in A).

## Detection and stop timing in the model

| Quantity | Value | Source |
|---|---|---|
| Detection | first valid EV frame (500H / 501H / 503H …) | SYS-CHG-009 |
| End of session | no EV frame for 1.2 s with the output off → state A | SYS-CHG-022 |
| Scooter contactor after PP loss | ≤ 20 ms | interface IR-01 (TBC-25) |
| Current collapse | I < 10 % of the regulated current for 5 ms, command > 2 A | SYS-PRT-018 |
| Relays open after collapse | ≤ 30 ms from the event | SYS-CHG-007 |

## What was checked here

- **DBC:** the protocol DBC loads in strict mode. Every signal keeps the T7-D09 start bit, length, byte order, sign, scale, offset and unit under its LECCS name, and the names match `IS_17017_31_Updated.dbc` except the four repo errors that are corrected (587H signal name, the two 504H signals copied into 505H, the unit of `battery_current`).
- **Logic:** the reference model runs {N_SCEN} scenarios with {N_CHECKS} checks; **{N_FAIL} failed**. The T7-D09 checks still pass, and these were added:
  - the charger transmits nothing before the first EV frame;
  - unplug under load: 0 A at +20 ms, E308 at +28 ms (limit 30 ms), state A about 1.2 s after the last EV frame;
  - PP-R open: the scooter stays silent, the charger stays in A, no energy;
  - contactor opens under load: E308 at +8 ms (limit 30 ms);
  - standard EV that needs CP: the charger stays silent in A for 9 s, never energised.
- **CAPL:** linted against both DBCs (names, declarations, braces, reserved words, no `.raw`), 0 issues. Not compiled here, because there is no CANoe in this environment. If the first compile reports anything, send the message text and line number.

## Limits of the model

- The scooter's 20 ms contactor response (IR-01) is an assumption until the scooter supplier confirms it (TBC-25). If it is slower, the DC pins can part under load on a fast pull; the latch is then the only protection.
- Output current is measured by the model directly. On the real V900 it depends on the DC-DC module reporting V and I (TBC-28).
- A standard Type 7 EV may behave differently from fault 5. For example, it might start CAN and then report a CP error (E307). Both outcomes leave the EV unenergised.
