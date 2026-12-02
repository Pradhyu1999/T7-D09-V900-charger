# -*- coding: utf-8 -*-
"""Write the LECCS protocol DBC and the V900 simulation-control DBC (environment variables only)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from spec import MESSAGES, NODES

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
NS = ["NS_DESC_", "CM_", "BA_DEF_", "BA_", "VAL_", "CAT_DEF_", "CAT_", "FILTER", "BA_DEF_DEF_", "EV_DATA_", "ENVVAR_DATA_",
      "SGTYPE_", "SGTYPE_VAL_", "BA_DEF_SGTYPE_", "BA_SGTYPE_", "SIG_TYPE_REF_", "VAL_TABLE_", "SIG_GROUP_", "SIG_VALTYPE_",
      "SIGTYPE_VALTYPE_", "BO_TX_BU_", "BA_DEF_REL_", "BA_REL_", "BA_DEF_DEF_REL_", "BU_SG_REL_", "BU_EV_REL_", "BU_BO_REL_", "SG_MUL_VAL_"]

def num(v):
    if isinstance(v, float) and v.is_integer(): v = int(v)
    if isinstance(v, float): return repr(round(v, 6))
    return str(v)

def esc(s):
    assert '"' not in s and "\\" not in s, s
    return s

ASCII = {0: "NUL"}
for c in range(32, 127):
    ASCII[c] = {32: "SPACE", 34: "QUOTE", 92: "BACKSLASH"}.get(c, chr(c))

def header(nodes):
    L = ['VERSION "LECCS-V900-1.0"', "", "", "NS_ :"] + ["\t" + n for n in NS] + ["", "BS_:", "", "BU_:" + "".join(" " + n for n in nodes), "", ""]
    return L

def write_protocol(path):
    L = header(NODES.keys())
    other = {"EV": "EVSE", "EVSE": "EV"}
    for m in MESSAGES:
        L.append(f"BO_ {m['id']} {m['name']}: 8 {m['tx']}")
        for s in m["signals"]:
            L.append(f" SG_ {s['name']} : {s['start']}|{s['length']}@1+ ({num(s['factor'])},{num(s['offset'])}) "
                     f"[{num(s['min'])}|{num(s['max'])}] \"{s['unit']}\" {other[m['tx']]}")
        L.append("")
    L.append("")
    # ---- comments
    L.append('CM_ "LECCS (Light Electric Combined Charging System) DC charging communication per Draft IS 17017-31 Version 2 '
             '(Annex FF, Tables FF.2 and FF.3), classical CAN 2.0A, 500 kbit/s, 100 ms cycle, 1000 ms timeout. Point-to-point EV - EVSE link. '
             'Built for the V900 900 W DC-only EVSE; source tables: github.com/chargeforbharat/LECCS. '
             'Corrections against the repo DBC: Intel unsigned byte-wise ID and VIN characters (repo used invalid byte order @4), '
             'duplicate signals removed from 505H, 587H signal name fixed, units fixed, cycle times and start values added.";')
    for n, c in NODES.items():
        L.append(f'CM_ BU_ {n} "{esc(c)}";')
    for m in MESSAGES:
        L.append(f'CM_ BO_ {m["id"]} "{esc(m["comment"])}";')
        for s in m["signals"]:
            L.append(f'CM_ SG_ {m["id"]} {s["name"]} "{esc(s["comment"])}";')
    # ---- attribute definitions
    L += ['BA_DEF_  "BusType" STRING ;',
          'BA_DEF_  "Baudrate" INT 0 1000000;',
          'BA_DEF_  "DBName" STRING ;',
          'BA_DEF_  "Manufacturer" STRING ;',
          'BA_DEF_ BU_  "NodeLayerModules" STRING ;',
          'BA_DEF_ BO_  "GenMsgCycleTime" INT 0 65535;',
          'BA_DEF_ BO_  "GenMsgStartDelayTime" INT 0 65535;',
          'BA_DEF_ BO_  "GenMsgSendType" ENUM  "Cyclic","NotUsed","NotUsed","NotUsed","NotUsed","Cyclic","NotUsed","IfActive","NoMsgSendType","NotUsed";',
          'BA_DEF_ BO_  "VFrameFormat" ENUM  "StandardCAN","ExtendedCAN","reserved","J1939PG","reserved","reserved","reserved","reserved","reserved","reserved","reserved","reserved","reserved","reserved","StandardCAN_FD","ExtendedCAN_FD";',
          'BA_DEF_ SG_  "GenSigStartValue" INT 0 2147483647;',
          'BA_DEF_DEF_  "BusType" "CAN";',
          'BA_DEF_DEF_  "Baudrate" 500000;',
          'BA_DEF_DEF_  "DBName" "";',
          'BA_DEF_DEF_  "Manufacturer" "";',
          'BA_DEF_DEF_  "NodeLayerModules" "";',
          'BA_DEF_DEF_  "GenMsgCycleTime" 0;',
          'BA_DEF_DEF_  "GenMsgStartDelayTime" 0;',
          'BA_DEF_DEF_  "GenMsgSendType" "Cyclic";',
          'BA_DEF_DEF_  "VFrameFormat" "StandardCAN";',
          'BA_DEF_DEF_  "GenSigStartValue" 0;',
          'BA_ "BusType" "CAN";',
          'BA_ "Baudrate" 500000;',
          'BA_ "DBName" "LECCS_IS17017_31_V2";',
          'BA_ "Manufacturer" "V900 programme";']
    for m in MESSAGES:
        L.append(f'BA_ "GenMsgCycleTime" BO_ {m["id"]} {m["cycle"]};')
        L.append(f'BA_ "GenMsgStartDelayTime" BO_ {m["id"]} {m["slot"]};')
        L.append(f'BA_ "GenMsgSendType" BO_ {m["id"]} 0;')
        L.append(f'BA_ "VFrameFormat" BO_ {m["id"]} 0;')
    for m in MESSAGES:
        for s in m["signals"]:
            if s["init"]:
                L.append(f'BA_ "GenSigStartValue" SG_ {m["id"]} {s["name"]} {s["init"]};')
    # ---- value descriptions
    for m in MESSAGES:
        for s in m["signals"]:
            vals = ASCII if s["ascii"] else s["values"]
            if vals:
                L.append(f"VAL_ {m['id']} {s['name']} " + " ".join(f'{k} "{esc(v)}"' for k, v in sorted(vals.items(), reverse=True)) + " ;")
    L.append("")
    open(path, "w", newline="\r\n").write("\n".join(L) + "\n")

# ------------------------------------------------------------------ simulation controls (environment variables)
# name, type (0 int, 1 float), min, max, unit, init, comment, values
ENV = [
    ("EnvEV_Plugged", 0, 0, 1, "", 0, "Connector plugged into the scooter inlet (key P).", {0: "Unplugged", 1: "Plugged"}),
    ("EnvEV_PackType", 0, 0, 1, "", 0, "Scooter battery pack.", {0: "LFP_16S_51V2_50Ah", 1: "NMC_20S_72V_50Ah"}),
    ("EnvEV_SoCStart", 0, 0, 100, "%", 20, "State of charge at plug-in.", {}),
    ("EnvEV_VINSelect", 0, 0, 2, "", 0, "VIN the scooter sends (key V cycles).", {0: "Paired_VIN", 1: "Unknown_VIN", 2: "No_VIN"}),
    ("EnvEV_UserStop", 0, 0, 1, "", 0, "Rider stops charging from the scooter (key S).", {0: "Idle", 1: "Stop"}),
    ("EnvEV_Fault", 0, 0, 5, "", 0, "Fault injected in the scooter (key E cycles). 4 = scooter opens its battery contactor under load without a CAN stop; 5 = standard Type 7 EV that waits for CP and never starts CAN.",
     {0: "None", 1: "High_Batt_Temp", 2: "CAN_Silent", 3: "Wrong_Protocol", 4: "Contactor_Opens_Under_Load", 5: "Standard_EV_Needs_CP"}),
    ("EnvEV_TimeScale", 0, 1, 120, "x", 30, "Battery time acceleration (SoC and timers in the battery model only; CAN timing stays real).", {}),
    ("EnvEV_SoC", 1, 0, 100, "%", 0, "Present state of charge (output).", {}),
    ("EnvEV_BattVoltage", 1, 0, 150, "V", 0, "Present battery terminal voltage (output).", {}),
    ("EnvEVSE_AnyVehicle", 0, 0, 1, "", 0, "'Any vehicle' mode: skip VIN authentication (508H b3 = 0).", {0: "Paired_Only", 1: "Any_Vehicle"}),
    ("EnvEVSE_Approve", 0, 0, 1, "", 0, "Owner approval for an unknown VIN: app approval or button held >= 5 s (key A).", {0: "Idle", 1: "Approve"}),
    ("EnvEVSE_UserStop", 0, 0, 1, "", 0, "Stop from the charger button or app (key X).", {0: "Idle", 1: "Stop"}),
    ("EnvEVSE_SupplyV", 0, 170, 280, "V", 230, "Mains supply voltage. Below 198.7 V power is derated (input current held at 5.0 A); below 176 V or above 276 V the charger stops.", {}),
    ("EnvEVSE_AmbientC", 0, -10, 70, "degC", 25, "Ambient temperature. Above 40 degC available current is derated (714 W at 55 degC); above 60 degC over-temperature stop.", {}),
    ("EnvEVSE_Fault", 0, 0, 6, "", 0, "Fault injected in the charger (key F cycles). 6 = PP-R open in the cable (V_PP about 4.75 V, PP fault band).",
     {0: "None", 1: "DC_Over_Voltage", 2: "Short_Circuit_Test_Fail", 3: "Over_Temperature", 4: "Insulation_Fault", 5: "CAN_Silent", 6: "PP_R_Open"}),
    ("EnvEVSE_State", 0, 0, 15, "", 0, "Charger state (output).",
     {0: "A_Unplugged", 1: "B1_Connected", 2: "B2_Handshake", 3: "B2_Authentication", 4: "B3_Latch_And_Enable", 5: "B3_Short_Circuit_Test",
      6: "C_Precharge", 7: "C_Charging", 8: "D_Normal_Shutdown", 9: "D_Safe_To_Unlatch", 10: "E_Error_Shutdown", 11: "E_Error_Hold"}),
    ("EnvEVSE_ErrorCode", 0, 0, 9999, "", 0, "Last error / info code (output) = numeric part of the SOR Protection code: E101-E503 errors, I601-I603 info (e.g. 603 = I603 authentication failed, 304 = E304 CAN timeout, 301 = E301 PP fault band, 302 = E302 PP-loss emergency, 308 = E308 EV contactor opened under load).", {}),
    ("EnvEVSE_PP_V", 1, 0, 6, "V", 0, "PP sense voltage V(PP-PE) seen by the charger (output): < 0.30 V not connected, 0.45-0.90 V valid (0.652 V nominal), > 2.0 V or between bands fault (PP-R open 4.75 V). V900 has no CP.", {}),
    ("EnvEVSE_PPState", 0, 0, 2, "", 0, "Debounced PP classification in the charger (output, 10 ms).", {0: "Not_Connected", 1: "Valid", 2: "Fault"}),
    ("EnvEV_Contactor", 0, 0, 1, "", 0, "Scooter battery contactor (output).", {0: "Open", 1: "Closed"}),
    ("EnvEVSE_OutV", 1, 0, 150, "V", 0, "DC output voltage (output).", {}),
    ("EnvEVSE_OutI", 1, 0, 30, "A", 0, "DC output current (output).", {}),
    ("EnvEVSE_OutP", 1, 0, 1000, "W", 0, "DC output power (output).", {}),
    ("EnvEVSE_EnergyWh", 1, 0, 10000, "Wh", 0, "Energy delivered in this session (output).", {}),
]

def write_control(path):
    L = header([])                      # no nodes: the protocol DBC owns EV / EVSE (avoids duplicate nodes in CANoe)
    for i, (n, t, mn, mx, u, init, c, v) in enumerate(ENV, 1):
        L.append(f'EV_ {n}: {t} [{num(mn)}|{num(mx)}] "{u}" {num(init)} {i} DUMMY_NODE_VECTOR0 Vector__XXX;')
    L.append("")
    L.append('CM_ "V900 CANoe simulation controls and outputs (environment variables). Load together with LECCS_IS17017-31_V2_V900.dbc.";')
    for n, t, mn, mx, u, init, c, v in ENV:
        L.append(f'CM_ EV_ {n} "{esc(c)}";')
    # Vector order: all BA_DEF_, then all BA_DEF_DEF_, then all BA_ (CANoe refuses interleaved attribute sections)
    L += ['BA_DEF_  "BusType" STRING ;', 'BA_DEF_  "DBName" STRING ;',
          'BA_DEF_DEF_  "BusType" "CAN";', 'BA_DEF_DEF_  "DBName" "";',
          'BA_ "BusType" "CAN";', 'BA_ "DBName" "V900_SimControl";']
    for n, t, mn, mx, u, init, c, v in ENV:
        if v:
            L.append(f"VAL_ {n} " + " ".join(f'{k} "{esc(x)}"' for k, x in sorted(v.items(), reverse=True)) + " ;")
    L.append("")
    open(path, "w", newline="\r\n").write("\n".join(L) + "\n")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write_protocol(os.path.join(OUT, "LECCS_IS17017-31_V2_V900.dbc"))
    write_control(os.path.join(OUT, "V900_SimControl.dbc"))
    print("written to", OUT)
