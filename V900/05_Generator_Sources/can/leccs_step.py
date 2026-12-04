# -*- coding: utf-8 -*-
"""LECCS names step of the V900 CANoe package build (Dec 2026), used by make_v900_can.build().
Message and signal names follow the LECCS repo DBC IS_17017_31_Updated.dbc (see leccs_names.py). Structural edits come
first (written with the old names), then every old name is renamed."""
import leccs_names as LN

L = {}  # destination file -> list of (old, new)
def lpatch(f, old, new): L.setdefault(f, []).append((old, new))

# ---- spec.py: one text signal per ID / protocol ID / VIN frame
for (pfx, first, n, what), fid in [(("EV_ID_C", 1, 8, "EV identification"), 0x580), (("EV_ID_C", 9, 8, "EV identification"), 0x581),
                                   (("EV_ProtID_C", 1, 8, "EV protocol identifier"), 0x582), (("EV_ProtID_C", 9, 8, "EV protocol identifier"), 0x583),
                                   (("EV_VIN_C", 1, 3, "VIN (WMI)"), 0x588), (("EV_VIN_C", 4, 6, "VIN (VDS)"), 0x589), (("EV_VIN_C", 10, 8, "VIN (VIS)"), 0x58A),
                                   (("SE_ID_C", 1, 8, "EVSE identification"), 0x584), (("SE_ID_C", 9, 8, "EVSE identification"), 0x585),
                                   (("SE_ProtID_C", 1, 8, "EVSE protocol identifier"), 0x586), (("SE_ProtID_C", 9, 8, "EVSE protocol identifier"), 0x587)]:
    nm, nb = LN.TEXT[fid]
    lpatch("tools/spec.py", f'signals=chars("{pfx}", {first}, {n}, "{what}")',
           f'signals=[text("{nm}", {nb}, "{what}, characters {first}-{first + n - 1}")]')
lpatch("tools/spec.py", 'def chars(prefix, first, n, what):',
       'def text(name, n, what):\n'
       '    """One text signal per frame (LECCS repo DBC layout): n ASCII characters in bytes 0..n-1, byte 0 = first character, Intel unsigned."""\n'
       '    return sig(name, 0, 8 * n, mn=0, mx=(1 << (8 * n)) - 1, init=0,\n'
       '               comment=f"{what}. ASCII text in bytes 0-{n - 1}, byte 0 = first character (read the bytes; the integer value has no meaning). 0x00 = unused.")\n'
       '\n'
       'def chars(prefix, first, n, what):')
lpatch("tools/spec.py", "cross-checked against the repo's",
       "message and signal names as in the repo's IS_17017_31_Updated.dbc (Dec 2026), cross-checked against the repo's")
lpatch("tools/spec.py", "Note: opposite coding to EVSE_50A SE_ChargingMode.", "Note: opposite coding to 50AH SE_ChargingMode.")
lpatch("tools/spec.py", "Note: opposite coding to EV_503 EV_ReqChargingMode.", "Note: opposite coding to 503H EV_ReqChargingMode.")
# ---- spec.py: V1 signals at byte 1 bit 4
lpatch("tools/spec.py", '                 {0: "Before_Transition", 1: "After_Transition"}),',
       '                 {0: "Before_Transition", 1: "After_Transition"}),\n'
       '            sig("wait_request_to_delay_energy_transfer", 12, 1, mx=1,\n'
       '                comment="V1 signal kept from the original LECCS DBC IS_17017-31.dbc (byte 1 bit 4); not in the V2 draft Table FF.2 or '
       'IS_17017_31_Updated.dbc. Not used by the V900 model (always 0)."),')
lpatch("tools/spec.py", '                 {0: "Not_Ready", 1: "Ready"}),',
       '                 {0: "Not_Ready", 1: "Ready"}),\n'
       '            sig("waiting_state_before_charging_start", 12, 1, mx=1,\n'
       '                comment="V1 signal kept from the original LECCS DBC IS_17017-31.dbc (byte 1 bit 4); not in the V2 draft Table FF.3 or '
       'IS_17017_31_Updated.dbc. The V2 happy-flow PCAN trace (12-06-2026) shows a charger setting it in standby. Not used by the V900 model (always 0)."),')
# ---- spec.py: value names as in the repo DBC
for old, bit in (("EV_DigitalCommToggle", 13), ("SE_DigitalCommToggle", 14)):
    lpatch("tools/spec.py",
           f'            flag("{old}", {bit}, "Set to 1 to indicate that communication is to be stopped.",\n'
           '                 {0: "Normal_Communication", 1: "Request_Stop_Communication"}),',
           f'            flag("{old}", {bit}, "Set to 1 to indicate that communication is to be stopped.",\n'
           '                 {0: "Normal_Conduction_During_Commn", 1: "Request_to_Stop_Commn"}),')
lpatch("tools/spec.py", '{0: "No_Voltage_Control", 1: "Voltage_Control_Enabled"})]),\n    dict(id=0x503',
       '{0: "NO_Voltage_Control", 1: "Voltage_Control_Enabled"})]),\n    dict(id=0x503')
# ---- gen_dbc.py: version and database comment
lpatch("tools/gen_dbc.py", 'VERSION "LECCS-V900-1.0"', 'VERSION "LECCS-V900-1.1"')
lpatch("tools/gen_dbc.py", "'Corrections against the repo DBC: Intel unsigned byte-wise ID and VIN characters (repo used invalid byte order @4), '",
       "'Message and signal names as in the repo DBC IS_17017_31_Updated.dbc; two V1 signals of IS_17017-31.dbc kept at byte 1 bit 4 of 500H and 508H. '\n"
       "             'digital_communication_toggle (500H, 508H) and control_protocol_number (501H, 509H) exist in two messages: always qualify them with the message. '\n"
       "             'Corrections against the repo DBC: ID, protocol ID and VIN text signals Intel unsigned (repo used invalid byte order @4-), '")
# ---- refmodel.py: text frames as one signal
lpatch("tools/refmodel.py", 'def chars(s, first, n):',
       'def text_sig(msg, s, first, n):\n'
       '    """ID / protocol ID / VIN frame: one text signal (LECCS repo DBC layout), byte 0 = first character."""\n'
       '    b = bytes((ord(s[first - 1 + k]) if first - 1 + k < len(s) else 0) for k in range(n))\n'
       '    return {db.get_message_by_name(msg).signals[0].name: int.from_bytes(b, "little")}\n'
       '\n'
       'def chars(s, first, n):')
lpatch("tools/refmodel.py", '            pre = "SE_ID_C" if "ID" in name and "Protocol" not in name else "SE_ProtID_C"\n'
                            '            self.bus.send(t, name, {pre + k2: v for k2, v in chars(s, first, 8).items()}, self)',
       '            self.bus.send(t, name, text_sig(name, s, first, 8), self)')
lpatch("tools/refmodel.py", '            self.bus.send(t, name, {pre + k2: v for k2, v in chars(s, first, 8).items()}, self)',
       '            self.bus.send(t, name, text_sig(name, s, first, 8), self)')
lpatch("tools/refmodel.py", '            self.bus.send(t, name, {"EV_VIN_C" + k2: v for k2, v in chars(self.vin, first, n).items()}, self)',
       '            self.bus.send(t, name, text_sig(name, self.vin, first, n), self)')
# ---- capl_lint.py: $name must be unique in the DBC
lpatch("tools/capl_lint.py", '    for s in re.findall(r"\\$(\\w+)", code_ns):\n        if s not in allsig: err(f"${s} not a signal")',
       '    dup = {s for s in allsig if sum(s in v for v in sigs.values()) > 1}\n'
       '    for s in re.findall(r"\\$(\\w+)", code_ns):\n        if s not in allsig: err(f"${s} not a signal")\n'
       '        elif s in dup: err(f"${s} is in more than one message: qualify it with the message")')

# ---- the V1 signals are sent as 0 by both models
lpatch("tools/refmodel.py", "SE_Status=self.status, SE_Ready=self.ready,", "SE_Status=self.status, SE_Ready=self.ready, waiting_state_before_charging_start=0,")
lpatch("tools/refmodel.py", "EV_ChargingPosition=0, EV_ChargingStopControl=self.stopCtl,",
       "EV_ChargingPosition=0, EV_ChargingStopControl=self.stopCtl, wait_request_to_delay_energy_transfer=0,")
lpatch("pkg/capl/EVSE_V900.can", "m508.SE_Ready = gReady;", "m508.SE_Ready = gReady;  m508.waiting_state_before_charging_start = 0;")
lpatch("pkg/capl/EV_Scooter_V900.can", "    m500.EV_DigitalCommToggle = gToggle;",
       "    m500.EV_DigitalCommToggle = gToggle;  m500.wait_request_to_delay_energy_transfer = 0;")

lpatch("tools/refmodel.py",
       '            name, s, first, pre = {10: ("EV_580_ID1", p["evId"], 1, "EV_ID_C"), 12: ("EV_581_ID2", p["evId"], 9, "EV_ID_C"),\n'
       '                                   14: ("EV_582_ProtocolID1", EV_PROT, 1, "EV_ProtID_C"), 16: ("EV_583_ProtocolID2", EV_PROT, 9, "EV_ProtID_C")}[k]',
       '            name, s, first = {10: ("EV_580_ID1", p["evId"], 1), 12: ("EV_581_ID2", p["evId"], 9),\n'
       '                              14: ("EV_582_ProtocolID1", EV_PROT, 1), 16: ("EV_583_ProtocolID2", EV_PROT, 9)}[k]')


def leccs(d, t):
    for old, new in L.get(d, []):
        c = t.count(old)
        assert c == 1, ("LECCS", d, c, old[:80])
        t = t.replace(old, new)
    return LN.apply(t)
