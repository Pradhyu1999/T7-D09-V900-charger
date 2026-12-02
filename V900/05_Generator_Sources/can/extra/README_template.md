# V900 LECCS V2 – DBC and CANoe simulation (PP-only, no control pilot)

This package is the CANoe simulation for the **V900**. The V900 is the T7-D09 900 W DC-only charger built **without a control pilot (CP)**. It detects the scooter only through the proximity pilot (PP) and CAN. This is deviation D-01 from IS 17017-31; the change impact analysis is V900-CIA-001.

- **Protocol basis:** unchanged. Draft IS 17017-31 Version 2 (Jul-30 draft), Annex EE (DC sequence) and Annex FF (CAN), from github.com/chargeforbharat/LECCS.
- **CAN database:** the frames and signals are identical to the T7-D09 DBC (22 frames, 150 signals; checked with cantools). CP is not a CAN signal, so nothing on the bus changes.
- **What changes:** how the charger detects, permits and stops. The simulation control DBC also changes.

## What is different from the T7-D09 package

| Item | T7-D09 | V900 |
|---|---|---|
| Vehicle detection | CP falls to the Wait band; PP | PP sense: V_PP ≈ 0.652 V (valid 0.45–0.90 V), or the first EV frame |
| Permission to energise | CP Permission band + 500H enable | PP valid + 503H latch + 500H enable (digital only) |
| PP / CP fault before energising | CP Error band → E301 | PP fault band (> 2.0 V, e.g. PP-R open, or between bands) → **E301** |
| Unplug under load | CP / PP lost → stop | PP leaves the valid window → 20 ms hardware filter → relays open (**E302**), ≤ 30 ms in total |
| Scooter opens its contactor under load | (CP S2 would stop the charger) | Current-collapse detector: I < 10 % of the regulated value for 5 ms → relays open (**E308**) |
| Standard Type 7 EV that needs CP | Charges | Waits for CP and never starts CAN → handshake timeout **E305**, never energised |
| `EnvEVSE_CP_V` | CP voltage | Removed. New outputs `EnvEVSE_PP_V`, `EnvEVSE_PPState`, `EnvEV_Contactor` |
| Charger fault 6 | – | PP-R open in the cable (V_PP ≈ 4.75 V) |
| Scooter faults 4 / 5 | – | 4 = contactor opens under load without a CAN stop; 5 = standard EV that needs CP |
| Test module | TC-01 … TC-12 | TC-01 … TC-16 (TC-12 changed; TC-13 to TC-16 new) |

The sources are generated from the T7-D09 package by `tools/make_v900_can.py`. Every change is a numbered text patch, so the two packages cannot drift apart unnoticed.

## Contents

| Folder / file | What it is |
|---|---|
| `dbc/LECCS_IS17017-31_V2_V900.dbc` | Protocol database. Frames and signals are the same as the T7-D09 DBC; only names and comments say V900. |
| `dbc/V900_SimControl.dbc` | Simulation controls and outputs as environment variables (no frames), including the PP sense outputs. |
| `capl/EVSE_V900.can` | Charger node: PP sense and classification, PP-loss and current-collapse emergencies through a modelled hardware path, Annex EE state machine, VIN authentication, short-circuit test, 900 W / 20 A power stage with derating. |
| `capl/EV_Scooter_V900.can` | Scooter node. It starts CAN on its own PP detection. Pack model, BMS CC/CV, latch and contactor sequence. Fault 4 opens the contactor under load; fault 5 is a standard EV that waits for CP. |
| `capl/V900_TestModule.can` | Automated test module, TC-01 to TC-16, linked to DVP tests and SYS requirements. It takes about 5 minutes. |
| `traces/V900_S1…S12_*.asc` | {N_SCEN} reference scenarios produced from the same logic. |
| `traces/LECCS_V2_HappyFlow_Reference_PCAN.asc` | The real V2 session from the repo, for comparison. |
| `docs/V900_LECCS_V2_CAN_Matrix_SE-CAN-V900-001_RevA.xlsx` | Communication matrix: bus, messages, signals, sequence, error codes (E301 / E302 / E308 for V900), notes and test map. |
| `docs/V900_Emergency_Stops_S9_S11.png` | The two new emergency stops at 4 ms resolution. |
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
7. **Graphics (recommended).** Add `SE_DCOutputCurrent`, `EV_ReqDCCurrent`, `EnvEVSE_PP_V`, `EnvEVSE_PPState`, `EnvEVSE_State` and `EnvEV_Contactor`. Use a separate graphics window for `EnvEVSE_PP_V`, because it has a different scale.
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

Try these in order: **p** (normal session), then **e** ×4 during charging (contactor opens → E308), then **r**, **p**, **p** and **p** again during charging to unplug (E302). For the PP-R fault, press **f** ×6 before plugging in (E301).

## PP sense in the model

| Quantity | Value | Source |
|---|---|---|
| V_PP plugged | 0.652 V (worst case 0.587–0.721 V) | SOR Calcs I: scooter 5 V via 1 kΩ into PP-R 150 Ω ∥ 1 MΩ |
| Not connected / valid / fault | < 0.30 V / 0.45–0.90 V / > 2.0 V or between bands | SYS-CHG-022 |
| Classification debounce | 10 ms | SYS-CHG-022 |
| PP-loss hardware filter | 20 ms, relays open ≤ 30 ms | SSR-CTL-002, SYS-CHG-007 |
| DC pins part after PP on withdrawal | 30 ms (PP is the first-break contact) | modelling assumption |
| Current collapse | I < 10 % of the regulated current for 5 ms, command > 2 A | SYS-PRT-018 |
| End of session | PP not connected for 100 ms and no EV frame for 200 ms → state A | V900 state machine |

## What was checked here

- **DBC:** the protocol DBC loads in strict mode. Its frames and signals compare equal to the T7-D09 DBC field by field (ID, length, cycle, senders, start bit, length, byte order, sign, scale, offset, range, unit, value table).
- **Logic:** the reference model runs {N_SCEN} scenarios with {N_CHECKS} checks; **{N_FAIL} failed**. The T7-D09 checks still pass, and these were added:
  - relays never close without PP valid;
  - unplug under load: E302 and 0 A at +20 ms (limit 30 ms);
  - PP-R open: E301 at 12 ms, the scooter stays silent, no energy;
  - contactor opens under load: E308 at +8 ms (limit 30 ms);
  - standard EV that needs CP: E305 6.00 s after B1, never energised.
- **CAPL:** linted against both DBCs: names, declarations and braces, 0 issues. It has not been compiled in CANoe, because there is no CANoe here. If the first compile reports anything, send the message text and line number.

## Limits of the model

- The PP voltage is set from the plug state and the PP-R fault. It does not model noise or tolerance spread. Noise immunity (risk R-13) has to be proven on hardware at DV-CTL-01.
- A standard Type 7 EV may behave differently from fault 5. For example, it might start CAN and then report a CP error (E307). Both outcomes leave the EV unenergised. The test checks the E305 case defined in SYS-SAF-009.
