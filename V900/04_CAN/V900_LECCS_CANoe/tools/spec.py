# -*- coding: utf-8 -*-
"""Single source of truth for the LECCS (IS 17017-31 V2 draft, Annex FF) CAN database used for V900.

Layout follows Draft IS 17017-31 Version 2 (Jul-30 draft, Tables FF.2 / FF.3) as published in
github.com/chargeforbharat/LECCS (Standards_links/Standard V2 Drafts), message and signal names as in the repo's IS_17017_31_Updated.dbc (Dec 2026), cross-checked against the repo's
IS_17017_31_Updated.dbc and the V2 happy-flow CAN trace (PCAN-View, 12-06-2026).
All multi-byte values are little-endian (lower 8 bits first) = Intel byte order, unsigned.
"""

NA16 = 65535  # 0xFFFF = "not available / not yet set" (initial value in Tables FF.2/FF.3)

FLAG_ERR = {0: "Error_Free", 1: "Error"}

def sig(name, start, length, factor=1, offset=0, mn=0, mx=None, unit="", init=0, comment="", values=None, ascii_=False):
    if mx is None:
        mx = ((1 << length) - 1) * factor + offset
    return dict(name=name, start=start, length=length, factor=factor, offset=offset, min=mn, max=mx, unit=unit,
                init=init, comment=comment, values=values or {}, ascii=ascii_)

def flag(name, bit, comment, values=None, init=0):
    return sig(name, bit, 1, comment=comment, values=values or FLAG_ERR, init=init)

def u16(name, start, factor, unit, mx_valid, comment, na=True, init=NA16):
    """16-bit unsigned value; 0xFFFF reserved as 'not available' (Tables FF.2/FF.3 initial value 6553.5 / 65535)."""
    vals = {NA16: "Not_Available"} if na else {}
    return sig(name, start, 16, factor=factor, mn=0, mx=round(NA16 * factor, 4), unit=unit, init=init,
               comment=(f"{comment} Valid range 0..{mx_valid} {unit}" + ("; 0xFFFF = not available." if na else ".")).strip(), values=vals)

def text(name, n, what):
    """One text signal per frame (LECCS repo DBC layout): n ASCII characters in bytes 0..n-1, byte 0 = first character, Intel unsigned."""
    return sig(name, 0, 8 * n, mn=0, mx=(1 << (8 * n)) - 1, init=0,
               comment=f"{what}. ASCII text in bytes 0-{n - 1}, byte 0 = first character (read the bytes; the integer value has no meaning). 0x00 = unused.")

def chars(prefix, first, n, what):
    """n ASCII characters in bytes 0..n-1 of the frame, numbered from 'first'."""
    return [sig(f"{prefix}{first + k:02d}", 8 * k, 8, mn=0, mx=255, init=0, ascii_=True,
                comment=f"{what}, character {first + k} (ASCII; 0x00 = unused).") for k in range(n)]

# ------------------------------------------------------------------------------------------- EV -> EVSE (Table FF.2)
EV_MSGS = [
    dict(id=0x500, name="ev_param_1", tx="EV", cycle=100, slot=0,
         comment="EV status flags and charging request (Table FF.2, CAN-ID 500H). Data frame 1 of the EV cycle.",
         signals=[
            flag("energy_transfer_system_error", 0, "Energy transfer system error: malfunction caused by EV or EVSE and detected by EV."),
            flag("battery_overvoltage", 1, "Battery voltage exceeds the maximum limit specified by the EV."),
            flag("battery_undervoltage", 2, "Battery voltage is below the lower limit specified by the EV."),
            flag("battery_current_deviation_error", 3, "DC output current deviates from the EV requested current."),
            flag("high_battery_temperature", 4, "EV battery temperature exceeds the maximum limit."),
            flag("battery_voltage_deviation_error", 5, "EV battery voltage deviates from the DC output voltage measured by the EVSE."),
            flag("ev_charging_enabled", 8, "Charge permission status of the EV. 1 lets the EVSE start the short-circuit test (EE.3.3a).",
                 {0: "Disabled", 1: "Enabled"}),
            flag("ev_charging_position", 10, "EV position for charging.", {0: "Appropriate_Position", 1: "Inappropriate_Position"}),
            flag("ev_charging_stop_control", 11, "Transition of the EV to the stop process of energy transfer.",
                 {0: "Before_Transition", 1: "After_Transition"}),
            sig("wait_request_to_delay_energy_transfer", 12, 1, mx=1,
                comment="V1 signal kept from the original LECCS DBC IS_17017-31.dbc (byte 1 bit 4); not in the V2 draft Table FF.2 or IS_17017_31_Updated.dbc. Not used by the V900 model (always 0)."),
            flag("digital_communication_toggle", 13, "Set to 1 to indicate that communication is to be stopped.",
                 {0: "Normal_Conduction_During_Commn", 1: "Request_to_Stop_Commn"}),
            u16("requested_dc_output_current", 16, 0.1, "A", 120, "DC current requested by the EV during charging.", na=False, init=0),
            u16("dc_output_voltage_target_parameter", 32, 0.1, "V", 120, "Targeted charging voltage at the vehicle inlet terminals."),
            u16("dc_output_voltage_limit_parameter", 48, 0.1, "V", 120, "Maximum voltage at the vehicle inlet terminals at which the EVSE stops charging to protect the battery."),
         ]),
    dict(id=0x501, name="ev_param_2", tx="EV", cycle=100, slot=8,
         comment="EV protocol number, state of charge and charging times (Table FF.2, CAN-ID 501H). Data frame 2 of the EV cycle.",
         signals=[
            sig("control_protocol_number", 0, 8, mx=255, init=1, values={1: "Version_2", 255: "Not_Available"},
                comment="Software version number of the control protocol the EV deals with. 1 = version 2. Checked by the EVSE in the handshake (EE.3.2)."),
            sig("battery_soc", 8, 8, mx=255, unit="%", init=255, values={255: "Not_Available"},
                comment="Battery state of charge. Valid 0..100 %; 0xFF = not available."),
            u16("maximum_charging_time", 16, 1, "min", 65534, "Maximum charging time permitted by the EV."),
            u16("estimated_charging_time", 32, 1, "min", 65534, "Estimated remaining time before the end of charging, calculated by the EV."),
         ]),
    dict(id=0x502, name="ev_param_3", tx="EV", cycle=100, slot=16,
         comment="EV voltage control option (Table FF.2, CAN-ID 502H).",
         signals=[flag("ev_voltage_control_option", 0, "EV requires the EVSE to hold the DC output voltage at the DC output voltage target parameter.",
                       {0: "NO_Voltage_Control", 1: "Voltage_Control_Enabled"})]),
    dict(id=0x503, name="ev_param_4", tx="EV", cycle=100, slot=24,
         comment="EV requested charging mode, latch status and EV errors (Table FF.2, CAN-ID 503H). Data frame 3 of the EV cycle.",
         signals=[
            flag("requested_charging_mode", 0, "Charging mode requested by the EV. Note: opposite coding to 50AH charging_mode.",
                 {0: "AC_Charging", 1: "DC_Charging"}, init=1),
            flag("ev_connector_latch_status", 1, "Electromagnetic latching status of the vehicle connector.", {0: "Unlatched", 1: "Latched"}),
            flag("ev_charging_error", 2, "Generic EV fault preventing charging."),
            flag("ac_voltage_error", 3, "Error in the AC voltage from the EVSE (AC mode)."),
            flag("ev_on_board_charger_error", 4, "Error caused by the EV on-board charger (AC mode)."),
         ]),
    dict(id=0x504, name="ev_param_5", tx="EV", cycle=100, slot=32,
         comment="EV on-board charger limits (Table FF.2, CAN-ID 504H). Only for EVs with AC charging capability; a DC-only EVSE such as the V900 ignores it.",
         signals=[
            u16("ac_voltage_limit_max", 0, 0.1, "V", 500, "Maximum rated voltage the on-board charger can operate at."),
            u16("ac_voltage_limit_min", 16, 0.1, "V", 500, "Minimum rated voltage the on-board charger can operate at."),
            u16("rated_on_board_charger_current", 32, 0.1, "A", 32, "Maximum rated current the on-board charger can operate at."),
            sig("rated_on_board_charger_power", 48, 8, factor=0.1, mx=25.5, unit="kW", init=255, values={255: "Not_Available"},
                comment="Maximum rated power of the on-board charger. Valid 0..18 kW; 0xFF = not available."),
         ]),
    dict(id=0x505, name="ev_param_6", tx="EV", cycle=100, slot=32,
         comment="BMS battery voltage and charging current (Table FF.2, CAN-ID 505H). DC charging only; data frame 5 of the EV cycle.",
         signals=[
            u16("battery_voltage", 0, 0.1, "V", 500, "Battery voltage measured by the EV BMS."),
            u16("battery_current", 16, 0.1, "A", 120, "Charging current measured by the EV BMS.", na=False, init=0),
         ]),
    dict(id=0x580, name="ev_id_low", tx="EV", cycle=100, slot=40,
         comment="EV identification, low part: serial number per ISO 3297:2017, ASCII characters 1-8.",
         signals=[text("ev_id_low", 8, "EV identification, characters 1-8")]),
    dict(id=0x581, name="ev_id_high", tx="EV", cycle=100, slot=48,
         comment="EV identification, high part: ASCII characters 9-16.", signals=[text("ev_id_high", 8, "EV identification, characters 9-16")]),
    dict(id=0x582, name="ev_protocol_id_low", tx="EV", cycle=100, slot=56,
         comment="EV protocol identifier, part 1: ASCII characters 1-8.", signals=[text("ev_protocol_id_low", 8, "EV protocol identifier, characters 1-8")]),
    dict(id=0x583, name="ev_protocol_id_high", tx="EV", cycle=100, slot=64,
         comment="EV protocol identifier, part 2: ASCII characters 9-16.", signals=[text("ev_protocol_id_high", 8, "EV protocol identifier, characters 9-16")]),
    dict(id=0x588, name="ev_vin_wmi", tx="EV", cycle=100, slot=72,
         comment="EV vehicle identifier (VIN) part 1 = WMI, ASCII characters 1-3 in bytes 0-2; bytes 3-7 = 0x00. "
                 "Used by the EVSE for authentication (EE.3.2). Sent until authentication is complete.",
         signals=[text("ev_vin_wmi", 3, "VIN (WMI), characters 1-3")]),
    dict(id=0x589, name="ev_vin_vds", tx="EV", cycle=100, slot=80,
         comment="EV vehicle identifier (VIN) part 2 = VDS, ASCII characters 4-9 in bytes 0-5; bytes 6-7 = 0x00.",
         signals=[text("ev_vin_vds", 6, "VIN (VDS), characters 4-9")]),
    dict(id=0x58A, name="ev_vin_vis", tx="EV", cycle=100, slot=88,
         comment="EV vehicle identifier (VIN) part 3 = VIS, ASCII characters 10-17 in bytes 0-7.",
         signals=[text("ev_vin_vis", 8, "VIN (VIS), characters 10-17")]),
]

# ------------------------------------------------------------------------------------------- EVSE -> EV (Table FF.3)
EVSE_MSGS = [
    dict(id=0x508, name="se_param_1", tx="EVSE", cycle=100, slot=4,
         comment="EVSE status flags, authentication and output limits (Table FF.3, CAN-ID 508H). Data frame 1 of the EVSE cycle.",
         signals=[
            flag("charging_system_error", 0, "Charging system error: malfunction caused by EV or EVSE, detected by the EVSE."),
            flag("ev_supply_equipment_malfunction", 1, "Malfunction caused by the EV supply equipment."),
            flag("ev_incompatibility", 2, "Compatibility of the EV (including battery) with the EVSE DC output voltage. Initial value 1 until the handshake checks pass.",
                 {0: "Compatible", 1: "Incompatible"}, init=1),
            flag("wait_for_authentication", 3, "EVSE requires EV authentication (by VIN in 588H-58AH) before charging.", {0: "Skip_Auth", 1: "Wait_For_Auth"}),
            sig("ev_authentication_status", 4, 3, mx=7, init=0, values={0: "Pending", 1: "Failed", 2: "Success", 3: "In_Progress"},
                comment="EV authentication status. On Failed, or no result within 60 s, EV and EVSE go to B1 (EE.3.2)."),
            flag("ev_supply_equipment_stop_control", 8, "EVSE proceeds with the shutdown process.", {0: "Operating", 1: "Shutdown_Or_Stop"}),
            flag("ev_supply_equipment_status", 9, "Energy transfer status of the EVSE.", {0: "Standby", 1: "Charging"}),
            flag("ev_supply_equipment_ready", 11, "EVSE is ready for charging (not waiting). Not set before the end of the short-circuit test (EE.3.1).",
                 {0: "Not_Ready", 1: "Ready"}),
            sig("waiting_state_before_charging_start", 12, 1, mx=1,
                comment="V1 signal kept from the original LECCS DBC IS_17017-31.dbc (byte 1 bit 4); not in the V2 draft Table FF.3 or IS_17017_31_Updated.dbc. The V2 happy-flow PCAN trace (12-06-2026) shows a charger setting it in standby. Not used by the V900 model (always 0)."),
            flag("evse_charging_disable", 13, "Charge permission status of the EVSE.", {0: "Enabled", 1: "Disabled"}),
            flag("digital_communication_toggle", 14, "Set to 1 to indicate that communication is to be stopped.",
                 {0: "Normal_Conduction_During_Commn", 1: "Request_to_Stop_Commn"}),
            flag("request_to_unlock_latch", 15, "Request to the EV to unlock the charging handle latch.", {0: "No_Request", 1: "Unlock_Handle"}),
            u16("rated_dc_output_voltage", 16, 0.1, "V", 120, "Rated DC output voltage at the vehicle connector terminals. V900: 120.0 V."),
            u16("available_dc_output_current", 32, 0.1, "A", 100, "Available DC output current. V900: 20.0 A (reduced when derating). Changed at most once every 20 s during transfer (EE.5)."),
            u16("confirmed_dc_output_voltage_limit", 48, 0.1, "V", 120, "Threshold voltage at which the EVSE stops charging to protect the EV battery (confirmed EV limit)."),
         ]),
    dict(id=0x509, name="se_param_2", tx="EVSE", cycle=100, slot=12,
         comment="EVSE protocol number, available power and present output (Table FF.3, CAN-ID 509H). Data frame 2 of the EVSE cycle.",
         signals=[
            sig("control_protocol_number", 0, 8, mx=255, init=1, values={1: "Version_2", 255: "Not_Available"},
                comment="Software version number of the control protocol the EVSE deals with. 1 = version 2."),
            sig("available_dc_output_power", 8, 8, factor=50, mx=12750, unit="W", init=255, values={255: "Not_Available"},
                comment="Rated DC output power of the EVSE, 50 W per bit. V900: 18 = 900 W. 0xFF = not available."),
            u16("dc_output_voltage", 16, 0.1, "V", 250, "DC output voltage measured by the EVSE.", na=False, init=0),
            u16("dc_output_current", 32, 0.1, "A", 150, "DC output current measured by the EVSE.", na=False, init=0),
            u16("remaining_charging_time", 48, 1, "min", 65534, "Remaining time before the end of charging."),
         ]),
    dict(id=0x510, name="se_param_3", tx="EVSE", cycle=100, slot=20,
         comment="EVSE voltage control option (Table FF.3, CAN-ID 510H). Note: flag is in bit 1 of byte 0.",
         signals=[flag("se_voltage_control_option", 1, "EVSE holds the DC output voltage at the EV DC output voltage target parameter.",
                       {0: "No_Voltage_Control", 1: "Voltage_Control_Enabled"})]),
    dict(id=0x50A, name="se_param_4", tx="EVSE", cycle=100, slot=28,
         comment="EVSE capability, unlatch permission and fault flags (Table FF.3, CAN-ID 50AH). Data frame 3 of the EVSE cycle.",
         signals=[
            flag("ac_charging_capability", 0, "AC charging mode supported. V900: 0.", {0: "Unsupported", 1: "Supported"}),
            flag("dc_charging_capability", 1, "DC charging mode supported. V900: 1.", {0: "Unsupported", 1: "Supported"}),
            flag("safe_to_unlatch_connector", 2, "Safe to unlatch the connector on the EV (output voltage below the safe level).", {0: "Keep_Latched", 1: "Safe_To_Unlatch"}),
            flag("charging_mode", 3, "Active charging mode. Note: opposite coding to 503H requested_charging_mode.", {0: "DC_Charging", 1: "AC_Charging"}),
            flag("rectifier_overload_alarm", 8, "DC charging error: rectifier overload alarm."),
            flag("dc_over_current", 9, "DC charging error: over-current."),
            flag("dc_over_voltage", 10, "DC charging error: over-voltage."),
            flag("dc_under_voltage", 11, "DC charging error: under-voltage."),
            flag("over_temperature", 12, "DC charging error: over-temperature."),
            flag("can_comm_fail", 13, "DC charging error: CAN communication failure."),
            flag("short_circuit_detected", 14, "DC charging error: short-circuit test failure on the output."),
            flag("mcb_error", 16, "AC charging error: MCB error."),
            flag("ac_over_current", 17, "AC charging error: input over-current."),
            flag("ac_over_voltage", 18, "AC charging error: input over-voltage."),
            flag("ac_under_voltage", 19, "AC charging error: input under-voltage."),
            flag("earth_fault", 20, "AC charging error: earth fault."),
         ]),
    dict(id=0x50B, name="se_param_5", tx="EVSE", cycle=100, slot=36,
         comment="EVSE AC output limits (Table FF.3, CAN-ID 50BH). AC charging only; never sent by the DC-only V900. "
                 "The draft table lists AC output current at bytes 4-5 a second time; taken here as bytes 6-7, as in the repo DBC.",
         signals=[
            u16("available_ac_output_current", 0, 0.1, "A", 32, "Maximum AC output current of the EVSE."),
            u16("ac_output_voltage_limit_max", 16, 0.1, "V", 500, "Maximum rated voltage the EVSE can operate at."),
            u16("ac_output_voltage_limit_min", 32, 0.1, "V", 500, "Minimum rated voltage the EVSE can operate at."),
            u16("ac_output_current", 48, 0.1, "A", 100, "AC output current of the EVSE."),
         ]),
    dict(id=0x584, name="se_id_low", tx="EVSE", cycle=1000, slot=44,
         comment="EVSE identification, low part: serial number per ISO 3297:2017, ASCII characters 1-8.",
         signals=[text("evse_id_low", 8, "EVSE identification, characters 1-8")]),
    dict(id=0x585, name="se_id_high", tx="EVSE", cycle=1000, slot=52,
         comment="EVSE identification, high part: ASCII characters 9-16.", signals=[text("evse_id_high", 8, "EVSE identification, characters 9-16")]),
    dict(id=0x586, name="se_protocol_id_low", tx="EVSE", cycle=1000, slot=60,
         comment="EVSE protocol identifier, part 1: ASCII characters 1-8.", signals=[text("evse_protocol_id_low", 8, "EVSE protocol identifier, characters 1-8")]),
    dict(id=0x587, name="se_protocol_id_high", tx="EVSE", cycle=1000, slot=68,
         comment="EVSE protocol identifier, part 2: ASCII characters 9-16.", signals=[text("evse_protocol_id_high", 8, "EVSE protocol identifier, characters 9-16")]),
]

MESSAGES = EV_MSGS + EVSE_MSGS
NODES = {"EV": "Light electric vehicle (scooter) with Type 7 DC inlet. Sends 500H-505H, 580H-583H, 588H-58AH.",
         "EVSE": "Off-board charger (V900, 900 W DC-only). Sends 508H, 509H, 510H, 50AH, 584H-587H. 50BH is AC-only and not sent by V900."}
