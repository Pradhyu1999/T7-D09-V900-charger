// Headless tests of the V900 Rev C reference simulator: table binding, codec round-trip, all scenarios.
const V = require("./engine.js");
let bad = 0;
const b = V.binding();
console.log(b.length ? "BINDING FAILURES:\n  " + b.join("\n  ") : `binding: all ${V.TABLE.conditions.length} state-table rows have code`);
bad += b.length;
// codec round-trip on every message
for (const id of Object.keys(V.SPEC).map(Number)) {
  const v = {}; for (const f of V.SPEC[id].f) v[f[0]] = f[4] === "ascii" ? "ABCDEFGH".slice(0, f[3] / 8) : (f[3] === 1 ? 1 : f[3] >= 16 ? 12.3 / (f[4] === 0.1 ? 1 : 0.1) * f[4] * 1 : 3);
  const d = V.dec(id, V.enc(id, v));
  for (const f of V.SPEC[id].f) if (f[4] !== "ascii" && Math.abs(d[f[0]] - v[f[0]]) > f[4] / 2 + 1e-9) { console.log("codec", id.toString(16), f[0], v[f[0]], d[f[0]]); bad++; }
}
const only = process.argv[2];
let t0 = Date.now();
for (const sc of V.SCENARIOS) {
  if (only && sc.id !== only) continue;
  const t = Date.now(), r = V.runScenario(sc);
  console.log(`${r.pass ? "PASS" : "FAIL"} ${sc.id} ${sc.title}  (${((Date.now() - t) / 1000).toFixed(1)} s, sim ${(r.sim.t / 60000).toFixed(1)} min)`);
  for (const c of r.checks) if (!c.ok || only) console.log(`     ${c.ok ? "ok " : "NOK"} ${c.what}`);
  if (r.err) console.log(r.err);
  if (!r.pass) { bad++;
    if (only) { for (const s of r.sim.states.slice(-25)) console.log("   st", s.t, s.st, s.why);
                for (const e of r.sim.events.slice(-25)) console.log("   ev", e.t, e.st, e.txt); } }
  if (only) { for (const m of r.sim.meas) console.log("   meas", m.name, m.val, "/", m.lim, m.ok); }
}
console.log(`total ${((Date.now() - t0) / 1000).toFixed(1)} s; failures: ${bad}`);
process.exit(bad ? 1 : 0);
