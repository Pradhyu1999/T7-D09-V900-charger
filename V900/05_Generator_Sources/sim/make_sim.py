# V900 simulator = V2 simulator (sim/engine.js + sim/page.html) with the PP-only changes; CAN content unchanged.
S = "/home/claude/t7d/sim"
E = [
 ("// T7-D09 ideal CAN session engine.", "// V900 (PP-only, no control pilot) ideal CAN session engine, derived from the T7-D09 engine."),
 ("DBC LECCS_IS17017-31_V2_T7D09.dbc (SE-CAN-T7D-001)", "DBC LECCS_IS17017-31_V2_V900.dbc (frames identical to T7-D09)"),
 ("EVSE_T7D09.can / EV_Scooter.can", "EVSE_V900.can / EV_Scooter_V900.can"),
 ('CHG_ID = "T7D09SN000000123"', 'CHG_ID = "V900SN0000000123"'),
 ("const m = { st: 0, cp: 11.6,", "const m = { st: 0, cp: 0.0,"),
 ('m.cp = 9.0; m.pp = 1; m.chgTx = true; T.chg0 = t;', 'm.cp = 0.652; m.pp = 1; m.chgTx = true; T.chg0 = t;'),
 ('"Plug-in: CP 11.6 → 9.0 V (Wait band), PP-R 150 Ω detected; charger starts',
  '"Plug-in: V_PP 0 → 0.652 V (scooter PP-Detect 5 V / 1 kΩ through PP-R 150 Ω; valid 0.45–0.90 V after 10 ms; no CP in V900); scooter starts CAN on its PP detection; charger starts'),
 ('m.enabled = true; m.cp = 5.8; go(t, "B4", "Scooter sets 500H B1 b0 charging enabled = 1; CP → 5.8 V (Permission band)");',
  'm.enabled = true; go(t, "B4", "Scooter sets 500H B1 b0 charging enabled = 1; permission = PP valid + latch + enable (no CP Permission band in V900)");'),
 ("m.stopCtl = false; m.cp = 9.0; ev(t,", "m.stopCtl = false; ev(t,"),
 ("charger 508H B1 b0 stop control = 0; CP back to Wait band; output discharging", "charger 508H B1 b0 stop control = 0; output discharging (current-collapse detector inactive: charger already at 0 A)"),
 ('m.cp = 11.6; m.pp = 0; m.chgTx = false; m.evTx = false; T.done = 1; go(t, "A ", "User unplugs: CP 11.6 V, PP open → both nodes stop CAN transmission',
  'm.cp = 0.0; m.pp = 0; m.chgTx = false; m.evTx = false; T.done = 1; go(t, "A ", "User unplugs: V_PP → 0 V (PP not connected for 100 ms) → both nodes stop CAN transmission'),
]
P = [
 ("a CAN analyser on the bench between the scooter and the T7-D09 charger", "a CAN analyser on the bench between the scooter and the V900 (PP-only) charger"),
 ('<h1>Ideal CAN session: <span style="white-space:nowrap">T7-D09</span> charger ↔ scooter</h1>',
  '<h1>Ideal CAN session: <span style="white-space:nowrap">V900</span> charger ↔ scooter <span style="white-space:nowrap">(PP-only, no CP)</span></h1>'),
 ("identical to DBC LECCS_IS17017-31_V2_T7D09.dbc and the SOR ICD.",
  "identical to DBC LECCS_IS17017-31_V2_V900.dbc (same frames as T7-D09) and the SOR ICD. V900 has no control pilot (deviation D-01): the charger detects the scooter by PP sense (0.652 V) and CAN; permission is PP valid + latch + 500H enable; the CAN content is the same as T7-D09."),
 ('nar ? "Charger" : "T7-D09 charger"', 'nar ? "Charger" : "V900 charger"'),
 ("500 kbit/s · CP ${si.cp[k].toFixed(1)} V", "500 kbit/s · V_PP ${si.cp[k].toFixed(2)} V"),
 ("const name = `T7-D09_ideal_CAN_", "const name = `V900_ideal_CAN_"),
]
def ap(t, subs, f):
    for a, b in subs:
        assert t.count(a) == 1, (f, a[:60], t.count(a)); t = t.replace(a, b)
    return t
eng = ap(open(f"{S}/engine.js", encoding="utf-8").read(), E, "engine")
page = ap(open(f"{S}/page.html", encoding="utf-8").read(), P, "page")
open("engine.js", "w", encoding="utf-8").write(eng); open("page.html", "w", encoding="utf-8").write(page)
assert page.count("/*ENGINE*/") == 1
open("index.html", "w", encoding="utf-8").write(page.replace("/*ENGINE*/", eng))
print("ok", len(E) + len(P), "changes")
