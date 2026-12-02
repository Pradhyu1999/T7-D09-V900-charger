# T7-D09 LECCS V2 – DBC and CANoe simulation

This package contains the CAN database for the T7-D09 900 W DC-only Type 7 (LECCS) charger and a CANoe simulation of the charger and a scooter on one CAN channel.

- **Protocol basis:** Draft IS 17017-31 Version 2 (Jul-30 draft): Annex EE (DC charging sequence) and Annex FF (CAN). The draft comes from github.com/chargeforbharat/LECCS.
- **Cross-checks:** the repo's `IS_17017_31_Updated.dbc` and its real V2 happy-flow CAN trace.

## Contents

| Folder / file | What it is |
|---|---|
| `dbc/LECCS_IS17017-31_V2_T7D09.dbc` | Protocol database. It has 22 frames (500H–505H, 580H–583H, 588H–58AH from the EV; 508H–50BH, 510H, 584H–587H from the EVSE) and 150 signals, each with a comment, start value and value table. ID and VIN frames are decoded as ASCII characters. |
| `dbc/T7D09_SimControl.dbc` | Simulation controls and outputs as environment variables (no frames). |
| `capl/EVSE_T7D09.can` | Charger node: Annex EE state machine, VIN authentication, short-circuit test, 900 W / 20 A power stage with mains and ambient derating, and all supervision timeouts. |
| `capl/EV_Scooter.can` | Scooter node: LFP 51.2 V or NMC 72 V pack model (OCV, R0, polarisation), BMS CC/CV requests, latch and contactor sequence. |
| `capl/T7D09_TestModule.can` | Automated test module, TC-01 to TC-12, linked to DVP tests and SYS requirements. It takes about 4 minutes. |
| `traces/T7D09_S1…S9_*.asc` | Nine reference scenarios produced from the same logic. You can replay them or view them offline. |
| `traces/LECCS_V2_HappyFlow_Reference_PCAN.asc` | The real 491 s V2 session from the repo (6 kW charger, 55 A), converted from PCAN to ASC. |
| `docs/T7D09_LECCS_V2_CAN_Matrix_SE-CAN-T7D-001_RevA.xlsx` | Communication matrix: bus, messages, signals, sequence, error codes, corrections and test map. |
| `docs/*.png` | Plots of a full simulated session and its start-up detail. |
| `tools/` | Python sources. `spec.py` is the single source of the DBC; `gen_dbc.py` writes it; `refmodel.py` and `scenarios.py` hold the reference model and checks; `capl_lint.py` checks the CAPL against the DBCs. |

## Set up in CANoe (about 5 minutes)

Menu names differ slightly between CANoe versions. The steps below use the ribbon UI of CANoe 11 and later.

1. **Create the configuration.** Unzip the package to a short path, for example `C:\T7D09_CAN\`. Then choose **File → New** and pick the template **CAN 500 kBaud 1 channel**. Save it as `T7D09_LECCS.cfg` in that folder.
2. **Add the databases.** Open **Simulation Setup**. Right-click **Databases** under the CAN network, choose **Add…**, and add both files from `dbc\`. If CANoe offers to synchronise or create nodes from the database, accept: this creates nodes **EV** and **EVSE**.
3. **Assign the CAPL programs.** Open the node **EVSE** → **Configuration…**, and set the file to `capl\EVSE_T7D09.can`. Do the same for node **EV** with `capl\EV_Scooter.can`. Leave the node layer modules empty, because the CAPL code sends every frame itself. If the nodes were not created in step 2, use **Insert Network Node** and select the database node EVSE or EV.
4. **Choose the bus mode.** Without hardware, switch to **Simulated Bus**. To use a VN interface, put two channels on one cable with 120 Ω at each end, or use a single channel in loopback.
5. **Compile.** Choose **Compile all nodes**. Both nodes should compile without errors.
6. **Run it.** Start the measurement and click into the **Write** window. Press **h** to list the keys, then **p** to plug in. Watch the **Trace** window: every signal is decoded, and VIN and ID characters show as text.
7. **Graphics (recommended).** Add `SE_DCOutputCurrent`, `EV_ReqDCCurrent`, `SE_DCOutputVoltage` and `EV_BatterySoC`, plus the environment variables `EnvEVSE_State` and `EnvEVSE_OutP`.
8. **Panel (optional).** In Panel Designer, create a new panel and drag environment variables from the Symbol Explorer onto it. CANoe picks a matching control for each:
   - a switch for `EnvEV_Plugged`;
   - a combo box for value-table variables such as `EnvEV_VINSelect` and `EnvEVSE_Fault`;
   - a display for outputs such as `EnvEVSE_State`, `EnvEVSE_ErrorCode` and `EnvEVSE_OutP`.
9. **Automated tests.** Open **Test Setup**, add a new test environment, insert a **CAPL Test Module** with `capl\T7D09_TestModule.can`, and compile. Start the measurement, then run the module. It produces a test report. Keep both simulation nodes active during the run and don't press keys while it runs.
10. **Replay a trace.** In **Offline mode**, set an `.asc` file from `traces\` as the data source and keep the DBC assigned. Online, you can use a Replay block instead. In that case deactivate the EV and EVSE nodes so their frames aren't duplicated.

## Controls

Keys work while the Write or Trace window has focus.

| Key | Action | Key | Action |
|---|---|---|---|
| `p` | plug / unplug | `a` | owner approves an unknown VIN (app, or button held ≥ 5 s) |
| `s` | rider stops charging | `x` | stop from the charger |
| `v` | VIN: paired / unknown / none (applies at the next plug-in) | `m` | 'any vehicle' mode: skip authentication |
| `e` | scooter fault: none / high battery temperature / CAN silent / wrong protocol | `f` | charger fault: none / DC OV / short-circuit test / over-temp / insulation / CAN silent |
| `b` | pack LFP ⇄ NMC (while unplugged) | `u` / `d` | mains +5 V / −5 V (power is derated below 198.7 V; the charger stops below 176 V or above 276 V) |
| `+` / `-` | start SoC ±10 % | `t` / `g` | ambient +5 / −5 °C (derated above 40 °C; stops above 60 °C) |
| `k` | battery time scale ×1, 10, 30, 60, 120 (default ×30; a full charge takes about 5 min) | `r` | clear all injected faults |

Every key sets an environment variable in `T7D09_SimControl.dbc`, so a panel or the test module can do the same.

## How a session runs

These are the default times in simulated time:

1. Plug-in at 0 s.
2. Handshake ends at 0.1 s: protocol 1, DC mode and voltage limit ≤ 120 V are checked.
3. The paired VIN is authenticated at 0.4 s.
4. The scooter latches the connector and enables charging.
5. The charger runs the 2 s short-circuit test, then sets Ready.
6. The scooter closes its contactor and requests 25 A.
7. The charger matches the battery voltage at 100 V/s and closes its relays. Charging starts at about 4 s.
8. Output is limited to min(EV request, 20 A, 900 W ÷ V). For the LFP pack that is about 16.5 A at 54–58 V.
9. In CV the requested current tapers. At 2.5 A the scooter sets StopControl.
10. The charger ramps the current down at 100 A/s, opens its relays and discharges the output. It then sets SafeToUnlatch, and the scooter unlatches.

The state codes and the Annex EE mapping are in the matrix workbook (sheet **Sequence**). Error and info codes are the SOR Protection codes (sheet **ErrorCodes**): E101, E103, E204, E207, E208, E304–E307, E401, I601 and I603. `EnvEVSE_ErrorCode` holds the number, so 304 means E304.

## What was checked here

- **DBC:** both files load in strict mode (Python cantools). A real 508H frame from the trace re-encodes to the same bytes (`0C C0 B0 04 E8 03 FF FF`). All 63,588 frames of the real trace decode without error.
- **Logic:** the Python reference model runs nine scenarios with the same states, timings and codes as the CAPL nodes. All protocol checks pass:
  - every frame on a 100 ms cycle;
  - handshake < 6 s;
  - authentication: paired VIN accepted, owner approval, 60 s timeout → B1 with I603;
  - Ready only after the ≥ 2 s short-circuit test;
  - I ≤ 20 A and P ≤ the power limit;
  - available current re-advertised at most once per 20 s;
  - CAN timeout detected in 1.0–1.03 s;
  - unlatch only when SafeToUnlatch = 1.
- **CAPL:** linted against both DBCs for signal, message and environment-variable names, declarations, declaration placement and brace balance. It has not been compiled in CANoe here, because there is no CANoe in this environment. If the first compile reports anything, send me the message text and line number.

## Corrections and deltas (details in the matrix workbook, sheet Notes)

- **Repo DBC fixes:**
  - The ID and VIN frames used byte order `@4`, which is not valid DBC.
  - 505H repeated 504H signals and gave a current the unit V.
  - 587H had the wrong signal name.
  - There were no cycle times or start values.
- **Draft issues to raise:**
  - 50BH lists the AC output current twice at bytes 4–5; it is taken here as bytes 6–7.
  - 503H and 50AH code the charging mode in opposite senses.
- **T7-D09 alignment (02-Dec-2026):**
  - SYS-CNX-008 now follows the V2 draft: a failed or late authentication reports Failed, logs I603 and returns to **B1** (SyRS CR-004).
  - Fig. 11 (Rev B), the interactive simulator and the SOR interface sheet use the V2 layout: VIN split **3 / 6 / 8** (WMI / VDS / VIS), 505H, 510H, and the authentication fields in 508H.
  - SYS-CHG-011 was corrected to 500H byte 1 bit 0 (charging enabled).
  - The simulation uses the SOR Protection codes (P-39 added for I603).
  - Worst-case bus load with the V2 frame set is 4.4 %.
