# -*- coding: utf-8 -*-
"""Fig. 11-V900: the T7-D09 Fig. 11 source with the V900 (PP-only, no CP) changes applied. Usage: fig11_v900.py OUT.png"""
import sys, subprocess
SRC = "/home/claude/t7d/diagrams/src/11_system_flow_can.py"
GEN = "/home/claude/t7d/v900/figs/_gen_fig11_v900.py"
SUBS = [
    ('"""Fig. 11 - T7-D09 home charger', '"""Fig. 11-V900 - V900 PP-only home charger'),
    ('("HW", "", "CP open · PP open · CAN silent")', '("HW", "", "V_PP ≈ 0 V (not connected) · CAN silent\\nCP contact 6 not connected (V900)")'),
    ('"EV CP-R loads CP;\\nEV reads PP-R 150 Ω"', '"Scooter PP-Detect (5 V via 1 kΩ)\\ndrives PP-R 150 Ω and\\nstarts CAN on PP detection"'),
    ('("HW", "", "CP 11.6 V → Wait band (> 8–12 V)\\nPP-R 150 Ω seen by EV")',
     '("HW", "", "V_PP ≈ 0.65 V (valid 0.45–0.90 V)\\nsensed by charger (≥ 1 MΩ, isolated)")'),
    ('ch=[("box", "Detect CP Wait band + PP\\nstart cyclic CAN Tx (100 ms)\\nring breathing blue"),',
     'ch=[("box", "PP valid (or first EV frame):\\nstart cyclic CAN Tx (100 ms)\\nring breathing blue"),\n'
     '             ("dec", "V_PP in\\nfault band?", "E2 · PP fault (E301)\\n> 2.0 V (PP-R open) or\\nbetween bands", "red", "yes"),'),
    ('"BMS ready: 500H B1 b0 = 1\\nand CP to Permission"', '"BMS ready: 500H B1 b0 = 1\\n(no hard-wired permission)"'),
    ('("HW", "", "CP → Permission band (4–8 V)")', '("HW", "", "PP valid · latch = 1 (503H B0 b1)")'),
    ('"Wait for 500H B1 b0 = 1\\nand CP 4–8 V"', '"Wait for 500H B1 b0 = 1\\nwith PP valid and latch = 1"'),
    ('monitor CAN 1 s · CP · V/I · temps', 'monitor CAN 1 s · PP · V/I · temps\\ncurrent collapse (EV contactor)'),
    ('"Error: ramp ≥ 200 A/s → E3\\n(E304 CAN timeout, E204 OV …)\\nEmergency (CP < 3.9 V, unlatch,\\n> 150 V): HW opens relays ≤ 30 ms"',
     '"Error: ramp ≥ 200 A/s → E3\\n(E304 CAN timeout, E204 OV …)\\nEmergency (PP loss E302,\\nunlatch, EV contactor open E308,\\n> 150 V): HW opens relays ≤ 30 ms"'),
    ('("HW", "", "CP / PP open → CAN Tx stops")', '("HW", "", "V_PP → 0 V (unplugged) → CAN Tx stops")'),
    ('"Fig. 11 - System flow with CAN message IDs: T7-D09 home charger bundled with the scooter"',
     '"Fig. 11-V900 - System flow with CAN message IDs: V900 PP-only charger (no control pilot) bundled with the scooter"'),
    ('· DBC SE-CAN-T7D-001 · SE-SOR-T7D-001 Rev A amd 1 · Fig. 11 Rev B"',
     '· DBC unchanged from T7-D09 · SE-SOR-V900-001 Rev A · deviation D-01: no CP · Fig. 11-V900 Rev A"'),
    ('(0 for T7-D09)', '(0 for V900)'),
    ('DBC LECCS_IS17017-31_V2_T7D09.dbc;', 'DBC LECCS_IS17017-31_V2_V900.dbc, identical to T7-D09;'),
    ('"hard-wired CP / PP / power signal"', '"hard-wired PP / latch / power signal"'),
    ('500H B1 b0 = 1 with CP in Permission (SF-06).', '500H B1 b0 = 1 with PP valid (SF-06).'),
    ('"• Loop D3: no stop / fault → regulate again next 100 ms.\\n"', '"• No CP (D-01): EV stops via CAN or its contactor (E308).\\n"'),
]
t = open(SRC, encoding="utf-8").read()
for a, b in SUBS:
    assert t.count(a) == 1, a[:60]
    t = t.replace(a, b)
open(GEN, "w", encoding="utf-8").write(t)
subprocess.run([sys.executable, GEN, sys.argv[1]], check=True)
