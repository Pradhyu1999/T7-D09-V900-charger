# -*- coding: utf-8 -*-
"""LECCS naming for V900 (Dec 2026): message and signal names follow the LECCS repo DBC IS_17017_31_Updated.dbc
(github.com/chargeforbharat/LECCS, Firmware&Software). Bit positions, scaling, units and start values stay as in the
V2 draft tables (spec.py). Two V1 signals from the original IS_17017-31.dbc are kept at byte 1 bit 4 of 500H and 508H.

Used by make_v900_can.py (CANoe package), the simulator build and the diagram generators: apply(text) renames every
old name (word-bounded) to the LECCS name.

Notes on the repo DBC, not copied:
  - 587H signal is called evse_protocol_id_low there (same as 586H); named evse_protocol_id_high here.
  - 505H also lists rated_on_board_charger_current / _power there (copied from 504H); not in the V2 table, left out.
  - 505H battery_current has unit "V" there; "A" here.
  - ID / protocol ID / VIN signals use byte order @4- there (not valid in DBC); Intel unsigned (@1+) here.
Two names are used in two messages, as in the repo DBC: digital_communication_toggle (500H and 508H) and
control_protocol_number (501H and 509H). Always qualify them with the message (m508.digital_communication_toggle,
se_param_2::control_protocol_number); never use $digital_communication_toggle or $control_protocol_number.
"""
import re

MSG = {  # old message name -> LECCS message name
    "EV_500_Param1": "ev_param_1", "EV_501_Param2": "ev_param_2", "EV_502_Param3": "ev_param_3", "EV_503_Param4": "ev_param_4",
    "EV_504_Param5": "ev_param_5", "EV_505_Param6": "ev_param_6",
    "EV_580_ID1": "ev_id_low", "EV_581_ID2": "ev_id_high", "EV_582_ProtocolID1": "ev_protocol_id_low", "EV_583_ProtocolID2": "ev_protocol_id_high",
    "EV_588_VIN1": "ev_vin_wmi", "EV_589_VIN2": "ev_vin_vds", "EV_58A_VIN3": "ev_vin_vis",
    "EVSE_508_Param1": "se_param_1", "EVSE_509_Param2": "se_param_2", "EVSE_510_Param3": "se_param_3", "EVSE_50A_Param4": "se_param_4",
    "EVSE_50B_Param5": "se_param_5",
    "EVSE_584_ID1": "se_id_low", "EVSE_585_ID2": "se_id_high", "EVSE_586_ProtocolID1": "se_protocol_id_low", "EVSE_587_ProtocolID2": "se_protocol_id_high",
}
SIG = {  # old signal name -> LECCS signal name
    # 500H ev_param_1
    "EV_EnergyTransferSysErr": "energy_transfer_system_error", "EV_BattOvervoltage": "battery_overvoltage",
    "EV_BattUndervoltage": "battery_undervoltage", "EV_BattCurrentDeviationErr": "battery_current_deviation_error",
    "EV_HighBattTemp": "high_battery_temperature", "EV_BattVoltDeviationErr": "battery_voltage_deviation_error",
    "EV_ChargingEnabled": "ev_charging_enabled", "EV_ChargingPosition": "ev_charging_position",
    "EV_ChargingStopControl": "ev_charging_stop_control", "EV_DigitalCommToggle": "digital_communication_toggle",
    "EV_ReqDCCurrent": "requested_dc_output_current", "EV_DCVoltageTarget": "dc_output_voltage_target_parameter",
    "EV_DCVoltageLimit": "dc_output_voltage_limit_parameter",
    # 501H ev_param_2
    "EV_ControlProtocolNum": "control_protocol_number", "EV_BatterySoC": "battery_soc",
    "EV_MaxChargingTime": "maximum_charging_time", "EV_EstChargingTime": "estimated_charging_time",
    # 502H, 503H, 504H, 505H
    "EV_VoltageControlOption": "ev_voltage_control_option",
    "EV_ReqChargingMode": "requested_charging_mode", "EV_ConnectorLatchStatus": "ev_connector_latch_status",
    "EV_ChargingError": "ev_charging_error", "EV_ACVoltageError": "ac_voltage_error", "EV_OBCError": "ev_on_board_charger_error",
    "EV_ACVoltLimitMax": "ac_voltage_limit_max", "EV_ACVoltLimitMin": "ac_voltage_limit_min",
    "EV_OBCRatedCurrent": "rated_on_board_charger_current", "EV_OBCRatedPower": "rated_on_board_charger_power",
    "EV_BMSBattVoltage": "battery_voltage", "EV_BMSChargingCurrent": "battery_current",
    # 508H se_param_1
    "SE_ChargingSysError": "charging_system_error", "SE_Malfunction": "ev_supply_equipment_malfunction",
    "SE_EVIncompatibility": "ev_incompatibility", "SE_WaitForAuth": "wait_for_authentication",
    "SE_EVAuthStatus": "ev_authentication_status", "SE_StopControl": "ev_supply_equipment_stop_control",
    "SE_Status": "ev_supply_equipment_status", "SE_Ready": "ev_supply_equipment_ready",
    "SE_ChargingDisable": "evse_charging_disable", "SE_DigitalCommToggle": "digital_communication_toggle",
    "SE_ReqUnlockLatch": "request_to_unlock_latch", "SE_RatedDCVoltage": "rated_dc_output_voltage",
    "SE_AvailDCCurrent": "available_dc_output_current", "SE_ConfirmedDCVoltLimit": "confirmed_dc_output_voltage_limit",
    # 509H se_param_2, 510H se_param_3
    "SE_ControlProtocolNum": "control_protocol_number", "SE_AvailDCPower": "available_dc_output_power",
    "SE_DCOutputVoltage": "dc_output_voltage", "SE_DCOutputCurrent": "dc_output_current", "SE_RemainingChgTime": "remaining_charging_time",
    "SE_VoltageControlOption": "se_voltage_control_option",
    # 50AH se_param_4
    "SE_ACChargingCapability": "ac_charging_capability", "SE_DCChargingCapability": "dc_charging_capability",
    "SE_SafeToUnlatch": "safe_to_unlatch_connector", "SE_ChargingMode": "charging_mode",
    "SE_RectifierOverload": "rectifier_overload_alarm", "SE_DCOverCurrent": "dc_over_current", "SE_DCOverVoltage": "dc_over_voltage",
    "SE_DCUnderVoltage": "dc_under_voltage", "SE_OverTemperature": "over_temperature", "SE_CANCommFail": "can_comm_fail",
    "SE_ShortCircuitFail": "short_circuit_detected", "SE_MCBError": "mcb_error", "SE_ACInputOverCurrent": "ac_over_current",
    "SE_ACInputOverVoltage": "ac_over_voltage", "SE_ACInputUnderVoltage": "ac_under_voltage", "SE_EarthFault": "earth_fault",
    # 50BH se_param_5
    "SE_AvailACCurrent": "available_ac_output_current", "SE_ACVoltLimitMax": "ac_output_voltage_limit_max",
    "SE_ACVoltLimitMin": "ac_output_voltage_limit_min", "SE_ACOutputCurrent": "ac_output_current",
}
TEXT = {  # one text signal per ID / protocol ID / VIN frame (name, bytes used)
    0x580: ("ev_id_low", 8), 0x581: ("ev_id_high", 8), 0x582: ("ev_protocol_id_low", 8), 0x583: ("ev_protocol_id_high", 8),
    0x588: ("ev_vin_wmi", 3), 0x589: ("ev_vin_vds", 6), 0x58A: ("ev_vin_vis", 8),
    0x584: ("evse_id_low", 8), 0x585: ("evse_id_high", 8), 0x586: ("evse_protocol_id_low", 8), 0x587: ("evse_protocol_id_high", 8),
}
NEW_V1 = {0x500: "wait_request_to_delay_energy_transfer", 0x508: "waiting_state_before_charging_start"}   # byte 1 bit 4
VALUES = {  # value names taken from the repo DBC where it defines them differently
    "digital_communication_toggle": {0: "Normal_Conduction_During_Commn", 1: "Request_to_Stop_Commn"},
    "ev_voltage_control_option": {0: "NO_Voltage_Control", 1: "Voltage_Control_Enabled"},
}
DUPLICATES = {"digital_communication_toggle", "control_protocol_number"}
ALL = {**MSG, **SIG}
_RX = re.compile(r"\b(" + "|".join(sorted(map(re.escape, ALL), key=len, reverse=True)) + r")\b")


def apply(text):
    """Rename every old message / signal name in text to the LECCS name."""
    return _RX.sub(lambda m: ALL[m.group(1)], text)


def leftovers(text):
    """Old-style names still present (for checks)."""
    return sorted(set(re.findall(r"\b(?:SE|EV)_[A-Z][A-Za-z0-9]+\b|\bEVSE?_5[0-9A-F]{2}_\w+", text)))
