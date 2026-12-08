// D4 (ramp-down) → back to idle (A): every way into D4, what follows, and how long until A
const V = require("./engine.js"), MIN = 60000;
function path(s, t0) { return s.states.filter(x => x.t >= t0).map(x => x.st).join(" → "); }
function toD3(s) { s.run(2000); s.plug(); return s.until(x => x.c.st === "D3", 30000) > 0; }
function watch(s, maxMs, each) { const t0 = s.t; while (s.t - t0 < maxMs) { if (each) each(s); s.step(); if (s.c.st === "A") return s.t - t0; } return -1; }
function d4Stay(s, t0) { const st = s.states.filter(x => x.t >= t0); let worst = 0;
  for (let i = 0; i < st.length; i++) if (st[i].st === "D4") worst = Math.max(worst, ((st[i + 1] || { t: s.t }).t) - st[i].t); return worst; }
const cases = [
 ["1 Full charge, scooter stops; key ON 60 s later", { soc0: 0.985 }, s => { s.plug(); s.until(x => x.c.st === "E1", 3 * 3600e3); s.run(60000); s.keyOn(); }],
 ["2 Full charge, scooter BMS sleeps 30 s later (still latched)", { soc0: 0.985, sleepAfterDone: 30000 }, s => { s.plug(); s.until(x => x.c.st === "E1", 3 * 3600e3); }],
 ["3 Owner app Stop; key ON 30 s later", {}, s => { toD3(s); s.run(5000); s.app("stop"); s.run(30000); s.keyOn(); }],
 ["4 Charger button stop; key ON 30 s later", {}, s => { toD3(s); s.run(5000); s.app("button"); s.run(30000); s.keyOn(); }],
 ["5 Key ON while charging (SoC < 100 %)", {}, s => { toD3(s); s.run(5000); s.keyOn(); }],
 ["6 Key ON while charging, then unplugged", {}, s => { toD3(s); s.run(5000); s.keyOn(); s.run(3000); s.unplug(); }],
 ["7 Mains undervoltage (stays low); key ON 20 s later", {}, s => { toD3(s); s.run(5000); s.mains(170); s.run(20000); s.keyOn(); }],
 ["8 Connector pulled out under load", {}, s => { toD3(s); s.run(5000); s.inject("forceOut", true); }],
 ["9 Scooter CAN dies for good while charging", {}, s => { toD3(s); s.run(5000); s.e.mute = s.t + 99 * MIN; }],
 ["10 Key ON while the scooter reports 100 % (end of CV taper)", {}, s => { toD3(s); s.run(5000); s.e.socRep = 100; s.keyOn(); }],
 ["11 Scooter stop, then BMS error flag, then key ON", {}, s => { toD3(s); s.run(5000); s.e.stop = 1; s.e.stopWhy = "x"; s.e.go("STOP"); s.run(300); s.inject("bmsErr", true); s.run(2000); s.keyOn(); }],
 ["12 Owner Stop; scooter keeps its contactor closed for 30 s", {}, s => { toD3(s); s.run(5000); s.app("stop"); const tx = s.t; watch(s, 30000, x => { x.w.evCont = true; }); s.run(10000); s.keyOn(); }],
];
const out = [];
for (const [name, o, fn] of cases) {
  const s = new V.Sim(Object.assign({ histDt: 60000 }, o)); let tD4 = null;
  fn(s);
  if (s.c.st !== "A") watch(s, 15 * MIN);
  const d4 = s.states.find(x => x.st === "D4"); tD4 = d4 ? d4.t : null;
  const aT = s.states.filter(x => x.st === "A" && tD4 !== null && x.t > tD4)[0];
  out.push({ name, d4: tD4 !== null, path: tD4 === null ? "(no D4)" : path(s, tD4), toA: aT ? ((aT.t - tD4) / 1000).toFixed(1) + " s after D4" : "NOT within 15 min",
             final: s.c.st, d4max: tD4 === null ? 0 : (d4Stay(s, tD4) / 1000).toFixed(1) });
}
module.exports = cases;
for (const r of out) console.log(`${r.name}\n   path: ${r.path}\n   idle: ${r.toA}; longest stay in D4 ${r.d4max} s; final ${r.final}`);
