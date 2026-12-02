# V900 simulator = V2 simulator (sim/engine.js + sim/page.html) with the V900 Rev B changes (no CP, no PP sense); CAN content unchanged.
S = "/home/claude/t7d/sim"
E = [
 ("// T7-D09 ideal CAN session engine.", "// V900 Rev B (CAN-only detection: no control pilot, no PP sense) ideal CAN session engine, derived from the T7-D09 engine."),
 ("DBC LECCS_IS17017-31_V2_T7D09.dbc (SE-CAN-T7D-001)", "DBC LECCS_IS17017-31_V2_V900.dbc (frames identical to T7-D09)"),
 ("EVSE_T7D09.can / EV_Scooter.can", "EVSE_V900.can / EV_Scooter_V900.can"),
 ('CHG_ID = "T7D09SN000000123"', 'CHG_ID = "V900SN0000000123"'),
 ("const m = { st: 0, cp: 11.6,", "const m = { st: 0, cp: 0.0,"),
 ('if (S_ === "A" && at(T.plug) && !T.done) { m.cp = 9.0; m.pp = 1; m.chgTx = true; T.chg0 = t;\n        go(t, "B1", "Plug-in: CP 11.6 → 9.0 V (Wait band), PP-R 150 Ω detected; charger starts',
  'if (S_ === "A" && at(T.plug) && !T.done && !m.evTx) { m.pp = 1; m.evTx = true; m.vinTx = true;\n        ev(t, "Plug-in: the scooter\'s own PP-Detect sees PP-R 150 Ω and it starts 500H–503H, 505H, 580H–583H and VIN 588H–58AH every 100 ms. The charger has no CP and no PP sense: it is still silent in A"); T.det = +(t + 0.10).toFixed(2); }\n      if (S_ === "A" && at(T.det) && m.evTx && !m.chgTx) { m.chgTx = true; T.chg0 = t;\n        go(t, "B1", "First valid EV frame received: the charger detects the scooter on CAN (no CP, no PP sense); charger starts'),
 ('go(t, "B2", "Scooter starts 500H–503H, 505H, 580H–583H and VIN 588H–58AH every 100 ms; handshake timer 6 s");',
  'go(t, "B2", "Charger checks the 500H–502H handshake content; handshake timer 6 s");'),
 ('m.enabled = true; m.cp = 5.8; go(t, "B4", "Scooter sets 500H B1 b0 charging enabled = 1; CP → 5.8 V (Permission band)");',
  'm.enabled = true; go(t, "B4", "Scooter sets 500H B1 b0 charging enabled = 1; permission = 503H latch + 500H enable (no CP Permission band in V900)");'),
 ("m.stopCtl = false; m.cp = 9.0; ev(t,", "m.stopCtl = false; ev(t,"),
 ("charger 508H B1 b0 stop control = 0; CP back to Wait band; output discharging", "charger 508H B1 b0 stop control = 0; output discharging (current-collapse detector inactive: charger already at 0 A)"),
 ('if (S_ === "E1" && T.unplug && at(T.unplug)) { m.cp = 11.6; m.pp = 0; m.chgTx = false; m.evTx = false; T.done = 1; go(t, "A ", "User unplugs: CP 11.6 V, PP open → both nodes stop CAN transmission; ready for next session"); tEnd = t + 1.0; }',
  'if (S_ === "E1" && T.unplug && at(T.unplug) && !T.done) { m.pp = 0; m.evTx = false; T.done = 1; ev(t, "User unplugs (latch released, output already 0 V): PP breaks at the scooter, the scooter stops CAN. The charger cannot see PP; it waits for 1.2 s without an EV frame"); T.gone = +(t + 1.2).toFixed(2); tEnd = T.gone + 1.0; }\n      if (S_ === "E1" && T.gone && at(T.gone)) { m.chgTx = false; T.gone = 0; go(t, "A ", "No EV frame for 1.2 s with the output off → session over, charger stops CAN transmission and returns to A; ready for next session"); }'),
]
P = [
 ("a CAN analyser on the bench between the scooter and the T7-D09 charger", "a CAN analyser on the bench between the scooter and the V900 (no CP, no PP sense) charger"),
 ('<h1>Ideal CAN session: <span style="white-space:nowrap">T7-D09</span> charger ↔ scooter</h1>',
  '<h1>Ideal CAN session: <span style="white-space:nowrap">V900</span> charger ↔ scooter <span style="white-space:nowrap">(no CP, no PP sense)</span></h1>'),
 ("identical to DBC LECCS_IS17017-31_V2_T7D09.dbc and the SOR ICD.",
  "identical to DBC LECCS_IS17017-31_V2_V900.dbc (same frames as T7-D09) and the SOR ICD. V900 has no control pilot (deviation D-01) and no PP sense: the scooter starts CAN on its own PP-Detect and the charger detects it on the first valid EV frame; permission is 503H latch + 500H enable; the session ends after 1.2 s without an EV frame. The CAN content is the same as T7-D09."),
 ('nar ? "Charger" : "T7-D09 charger"', 'nar ? "Charger" : "V900 charger"'),
 ("500 kbit/s · CP ${si.cp[k].toFixed(1)} V", "500 kbit/s · detection by CAN (no CP, no PP sense)"),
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
