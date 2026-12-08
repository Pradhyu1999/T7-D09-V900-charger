// V900 charger reference simulator, SE-SyRS-V900-001 Rev C (750 W, no CP, no PP sense, charger transmits first).
// The charger model executes the States sheet: every entry condition (EC) and action condition (AC) of the state table is bound to code below,
// evaluated every 1 ms in rank order (SYS-STM-035). The build fails if a table row has no code or code has no table row.
// The scooter model follows interface requirement IR-01. CAN frames use DBC LECCS_IS17017-31_V2_V900.dbc (generated tables below).
"use strict";
const V900C = (() => {
  const SPEC = /*SPEC*/{};
  const TABLE = /*TABLE*/{};
  const PROT = /*PROT*/{};
  const ERRT = /*ERRT*/{};
  const ROW = {}; for (const r of TABLE.conditions || []) ROW[r.id] = r;

  // ------------------------------------------------------------------ CAN codec (from the DBC)
  function enc(id, v) {
    const s = SPEC[id], d = new Uint8Array(8);
    for (const [n, by, bit, len, sc] of s.f) {
      const x = v[n]; if (x === undefined || x === null) continue;
      if (sc === "ascii") { const str = String(x); for (let i = 0; i < len / 8; i++) d[i] = i < str.length ? str.charCodeAt(i) & 255 : 0; continue; }
      let raw = Math.round(x / sc); raw = Math.max(0, Math.min(2 ** len - 1, raw));
      for (let k = 0; k < len; k++) { const p = by * 8 + bit + k; if ((raw >> k) & 1) d[p >> 3] |= 1 << (p & 7); }
    }
    return d;
  }
  function dec(id, d) {
    const s = SPEC[id]; if (!s) return null; const o = {};
    for (const [n, by, bit, len, sc] of s.f) {
      if (sc === "ascii") { let str = ""; for (let i = 0; i < len / 8; i++) if (d[i]) str += String.fromCharCode(d[i]); o[n] = str; continue; }
      let raw = 0; for (let k = 0; k < len; k++) { const p = by * 8 + bit + k; if ((d[p >> 3] >> (p & 7)) & 1) raw |= 1 << k; }
      o[n] = len === 16 && raw === 65535 ? null : Math.round(raw * sc * 1000) / 1000;      // null = Not_Available
    }
    return o;
  }

  // ------------------------------------------------------------------ constants (Parameters sheet)
  const K = { P: 750, I: 20, V: 120, CYC: 100, SILENT: 1200, CANTO: 1000, HS: 6000, AUTH: 60000, LATCH: 5000, PERM: 60000, RESUME: 600000, VINWAIT: 5000,
              SLEEP: 600000, SELFTEST: 1500, ST_MAX: 3000, D1SC: 300, D1ISO: 500, D1GAP: 200, D2T: 3000, LOOP: 50, HOLD2: 2000, TSTART: 80, THDER: 85, THTRIP: 95,
              THRST: 80, UV: 180, UVRST: 190, OV: 265, OVRST: 255, DERV: 205, UPDATE: 20000, VINCHK: 50 };
  const PACKS = {
    lfp: { name: "51.2 V LFP 16S 50 Ah (2.56 kWh)", cells: 16, Q: 50, vCv: 58.4, vLim: 60.0, R0: 0.035, R1: 0.045, tau: 90, iTerm: 2.5, iBms: 25,
           ocv: [[0, 2.9], [.05, 3.18], [.1, 3.23], [.2, 3.27], [.3, 3.29], [.4, 3.30], [.5, 3.31], [.6, 3.32], [.7, 3.33], [.8, 3.34], [.9, 3.36], [.95, 3.40], [.98, 3.48], [1, 3.65]] },
    nmc: { name: "72 V NMC 20S 50 Ah (3.6 kWh)", cells: 20, Q: 50, vCv: 84.0, vLim: 86.0, R0: 0.05, R1: 0.05, tau: 120, iTerm: 2.5, iBms: 25,
           ocv: [[0, 3.0], [.05, 3.45], [.1, 3.55], [.2, 3.62], [.3, 3.68], [.4, 3.74], [.5, 3.80], [.6, 3.87], [.7, 3.94], [.8, 4.02], [.9, 4.10], [.95, 4.15], [1, 4.20]] },
  };
  const SCOOTERS = { A: { vin: "MD9SMLT7DPR000001", id: "LEVSIM16SLFP50AH", label: "Scooter A (paired)" },
                     B: { vin: "MD9SMLT7DPR000002", id: "LEVSIM16SLFP50AB", label: "Scooter B (not paired)" },
                     C: { vin: "MD9SMLT7DPO000003", id: "LEVSIM16SLFP50AC", label: "Scooter C (invalid VIN: letter O)" } };
  const CHG_ID = "V900SN0000000123", CHG_PROT = "IS17017-31V2DC09", EV_PROT = "IS17017-31V2EV01";
  const VIN_RE = /^[A-HJ-NPR-Z0-9]{17}$/;

  // fault catalogue: reaction class, recovery and reset condition (Protection sheet); 'nr' = non-recoverable (SHUTDOWN), 'svc' = service reset only
  const FAULT = {
    E101: { cls: "error", clr: c => c.sim.w.timeIn("ovOk") >= 10000 }, E102: { cls: "emergency", clr: c => c.sim.w.timeIn("ovOk") >= 10000 },
    E103: { cls: "error", clr: c => c.sim.w.timeIn("uvOk") >= 10000 },
    E201: { cls: "error", clr: () => true }, E204: { cls: "emergency", clr: c => !c.sim.w.inj.ovRun }, E205: { cls: "emergency", nr: true },
    E207: { cls: "block", nr: true }, E208: { cls: "block", nr: true }, E209: { cls: "error", clr: c => !c.sim.w.inj.isoRun },
    E210: { cls: "emergency", nr: true }, E211: { cls: "block", clr: () => false }, E212: { cls: "emergency", nr: true, svc: true }, E213: { cls: "error", clr: () => true },
    E303: { cls: "emergency", clr: c => c.v503("ev_connector_latch_status") === 1 }, E304: { cls: "error", clr: c => c.age(0x500) < 300 && c.age(0x505) < 300 },
    E307: { cls: "error", clr: c => !c.evError() }, E308: { cls: "emergency", clr: c => c.v503("ev_connector_latch_status") === 1 },
    E310: { cls: "error", clr: c => !c.sim.w.inj.link }, E401: { cls: "error", clr: c => c.sim.w.Ths < K.THRST },
    E501: { cls: "emergency" }, E502: { cls: "block", nr: true },
  };

  // ------------------------------------------------------------------ physical world: mains, power stage, relays, battery, thermal
  class World {
    constructor(sim, o) {
      this.sim = sim; this.mainsV = 230; this.mainsOn = true; this.amb = o.ambient ?? 25; this.inj = {};
      this.pack = PACKS[o.pack || "lfp"]; this.soc = o.soc0 ?? 0.2; this.vp = 0; this.Ths = this.amb + 2;
      this.relays = false; this.evCont = false; this.iOut = 0; this.vChg = 0; this.vConn = 0; this.plugged = false; this.latch = false; this.kwh = 0;
      this.ok = { ovOk: 0, uvOk: 0 };
    }
    ocv() { const p = this.pack, t = p.ocv, s = this.soc; if (s <= 0) return t[0][1] * p.cells; if (s >= 1) return t[t.length - 1][1] * p.cells;
            for (let i = 1; i < t.length; i++) if (s <= t[i][0]) { const [x0, y0] = t[i - 1], [x1, y1] = t[i]; return (y0 + (y1 - y0) * (s - x0) / (x1 - x0)) * p.cells; } }
    vBat(I) { return this.extV ? this.extV + I * this.pack.R0 : this.ocv() + I * this.pack.R0 + this.vp; }
    benchEV(c) {     // bench: the real scooter reports its pack voltage in 505H; its contactor is taken as closed while it requests current in D2 / D3
      const v = c.rx[0x505] && c.rx[0x505].battery_voltage; this.extV = v || null; this.plugged = true; this.latch = c.v503("ev_connector_latch_status") === 1;
      this.evCont = ["D2", "D3", "D4"].includes(c.st) && (c.v500("requested_dc_output_current") || 0) > 0;
    }
    timeIn(k) { return this.ok[k]; }
    step(dt) {
      const c = this.sim.c, pw = c.pw, p = this.pack;
      this.ok.ovOk = this.mainsOn && this.mainsV < K.OVRST ? this.ok.ovOk + dt : 0;
      this.ok.uvOk = this.mainsOn && this.mainsV > K.UVRST ? this.ok.uvOk + dt : 0;
      const live = this.mainsOn && c.alive && this.mainsV > 150, t = this.sim.t;
      if (!this.mod || t % 10 === 0) this.mod = { en: pw.en, iSet: pw.iSet, vSet: pw.vSet, ramp: pw.ramp };      // INT-001: commands every 10 ms
      if (pw.hwOff) this.mod.en = false;                                                                      // CTL-008: hardware line, immediate
      const want = live && pw.relays;
      if (want !== this.relCmd) { this.relCmd = want; this.relT = t; }
      if (t - (this.relT || 0) >= 15 || !live) this.relAct = this.relCmd;                                     // CTL-009: 15 ms to operate
      const m = this.mod, en = live && m.en, relays = this.relays = !!this.relAct || !!(this.inj.weld && this.weldOnce);
      if (this.relAct) this.weldOnce = true;
      const path = relays && this.evCont && this.plugged;
      // current
      let iT = 0;
      if (en && path && !this.inj.link) {
        iT = Math.max(0, Math.min(m.iSet, (m.vSet - this.ocv() - this.vp) / p.R0));
        if (this.inj.ovRun) iT = Math.max(iT, 3);
      }
      if (this.inj.rev && path && c.st === "D3") iT = -2;
      if (!path) this.iOut = 0;
      else if (!en) this.iOut *= pw.hwOff ? 0.3 : 0.6;                                                        // module off: output collapses within ~2-5 ms
      else if (iT > this.iOut) this.iOut = Math.min(iT, this.iOut + 40 * dt / 1000);
      else this.iOut = Math.max(iT, this.iOut - (m.ramp || 200) * dt / 1000);
      if (Math.abs(this.iOut) < 1e-4) this.iOut = 0;
      // voltages
      if (path) this.vChg = this.vBat(this.iOut) + (this.inj.ovRun && c.st === "D3" ? Math.min(40, (this.sim.t - this.inj.ovRun) / 50) : 0)
                           + (this.inj.absOv && c.st === "D3" ? 120 : 0);
      else if (en) this.vChg += ((m.vSet || 0) - this.vChg) * Math.min(1, dt / 60);
      else this.vChg += (0 - this.vChg) * Math.min(1, dt / 70);
      const evSide = this.plugged && this.evCont ? this.vBat(this.iOut) : null;
      if (relays) this.vConn = path ? this.vChg : this.vChg;
      else this.vConn = evSide !== null ? evSide : this.vConn + (0 - this.vConn) * Math.min(1, dt / 70);
      if (this.inj.weld && !pw.relays && en && c.st === "D1") this.vConn = this.vChg;     // welded pole carries the test voltage
      // battery and energy
      if (path) { this.soc = Math.min(1, this.soc + this.iOut * dt / 3.6e6 / p.Q); this.kwh += this.vChg * this.iOut * dt / 3.6e9; }
      this.vp += ((path ? this.iOut : 0) * p.R1 - this.vp) * Math.min(1, dt / (p.tau * 1000));
      // heatsink: losses 7.6 % of output + 3 W standby, 0.7 K/W, 10 min time constant (SyRS Context key values)
      const loss = live ? Math.max(0, this.vChg * this.iOut) * 0.082 + 3 : 0;
      this.Ths += (this.amb + 0.7 * loss - this.Ths) * dt / 600000;
    }
  }

  // ------------------------------------------------------------------ CAN bus: trace ring buffer and delivery
  class Bus {
    constructor(sim) { this.sim = sim; this.max = 60000; this.buf = new Array(this.max); this.n = 0; this.taps = []; this.lastBy = {}; }
    frames(k) { const n = Math.min(this.n, this.max), out = [], from = k ? Math.max(0, n - k) : 0;
                for (let i = from; i < n; i++) out.push(this.buf[(this.n - n + i) % this.max]); return out; }
    get tr() { return this.frames(); }
    send(src, id, data) {
      const fr = { t: this.sim.t, id, d: data, src };
      this.buf[this.n % this.max] = fr; this.n++; this.lastBy[id] = fr;
      for (const f of this.taps) f(fr);
      const S = this.sim;
      if (S.live && S.live.out && src === S.live.role) S.live.out(fr);
      if (src === "EV") S.c.rxFrame(fr); else S.e.rxFrame(fr);
    }
  }

  // ------------------------------------------------------------------ charger (EVSE): the Rev C state requirements
  const RANKED = {}, CONT = {};
  for (const r of TABLE.conditions || []) {
    if (r.kind !== "Action condition") continue;
    (r.priority_class === "Continuous" ? (CONT[r.state] = CONT[r.state] || []) : (RANKED[r.state] = RANKED[r.state] || [])).push(r);
  }
  for (const s in RANKED) RANKED[s].sort((a, b) => a.rank - b.rank);
  const OWN_NR = new Set(Object.values(RANKED).flat().filter(r => r.priority_class === "Non-recoverable fault").map(r => r.state));

  class Charger {
    constructor(sim) {
      this.sim = sim; this.alive = false; this.st = "OFF"; this.tE = 0; this.rx = {}; this.rxT = {}; this.lastEdge = new Set();
      this.nvm = { svc: null, session: null, wdog: [], iso: [] }; this.paired = new Set([SCOOTERS.A.vin]);
      this.reset();
    }
    reset() {
      this.tx = { cse: 0, mal: 0, incompat: 1, waitAuth: 1, auth: 0, stopCtl: 0, status: 0, ready: 0, disable: 1, unlock: 0, iAdv: K.I, confLim: null, vco: 0, safe: 1 };
      this.pw = { en: false, relays: false, iSet: 0, vSet: 0, ramp: 200, ctrl: 0, opReq: 2, hwOff: false };
      this.faults = {}; this.flags = {}; this.conn = { failed: 0, blocked: false, extra: false, permTo: 0 };
      this.sess = null; this.att = null; this.d1 = null; this.hold = null; this.lastCode = null; this.app = { pending: null, decision: null };
      this.derate = { lim: K.I, adv: K.I, tChg: -1e9 }; this.meas = this.meas || [];
    }
    // ---------- helpers on received frames
    rxFrame(fr) { if (!this.alive) return; const v = dec(fr.id, fr.d); if (!v) return; this.rx[fr.id] = v; this.rxT[fr.id] = fr.t; this.anyRx = fr.t;
                  if (fr.id === 0x500 && this.st === "D3" && (v.ev_charging_stop_control === 1 || v.ev_charging_enabled === 0) && !this.mStop) this.mStop = { t: fr.t, i0: this.sim.w.iOut }; }
    age(id) { return this.rxT[id] === undefined ? Infinity : this.sim.t - this.rxT[id]; }
    v(id, n) { return this.age(id) < K.SILENT && this.rx[id] ? this.rx[id][n] : undefined; }
    v500(n) { return this.v(0x500, n); } v503(n) { return this.v(0x503, n); }
    silent() { return this.age(0x500) >= K.SILENT; }
    canTimeout() { return [0x500, 0x501, 0x503, 0x505].some(id => this.age(id) >= K.CANTO); }
    evError() { const a = this.rx[0x500] || {}, b = this.rx[0x503] || {};
                return ["energy_transfer_system_error", "battery_overvoltage", "battery_undervoltage", "battery_current_deviation_error", "high_battery_temperature", "battery_voltage_deviation_error"].some(k => a[k] === 1)
                    || ["ev_charging_error", "ac_voltage_error", "ev_on_board_charger_error"].some(k => b[k] === 1); }
    compat() {
      if (this.age(0x500) > 1000 || this.age(0x501) > 1000 || this.age(0x503) > 1000) return null;
      const lim = this.v500("dc_output_voltage_limit_parameter"), tgt = this.v500("dc_output_voltage_target_parameter");
      return this.v(0x501, "control_protocol_number") === 1 && this.v503("requested_charging_mode") === 1 && lim !== null && lim <= K.V && tgt !== null && tgt <= lim;
    }
    vin() { const a = this.age(0x588) < 1500 ? this.rx[0x588].ev_vin_wmi : "", b = this.age(0x589) < 1500 ? this.rx[0x589].ev_vin_vds : "", c = this.age(0x58A) < 1500 ? this.rx[0x58A].ev_vin_vis : "";
            return a.length === 3 && b.length === 6 && c.length === 8 ? a + b + c : null; }
    supplyFault() { return ["E101", "E102", "E103"].some(k => this.faults[k]); }
    tempFault() { return !!this.faults.E401; }
    startHold() { return this.supplyFault() || this.tempFault() || !!this.cls("error") || !!this.cls("emergency") || this.evError(); }  // AC-B4-11 (FLT-007)
    hot() { return this.sim.w.Ths >= K.TSTART; }
    nrFault() { return Object.keys(this.faults).find(k => FAULT[k] && FAULT[k].nr); }
    cls(kind) { return Object.keys(this.faults).find(k => FAULT[k] && FAULT[k].cls === kind && !FAULT[k].nr); }
    code(k, note) { this.lastCode = k; this.sim.ev(`${k} ${(ERRT[k] || [""])[0]}${note ? " — " + note : ""}`, k); }
    raise(k, note) { if (!this.faults[k]) { this.faults[k] = { t: this.sim.t }; this.code(k, note); this.flagT = { code: k, t: this.sim.t }; } }
    clear(k) { delete this.faults[k]; }
    hm(t) { return this.sim.t - t; }
    standby() { Object.assign(this.tx, { cse: 0, incompat: 1, waitAuth: 1, auth: 0, stopCtl: 0, status: 0, ready: 0, disable: 1, unlock: 0, iAdv: K.I, confLim: null, vco: 0, safe: 1 });
                Object.assign(this.pw, { en: false, relays: false, iSet: 0, vSet: 0, ctrl: 0, opReq: 2 }); }
    outputOff() { Object.assign(this.pw, { en: false, relays: false, iSet: 0, opReq: 2 }); }
    // ---------- power
    powerOn() { this.alive = true; this.reset(); this.rx = {}; this.rxT = {}; this.enter("INIT", "EC-INIT-01"); }
    powerLoss() {
      if (!this.alive) return;
      if (this.sess && ["D2", "D3", "D4", "PAUSE", "E3"].includes(this.st)) {
        this.sess.resumeUntil = this.st === "PAUSE" ? this.sess.resumeUntil : this.sim.t + this.sim.K.RESUME;
        this.nvm.session = { ...this.sess, paused: true };
      }
      this.code("E111", "session record saved"); this.alive = false; this.st = "OFF"; this.outputOff(); this.sim.stateChange("OFF", "power loss (STM-032)");
    }
    // ---------- state machine core (SYS-STM-035)
    enter(next, ecId, via) {
      const prev = this.st; this.st = next; this.tE = this.sim.t; this.lastEdge.clear();
      const f = EC[ecId]; if (!f) throw new Error("no code for " + ecId);
      const r = ROW[ecId]; if (r && r.state !== next) throw new Error(`${ecId} is not in ${next}`);
      f(this);
      this.sim.rule(ecId, prev, next, via);
      this.sim.stateChange(next, ecId);
    }
    step() {
      if (!this.alive) return;
      const S = this.sim, t = S.t;
      this.protect();
      if (this.nrFault() && !OWN_NR.has(this.st) && this.st !== "SHUTDOWN" && this.st !== "D2") {
        this.sim.rule("EC-SHUTDOWN-01 (any state)", this.st, "SHUTDOWN"); return this.enter("SHUTDOWN", "EC-SHUTDOWN-01");
      }
      if (this.st === "B4" && !this.holdActive() && !this.startHold() && this.v500("wait_request_to_delay_energy_transfer") !== 1 && this.v500("ev_charging_position") !== 1) this.perm += S.dt;
      for (const r of CONT[this.st] || []) AC[r.id].a(this);
      const edge = new Set();
      for (const r of RANKED[this.st] || []) {
        const R = AC[r.id];
        if (!R.g(this)) continue;
        if (r.next_state === "Stay") {
          edge.add(r.id); if (!this.lastEdge.has(r.id)) S.rule(r.id, this.st, "Stay");
          if (R.a) R.a(this);
          if (r.priority_class === "Block (guard)") break;
        } else {
          if (R.a) R.a(this);
          const via = typeof R.via === "function" ? R.via(this) : R.via;
          if (!via) throw new Error("no entry condition for " + r.id);
          return this.enter(r.next_state, via, r.id);
        }
      }
      this.lastEdge = edge;
      if (this.st === "D3" || this.st === "D4") this.measure();
    }
    // ---------- protection checks (Protection sheet; protection task every 1 ms, SYS-FLT-012)
    protect() {
      const w = this.sim.w, t = this.sim.t, f = this.flags;
      const per = (k, cond, ms) => { if (cond) { f[k] = f[k] ?? t; return t - f[k] >= ms; } f[k] = undefined; return false; };
      if (per("ov", w.mainsV > K.OV, 100)) this.raise("E101");
      if (per("ov2", w.mainsV > 300, 10)) this.raise("E102");
      if (per("uv", w.mainsV < K.UV, 1000)) this.raise("E103");
      if (per("hs", w.Ths >= K.THTRIP, 5000)) this.raise("E401");
      if (w.inj.link && per("link", true, 50)) this.raise("E310"); else if (!w.inj.link) f.link = undefined;
      const live = ["D2", "D3"].includes(this.st);
      const lim = this.v500("dc_output_voltage_limit_parameter") || K.V;
      if (live && per("ovl", w.vChg > lim + Math.max(1.5, 0.02 * lim), 2000)) this.raise("E204");
      if (per("abs", w.vConn > 150, 30)) this.raise("E205");
      if (live && per("rev", w.iOut < -0.5, 10)) this.raise("E210");
      if (this.st === "D3" && per("iso", !!w.inj.isoRun, 2000)) { this.raise("E209"); this.nvm.iso.push(t); }
      if (this.st === "D3" && per("col", this.pw.iSet > 2 && w.iOut < 0.1 * this.pw.iSet && this.hm(this.tE) > 1000, 5)) this.raise("E308");
      if (this.st === "D3" && this.v503("ev_connector_latch_status") === 0 && w.iOut > 1) this.raise("E303");
      for (const k of Object.keys(this.faults)) if (FAULT[k] && FAULT[k].clr && !["D3", "D2", "D4"].includes(this.st) && this.st !== "E3" && FAULT[k].clr(this)) this.clear(k);
      // flags shown in 508H / 50AH (FLT-003): supply and internal → malfunction; output → charging_system_error
      this.bits = { ac_over_voltage: +!!(this.faults.E101 || this.faults.E102), ac_under_voltage: +!!this.faults.E103, over_temperature: +!!(this.faults.E401 || (this.st === "B1" && this.hot())),
                    dc_over_voltage: +!!(this.faults.E204 || this.faults.E205), can_comm_fail: +!!this.faults.E304, short_circuit_detected: +!!this.faults.E207,
                    rectifier_overload_alarm: +!!this.faults.E310 };
      this.tx.mal = +(this.supplyFault() || this.tempFault() || !!this.faults.E310 || !!this.faults.E208 || !!this.faults.E209 || (this.st === "B1" && this.hot()));
    }
    // ---------- current loop and derating (AC-D3-01, AC-D3-04)
    loop() {
      const w = this.sim.w, req = this.v500("requested_dc_output_current") || 0, V = Math.max(w.vChg, 1);
      let lim = K.I;
      if (w.mainsV < K.DERV) lim = Math.min(lim, (600 + 150 * Math.max(0, w.mainsV - K.UV) / (K.DERV - K.UV)) / V);
      if (w.Ths >= K.THDER) lim = Math.min(lim, Math.max(0, K.I * (K.THTRIP - w.Ths) / (K.THTRIP - K.THDER)));
      this.derate.lim = lim;
      const want = Math.floor(Math.min(K.I, lim) * 10) / 10;
      if (want !== this.derate.adv && this.sim.t - this.derate.tChg >= 20000) { this.derate.adv = want; this.derate.tChg = this.sim.t; this.tx.iAdv = want; }
      this.pw.iSet = Math.max(0, Math.min(req, this.tx.iAdv, K.P / V, lim));
      this.pw.vSet = this.v500("dc_output_voltage_target_parameter") || w.vChg;
    }
    remain() { const w = this.sim.w, i = Math.max(w.iOut, 1); return Math.max(0, Math.round((1 - w.soc) * w.pack.Q / i * 60)); }
    // ---------- timing measurement against Timing_Budget limits
    measure() {
      const w = this.sim.w, t = this.sim.t;
      if (this.mStop && this.mStop.fall === undefined && w.iOut < this.mStop.i0 - 0.05) this.mStop.fall = t;
      if (this.mStop && this.mStop.fall !== undefined && this.mStop.done === undefined && w.iOut < 1) {
        const m = this.mStop; m.done = t;
        this.sim.measure("TB-03 Normal stop: start of current reduction", m.fall - m.t, 30);
        this.sim.measure(`TB-01/02 Normal stop: < 1 A (I_ro ${m.i0.toFixed(1)} A, limit I_ro/20 s)`, m.done - m.t, m.i0 / 20 * 1000);
      }
      if (this.mEm && this.mEm.done === undefined && w.iOut < 1) { this.mEm.done = t; this.sim.measure(`Emergency ${this.mEm.code}: output < 1 A`, t - this.mEm.t, 30); }
    }
  }

  // ------------------------------------------------------------------ entry conditions (EC)
  const EC = {
    "EC-INIT-01": c => { c.standby(); c.can = false; c.selfT = c.sim.t; c.stFail = !!c.sim.w.inj.selftest || !!c.nvm.svc; },
    "EC-INIT-02": c => { c.nvm.svc = null; c.faults = {}; EC["EC-INIT-01"](c); },
    "EC-INIT-03": c => { EC["EC-INIT-01"](c); },
    "EC-A-01": c => { c.can = true; c.standby(); c.idleT = c.sim.t; },
    "EC-A-02": c => { c.closeSession("scooter left"); c.standby(); c.conn = { failed: 0, blocked: false, extra: false, permTo: 0 }; c.idleT = c.sim.t; },
    "EC-A-03": c => { c.closeSession(c.st === "PAUSE" ? "paused – incompatible" : null); c.standby(); c.tx.cse = 1; c.holdUntil = c.sim.t + K.HOLD2;
                      c.code(c.att && c.att.incompat ? "E306" : "E305"); c.conn.failed++; if (c.conn.failed >= 3) c.conn.blocked = true; },
    "EC-A-04": c => { c.standby(); c.tx.auth = 1; c.holdUntil = c.sim.t + K.HOLD2; c.authFailHold = true; c.code("I603"); c.conn.blocked = true; c.closeSession("not authorised"); },
    "EC-A-05": c => { c.standby(); c.tx.cse = 1; c.holdUntil = c.sim.t + K.HOLD2; c.code("E309"); c.conn.failed++; if (c.conn.failed >= 3) c.conn.blocked = true; },
    "EC-A-06": c => { c.closeSession("paused – not resumed"); c.nvm.session = null; c.standby(); },
    "EC-A-07": c => { c.standby(); c.idleT = c.sim.t; },
    "EC-A-08": c => { c.standby(); c.idleT = c.sim.t; c.unav = null; },
    "EC-SLEEP-01": c => {},
    "EC-UNAV-01": c => { c.standby(); c.unav = { mode: c.app.unav, t: c.sim.t }; },
    "EC-B1-01": c => { c.att = { t0: c.rxT[0x500], held: 0, incompat: false }; },
    "EC-B1-02": c => { c.tx.unlock = 0; c.conn.extra = true; c.att = { t0: c.sim.t, held: 0, incompat: false }; },
    "EC-B2-01": c => {},
    "EC-B2A-01": c => { c.tx.waitAuth = 1; c.tx.auth = 0; c.authT = c.sim.t; c.vchk = null; c.app.pending = null; c.app.decision = null; c.openSession(); },
    "EC-B2A-02": c => { c.closeSession("paused – other scooter"); c.code("I606"); c.nvm.session = null; c.tx.waitAuth = 1; c.tx.auth = 0; c.authT = c.sim.t; c.vchk = null; c.app.pending = null; c.app.decision = null; c.openSession(); },
    "EC-B3-01": c => { c.latchT = c.sim.t; c.tx.safe = 1; },
    "EC-B3-02": c => { c.tx.auth = 2; c.tx.waitAuth = 1; c.latchT = c.sim.t; c.sess.pauses++; c.nvm.session = null; },
    "EC-B3-03": c => { c.latchT = c.sim.t; },
    "EC-B4-01": c => { c.perm = 0; c.tx.disable = 1; c.tx.ready = 0; },
    "EC-B4-02": c => { c.tx.cse = 0; c.faults = {}; c.tx.stopCtl = 0; if (c.sess) c.sess.rec++; c.perm = 0; c.tx.disable = 1; c.tx.ready = 0; },
    "EC-B4-03": c => { c.outputOff(); c.perm = 0; },
    "EC-D1-01": c => { c.pw.opReq = 1; c.pw.en = true; c.pw.relays = false; c.pw.vSet = 12; c.pw.iSet = 0; c.tx.ready = 0; c.tx.safe = 1; c.d1 = { n: 1, fails: 0, ph: "weld", t: c.sim.t }; },
    "EC-D1-02": c => { EC["EC-D1-01"](c); },
    "EC-D2-01": c => { Object.assign(c.tx, { disable: 0, ready: 1, safe: 0 }); Object.assign(c.pw, { opReq: 1, ctrl: 1, en: true, relays: true, iSet: 0 });
                       c.pw.vSet = c.v(0x505, "battery_voltage") || 0; c.d2 = { t: c.sim.t, match: null };
                       const bv = c.v(0x505, "battery_voltage"), lim = c.v500("dc_output_voltage_limit_parameter") || K.V; c.tx.iAdv = Math.floor(Math.min(K.I, K.P / (bv || lim)) * 10) / 10;
                       c.derate.adv = c.tx.iAdv; c.derate.tChg = c.sim.t; if (c.sess && !c.sess.started) { c.sess.started = true; c.sess.kwh0 = c.sim.w.kwh; } },
    "EC-D3-01": c => { c.tx.status = 1; c.loopT = c.sim.t; },
    "EC-D4-01": c => { c.tx.stopCtl = 1; c.tx.iAdv = 0; c.pw.ramp = 200; c.pw.iSet = 0; c.d4 = { cause: "scooter", t: c.sim.t }; },
    "EC-D4-02": c => { c.tx.stopCtl = 1; c.tx.iAdv = 0; c.pw.ramp = 100; c.pw.iSet = 0; c.d4 = { cause: c.eoc ? "end of charge" : "user stop", t: c.sim.t }; if (c.eoc) c.pw.ctrl = 3;
                       c.mStop = { t: c.userStopT ?? c.sim.t, i0: c.sim.w.iOut }; },
    "EC-D4-03": c => { c.tx.stopCtl = 1; c.tx.iAdv = 0; c.pw.ramp = 200; c.pw.iSet = 0; c.d4 = { cause: "error", t: c.sim.t, code: c.e3code }; },
    "EC-D4-04": c => { c.tx.stopCtl = 1; c.tx.iAdv = 0; c.pw.hwOff = true; c.pw.en = false; c.pw.relays = false; c.d4 = { cause: "emergency", t: c.sim.t, code: c.e3code };
                       c.mEm = { t: c.faults[c.e3code] ? c.faults[c.e3code].t : c.sim.t, code: c.e3code }; },
    "EC-PAUSE-01": c => { c.sess.resumeUntil = c.sim.t + c.sim.K.RESUME; c.code("I605"); c.back = null; },
    "EC-PAUSE-02": c => { c.sess.resumeUntil = c.sim.t + c.sim.K.RESUME; c.code("I605", "after a CAN loss"); c.back = null; c.faults = {}; c.tx.cse = 0; },
    "EC-PAUSE-03": c => { c.sess = { ...c.nvm.session }; c.can = true; c.back = null; },
    "EC-D4-xx": null,
    "EC-E1-01": c => { c.closeSession(c.d4.cause); c.pw.ctrl = 3; Object.assign(c.tx, { disable: 1, stopCtl: 0, unlock: 0, safe: 1, status: 0, ready: 0 }); c.prevEn = c.v500("ev_charging_enabled"); },
    "EC-E3-01": c => { c.outputOff(); c.tx.stopCtl = 1; c.tx.cse = c.supplyFault() || c.faults.E310 ? c.tx.cse : 1; },
    "EC-E3-02": c => { c.outputOff(); c.tx.stopCtl = 1; c.tx.cse = 1; },
    "EC-SHUTDOWN-01": c => { c.outputOff(); c.pw.opReq = 3; c.can = true; Object.assign(c.tx, { cse: 1, stopCtl: 1, status: 0, ready: 0, disable: 1 });
                             const k = c.nrFault(); if (k && FAULT[k].svc) c.nvm.svc = k; c.closeSession("shutdown"); },
    "EC-SHUTDOWN-02": c => { c.code("E502"); EC["EC-SHUTDOWN-01"](c); },
    "EC-SHUTDOWN-03": c => { EC["EC-SHUTDOWN-01"](c); c.bitsSc = 1; },
  };
  delete EC["EC-D4-xx"];
  Charger.prototype.openSession = function () { if (!this.sess) this.sess = { vin: null, t0: this.sim.t, pauses: 0, rec: 0, kwh0: this.sim.w.kwh, soc0: this.v(0x501, "battery_soc") }; };
  Charger.prototype.closeSession = function (why) {
    if (!this.sess) return; const s = this.sess, S = this.sim;
    S.sessions.push({ vin: s.vin, start: s.t0, end: S.t, kwh: Math.max(0, S.w.kwh - (s.kwh0 ?? S.w.kwh)), pauses: s.pauses, recoveries: s.rec, soc0: s.soc0, soc1: this.v(0x501, "battery_soc"), why: why || "closed" });
    this.sess = null;
  };

  // ------------------------------------------------------------------ action conditions (AC): g = condition, a = action, via = entry condition of the next state
  const fresh500 = c => c.age(0x500) < 150;
  const holdOver = c => c.sim.t >= (c.holdUntil || 0);
  const AC = {
    // INIT
    "AC-INIT-01": { a: c => { if (c.hm(c.selfT) >= 800 && c.sim.w.inj.selftest) c.stFail = true; c.selfDone = c.hm(c.selfT) >= K.SELFTEST && !c.stFail; } },
    "AC-INIT-02": { g: c => c.age(0x500) < 5, a: () => {} },
    "AC-INIT-03": { g: c => c.selfDone && !(c.nvm.session && c.sim.t < c.nvm.session.resumeUntil), a: c => { c.nvm.session = null; }, via: "EC-A-01" },
    "AC-INIT-04": { g: c => c.selfDone && c.nvm.session && c.sim.t < c.nvm.session.resumeUntil, via: "EC-PAUSE-03" },
    "AC-INIT-05": { g: c => c.stFail || (!c.selfDone && c.hm(c.selfT) > K.ST_MAX), via: "EC-SHUTDOWN-02" },
    // A
    "AC-A-01": { a: c => { Object.assign(c.pw, { en: false, relays: false, iSet: 0, opReq: 2 }); if (c.sim.t >= (c.holdUntil || 0)) { c.tx.cse = 0; if (c.authFailHold) { c.tx.auth = 0; c.authFailHold = false; } }
                           if (c.silent() && c.conn.blocked) c.conn = { failed: 0, blocked: false, extra: false, permTo: 0 }; } },
    "AC-A-02": { g: c => fresh500(c) && !c.conn.blocked && holdOver(c), via: "EC-B1-01" },
    "AC-A-03": { g: c => fresh500(c) && c.conn.blocked, a: () => {} },
    "AC-A-04": { g: c => c.supplyFault() || c.tempFault(), a: () => {} },
    "AC-A-05": { g: c => c.hm(Math.max(c.idleT || 0, c.anyRx || 0, c.appT || 0)) >= c.sim.K.SLEEP && !c.supplyFault() && !(c.hold && c.hold.until - c.sim.t < 300000), via: "EC-SLEEP-01" },
    "AC-A-06": { g: c => !!c.app.unav && c.silent(), via: "EC-UNAV-01" },
    "AC-A-07": { g: c => !!c.nrFault(), via: "EC-SHUTDOWN-01" },
    // SLEEP
    "AC-SLEEP-01": { a: c => { c.pw.en = false; } },
    "AC-SLEEP-02": { g: c => (c.anyRx || 0) > c.tE || (c.appT || 0) > c.tE || c.supplyFault(), via: "EC-A-07" },
    // UNAV
    "AC-UNAV-01": { g: c => fresh500(c), a: () => {} },
    "AC-UNAV-02": { g: c => c.unav && c.unav.mode === "update" && c.hm(c.unav.t) >= K.UPDATE, a: c => { c.app.unav = null; c.sim.ev("Firmware update installed; reboot"); }, via: "EC-INIT-03" },
    "AC-UNAV-03": { g: c => c.unav && c.unav.mode === "update" && c.hm(c.unav.t) >= 600000, a: c => { c.app.unav = null; }, via: "EC-INIT-03" },
    "AC-UNAV-04": { g: c => !c.app.unav, via: "EC-A-08" },
    // B1
    "AC-B1-01": { g: c => !c.hot() && !c.supplyFault() && !c.tempFault(), via: "EC-B2-01" },
    "AC-B1-02": { g: c => c.hot(), a: c => { c.att.held += c.sim.dt; if (!c.w406) { c.w406 = true; c.code("W406"); } } },
    "AC-B1-03": { g: c => c.supplyFault(), a: c => { c.att.held += c.sim.dt; } },
    "AC-B1-04": { g: c => c.sim.t - c.att.t0 - c.att.held >= K.HS, via: "EC-A-03" },
    "AC-B1-05": { g: c => c.v500("ev_charging_stop_control") === 1 || c.silent(), via: "EC-A-02" },
    // B2
    "AC-B2-01": { a: c => { c.cmp = c.compat(); if (c.cmp === false) c.att.incompat = true; } },
    "AC-B2-02": { g: c => c.cmp === true, a: c => { const lim = c.v500("dc_output_voltage_limit_parameter"), bv = c.v(0x505, "battery_voltage");
                  Object.assign(c.tx, { incompat: 0, confLim: lim, iAdv: Math.floor(Math.min(K.I, K.P / (bv || lim)) * 10) / 10 }); }, via: "EC-B2A-01" },
    "AC-B2-03": { g: c => c.cmp === false, a: c => { if (!c.e306) { c.e306 = true; c.code("E306", "incompatible value; keep checking"); } } },
    "AC-B2-04": { g: c => c.sim.t - c.att.t0 - c.att.held >= K.HS, via: "EC-A-03" },
    "AC-B2-05": { g: c => c.silent(), via: "EC-A-02" },
    // B2A
    "AC-B2A-01": { g: c => !c.vchk && !!c.vin(), a: c => { c.tx.auth = 3; c.vchk = { vin: c.vin(), t: c.sim.t }; if (c.sess) c.sess.vin = c.vchk.vin; } },
    "AC-B2A-02": { g: c => c.vchk && c.hm(c.vchk.t) >= K.VINCHK && VIN_RE.test(c.vchk.vin) && c.paired.has(c.vchk.vin), a: c => { c.tx.auth = 2; }, via: "EC-B3-01" },
    "AC-B2A-03": { g: c => c.vchk && c.hm(c.vchk.t) >= K.VINCHK && !(VIN_RE.test(c.vchk.vin) && c.paired.has(c.vchk.vin)), a: c => { c.app.pending = c.vchk.vin; } },
    "AC-B2A-04": { g: c => c.app.decision === "approve" && c.vchk, a: c => { c.tx.auth = 2; if (c.app.pair && VIN_RE.test(c.vchk.vin)) c.paired.add(c.vchk.vin); c.app.pending = null; }, via: "EC-B3-01" },
    "AC-B2A-05": { g: c => c.app.decision === "refuse" || c.hm(c.authT) >= K.AUTH, a: c => { c.app.pending = null; }, via: "EC-A-04" },
    "AC-B2A-06": { g: c => c.compat() === false, a: c => { c.att.incompat = true; }, via: "EC-A-03" },
    "AC-B2A-07": { g: c => c.silent(), via: "EC-A-02" },
    // B3
    "AC-B3-01": { g: c => c.v503("ev_connector_latch_status") === 1, via: "EC-B4-01" },
    "AC-B3-02": { g: c => c.hm(c.latchT) >= K.LATCH, via: "EC-A-05" },
    "AC-B3-03": { g: c => c.silent(), via: "EC-A-02" },
    // B4
    "AC-B4-01": { g: c => c.v500("ev_charging_enabled") === 1 && c.v500("ev_charging_stop_control") === 0 && c.v500("ev_charging_position") === 0 && !c.tx.cse && !c.holdActive(), via: "EC-D1-01" },
    "AC-B4-02": { g: c => c.holdActive(), a: c => {} },
    "AC-B4-03": { g: c => c.hold && c.sim.t >= c.hold.until && c.v500("ev_charging_enabled") === 1, a: c => { c.hold = null; }, via: "EC-D1-01" },
    "AC-B4-04": { g: c => c.app.startNow, a: c => { c.app.startNow = false; if (c.hold) c.hold.override = true; } },
    "AC-B4-05": { g: c => c.v500("ev_charging_position") === 1, a: c => { if (!c.i607) { c.i607 = true; c.code("I607"); } } },
    "AC-B4-06": { g: c => c.v500("wait_request_to_delay_energy_transfer") === 1, a: () => {} },
    "AC-B4-07": { g: c => c.perm >= c.sim.K.PERM && !c.tx.unlock && c.conn.permTo < 2, a: c => { c.conn.permTo++; if (c.conn.permTo === 1) { c.tx.unlock = 1; c.tx.safe = 1; c.code("I604"); } else c.code("I604", "second timeout: waiting for the scooter to leave"); c.perm = -1e12; } },
    "AC-B4-08": { g: c => c.tx.unlock === 1 && c.v503("ev_connector_latch_status") === 0, via: "EC-B1-02" },
    "AC-B4-09": { g: c => !c.tx.unlock && c.v503("ev_connector_latch_status") === 0, via: "EC-B3-03" },
    "AC-B4-10": { g: c => c.silent(), via: "EC-A-02" },
    "AC-B4-11": { g: c => c.startHold(), a: () => {} },
    // D1
    "AC-D1-01": { g: c => (c.d1.ph === "weld" && c.sim.t >= c.d1.t + 250 && c.sim.w.vConn <= 10) || (c.d1.ph === "sc" && (c.v500("requested_dc_output_current") || 0) === 0 && c.hm(c.d1.t) >= K.D1SC),
                  a: c => { if (c.d1.ph === "weld") { c.d1.ph = "sc"; c.d1.t = c.sim.t; c.pw.relays = true; c.pw.vSet = 12; return; }
                            if (c.sim.w.inj.short) { c.d1.fail = "E207"; c.d1.fails++; } else { c.d1.ph = "iso"; c.d1.t = c.sim.t; } } },
    "AC-D1-02": { g: c => !!c.sim.w.inj.polarity, a: c => { c.e3code = "E211"; c.raise("E211"); }, via: "EC-E3-02" },
    "AC-D1-03": { g: c => c.d1.ph === "iso" && c.hm(c.d1.t) >= K.D1ISO, a: c => { if (c.sim.w.inj.isoPre) { c.d1.fail = "E208"; c.d1.fails++; } else { c.d1.ph = "done"; c.pw.vSet = 0; } } },
    "AC-D1-04": { g: c => c.d1.fail && c.d1.fails < 3, a: c => { c.sim.ev(`D1 attempt ${c.d1.n} failed (${c.d1.fail}); retry`); c.d1.fail = null; c.d1.n++; c.d1.ph = "weld"; c.d1.t = c.sim.t + K.D1GAP; c.pw.relays = false; } },
    "AC-D1-05": { g: c => c.d1.fails >= 3, a: c => { c.raise(c.d1.fail); if (c.d1.fail === "E207") c.bitsSc = 1; }, via: "EC-SHUTDOWN-03" },
    "AC-D1-06": { g: c => c.d1.ph === "done", via: "EC-D2-01" },
    "AC-D1-07": { g: c => c.v500("ev_charging_enabled") === 0 || c.v500("ev_charging_stop_control") === 1, via: "EC-B4-03" },
    "AC-D1-10": { g: c => !!(c.cls("error") || c.cls("emergency")) || c.evError(), a: c => { c.e3code = c.cls("emergency") || c.cls("error") || "E307"; if (c.e3code === "E307") c.code("E307"); }, via: "EC-E3-02" },
    "AC-D1-08": { g: c => c.canTimeout(), a: c => { c.e3code = "E304"; c.raise("E304"); }, via: "EC-E3-02" },
    "AC-D1-09": { g: c => c.d1.ph === "weld" && c.sim.t >= c.d1.t + 250 && c.sim.w.vConn > 10 && Math.abs(c.sim.w.vConn - c.sim.w.vChg) <= 2 && Math.abs(c.sim.w.vConn - (c.v(0x505, "battery_voltage") || -99)) > 2, a: c => { c.raise("E212"); c.pw.en = false; }, via: "EC-SHUTDOWN-01" },
    // D2
    "AC-D2-01": { a: c => { const bv = c.v(0x505, "battery_voltage"); if (bv) c.pw.vSet = bv; const w = c.sim.w;
                            if (c.d2.match === null && bv && Math.abs(w.vConn - bv) <= 2) { c.d2.match = c.sim.t; c.pw.iSet = Math.min(c.v500("requested_dc_output_current") || 0, c.tx.iAdv); }
                            if (c.d2.match !== null) { c.pw.iSet = Math.min(c.v500("requested_dc_output_current") || 0, c.tx.iAdv); c.pw.vSet = c.v500("dc_output_voltage_target_parameter") || bv; } } },
    "AC-D2-02": { g: c => c.d2.match !== null && c.sim.w.iOut > 0.5, via: "EC-D3-01" },
    "AC-D2-03": { g: c => { const bv = c.v(0x505, "battery_voltage"); return (bv !== undefined && bv !== null && (bv < 30 || bv > 120)) || (c.d2.match === null && c.hm(c.d2.t) >= K.D2T) || (c.d2.match !== null && c.hm(c.d2.match) >= K.D2T); },
                  a: c => { c.e3code = "E213"; c.code("E213"); }, via: "EC-E3-02" },
    "AC-D2-04": { g: c => c.v500("ev_charging_stop_control") === 1 || c.v500("ev_charging_enabled") === 0, via: "EC-D4-01" },
    "AC-D2-05": { g: c => c.canTimeout(), a: c => { c.e3code = "E304"; c.raise("E304"); }, via: "EC-D4-03" },
    "AC-D2-06": { g: c => !!(c.cls("error") || c.cls("emergency") || c.nrFault()) || c.evError(), a: c => { c.e3code = c.nrFault() || c.cls("emergency") || c.cls("error") || "E307"; if (c.e3code === "E307") c.code("E307"); },
                  via: c => FAULT[c.e3code].cls === "emergency" ? "EC-D4-04" : "EC-D4-03" },
    // D3
    "AC-D3-01": { a: c => { if (c.hm(c.loopT) >= K.LOOP) { c.loopT += K.LOOP; c.loop(); } } },
    "AC-D3-02": { g: c => c.sim.w.vChg >= (c.v500("dc_output_voltage_target_parameter") || 999) - 0.3, a: c => { c.pw.ctrl = 2; } },
    "AC-D3-03": { g: c => c.v(0x502, "ev_voltage_control_option") === 1, a: c => { c.tx.vco = 1; } },
    "AC-D3-04": { g: c => c.derate.lim < K.I - 0.05, a: () => {} },
    "AC-D3-05": { a: c => {} },
    "AC-D3-06": { g: c => c.v500("ev_charging_stop_control") === 1 || c.v500("ev_charging_enabled") === 0, via: "EC-D4-01" },
    "AC-D3-07": { g: c => c.app.stop, a: c => { c.app.stop = false; c.userStopT = c.app.stopT; c.code("I601"); }, via: "EC-D4-02" },
    "AC-D3-08": { g: c => { const w = c.sim.w; c.eocT = w.iOut < 1 && w.vChg >= 60 ? (c.eocT ?? c.sim.t) : undefined; return c.eocT !== undefined && c.hm(c.eocT) >= 60000; }, a: c => { c.eoc = true; c.userStopT = c.sim.t; }, via: "EC-D4-02" },
    "AC-D3-09": { g: c => c.canTimeout(), a: c => { c.e3code = "E304"; c.raise("E304"); c.canLoss = true; c.mErr = { t: Math.max(...[0x500, 0x501, 0x503, 0x505].map(id => c.rxT[id] || 0)) + K.CANTO }; }, via: "EC-D4-03" },
    "AC-D3-10": { g: c => c.evError(), a: c => { c.e3code = "E307"; c.code("E307"); }, via: "EC-D4-03" },
    "AC-D3-11": { g: c => !!c.cls("error"), a: c => { c.e3code = c.cls("error"); }, via: "EC-D4-03" },
    "AC-D3-12": { g: c => !!c.cls("emergency"), a: c => { c.e3code = c.cls("emergency"); }, via: "EC-D4-04" },
    "AC-D3-13": { g: c => !!c.nrFault(), a: c => { c.e3code = c.nrFault(); }, via: c => FAULT[c.e3code].cls === "emergency" ? "EC-D4-04" : "EC-D4-03" },
    // PAUSE
    "AC-PAUSE-01": { a: c => { c.outputOff(); Object.assign(c.tx, { auth: 2, disable: 1, status: 0, ready: 0, stopCtl: 0, safe: 1, cse: 0, incompat: 1 }); } },
    "AC-PAUSE-02": { g: c => c.silent(), a: c => { c.back = null; } },
    "AC-PAUSE-03": { g: c => fresh500(c), a: c => { if (!c.back) c.back = { t: c.sim.t }; } },
    "AC-PAUSE-04": { g: c => c.back && c.compat() === true && c.vin() === c.sess.vin, a: c => { const lim = c.v500("dc_output_voltage_limit_parameter"), bv = c.v(0x505, "battery_voltage");
                     Object.assign(c.tx, { incompat: 0, confLim: lim, iAdv: Math.floor(Math.min(K.I, K.P / (bv || lim)) * 10) / 10 }); }, via: "EC-B3-02" },
    "AC-PAUSE-05": { g: c => c.back && c.compat() === true && ((c.vin() && c.vin() !== c.sess.vin) || c.hm(c.back.t) >= K.VINWAIT),
                     a: c => { const lim = c.v500("dc_output_voltage_limit_parameter"), bv = c.v(0x505, "battery_voltage"); Object.assign(c.tx, { incompat: 0, confLim: lim, iAdv: Math.floor(Math.min(K.I, K.P / (bv || lim)) * 10) / 10 }); }, via: "EC-B2A-02" },
    "AC-PAUSE-06": { g: c => c.back && c.compat() === false && c.hm(c.back.t) >= K.HS, a: c => { c.att = { incompat: true }; }, via: "EC-A-03" },
    "AC-PAUSE-07": { g: c => c.sim.t >= c.sess.resumeUntil, via: "EC-A-06" },
    "AC-PAUSE-08": { g: c => c.supplyFault() || c.tempFault(), a: () => {} },
    // D4
    "AC-D4-01": { g: c => c.sim.w.iOut < 1 && (c.pw.relays || c.d4.open === undefined), a: c => { c.pw.relays = false; c.pw.en = false; c.pw.opReq = 2; c.tx.status = 0; c.tx.ready = 0; c.d4.open = c.sim.t; } },
    "AC-D4-02": { g: c => !c.pw.relays && c.sim.w.vConn <= 60 && c.sim.w.iOut < 1, a: c => { c.tx.safe = 1; } },
    "AC-D4-03": { g: c => c.d4.open !== undefined && c.hm(c.d4.open) >= 500 && c.sim.w.vConn > 60 && c.sim.w.evCont && Math.abs(c.sim.w.vChg - c.sim.w.vConn) <= 10 && c.sim.w.inj.weld,
                  a: c => { c.raise("E212"); }, via: "EC-SHUTDOWN-01" },
    "AC-D4-04": { g: c => c.d4.open !== undefined && c.tx.safe && ["end of charge", "user stop"].includes(c.d4.cause), via: "EC-E1-01" },
    "AC-D4-05": { g: c => c.d4.open !== undefined && c.tx.safe && c.d4.cause === "scooter" && c.hm(c.d4.open) >= K.SILENT && c.age(0x500) < 200, via: "EC-E1-01" },
    "AC-D4-06": { g: c => c.d4.open !== undefined && c.d4.cause === "scooter" && c.silent() && (c.rx[0x501] || {}).battery_soc < 100 && !c.evError(), via: "EC-PAUSE-01" },
    "AC-D4-09": { g: c => c.d4.open !== undefined && c.d4.cause === "scooter" && c.silent() && ((c.rx[0x501] || {}).battery_soc >= 100 || c.evError()),
                  a: c => { if (c.evError()) c.code("E307", "logged at session end"); c.closeSession("scooter ended – CAN off"); }, via: "EC-A-02" },
    "AC-D4-07": { g: c => c.d4.open !== undefined && ["error", "emergency"].includes(c.d4.cause) && !c.nrFault() && c.sim.w.iOut < 1, via: "EC-E3-01" },
    "AC-D4-08": { g: c => c.d4.open !== undefined && !!c.nrFault() && c.sim.w.iOut < 1, via: "EC-SHUTDOWN-01" },
    // E1
    "AC-E1-01": { a: c => { c.outputOff(); c.pw.ctrl = 3; } },
    "AC-E1-02": { g: c => c.silent(), via: "EC-A-02" },
    "AC-E1-03": { g: c => { const en = c.v500("ev_charging_enabled"), up = c.prevEn === 0 && en === 1 && c.v500("ev_charging_stop_control") === 0; c.prevEn = en ?? c.prevEn; return up; }, via: "EC-D1-02" },
    "AC-E1-04": { g: c => c.supplyFault() || c.tempFault(), a: () => {} },
    // E3
    "AC-E3-01": { a: c => { c.outputOff(); Object.assign(c.tx, { status: 0, ready: 0, disable: 1 }); if (c.sim.w.iOut < 1 && c.sim.w.vConn <= 60) c.tx.safe = 1;
                            const k = c.e3code; c.e3clear = !k || !FAULT[k] || !FAULT[k].clr || FAULT[k].clr(c); } },
    "AC-E3-02": { g: c => c.e3clear && fresh500(c) && c.rxT[0x500] > c.tE && c.rxT[0x503] > c.tE && c.v503("ev_connector_latch_status") === 1 && (!c.sess || c.sess.rec < 3) && !c.evError(),
                  a: c => { if (c.e3code) c.clear(c.e3code); c.e3code = null; c.canLoss = false; }, via: "EC-B4-02" },
    "AC-E3-03": { g: c => c.e3clear && c.sess && c.sess.rec >= 3, a: c => { if (!c.e3stuck) { c.e3stuck = true; c.sim.ev("3 recoveries used: staying in E3 until the scooter leaves (SES-009)"); } } },
    "AC-E3-04": { g: c => c.silent() && c.canLoss && c.sess && c.sess.vin, a: c => { c.canLoss = false; }, via: "EC-PAUSE-02" },
    "AC-E3-05": { g: c => c.silent(), a: c => { c.faults = {}; c.e3stuck = false; }, via: "EC-A-02" },
    "AC-E3-06": { g: c => !!c.nrFault(), via: "EC-SHUTDOWN-01" },
    // SHUTDOWN
    "AC-SHUTDOWN-01": { a: c => { c.outputOff(); c.pw.opReq = 3; Object.assign(c.tx, { cse: 1, stopCtl: 1, status: 0, ready: 0, disable: 1 }); } },
    "AC-SHUTDOWN-02": { g: c => !!c.faults.E212 && c.sim.w.vConn > 60, a: c => { c.tx.safe = 0; } },
    "AC-SHUTDOWN-03": { g: () => false, via: "EC-INIT-01" },          // a power cycle: handled by the mains switch (Power OFF → EC-INIT-01)
    "AC-SHUTDOWN-04": { g: c => c.app.service && !!c.nvm.svc, a: c => { c.app.service = false; }, via: "EC-INIT-02" },
    "AC-SHUTDOWN-05": { g: c => c.app.button, a: c => { c.app.button = false; c.sim.ev(`Button: fault ${c.lastCode}`); } },
  };
  Charger.prototype.holdActive = function () { return !!(this.hold && !this.hold.override && this.sim.t < this.hold.until); };
  for (const id in AC) if (!AC[id].g) AC[id].g = () => true;

  // binding check: every table row has code and every code has a table row (the simulator is the executable form of the States sheet)
  function binding() {
    const out = [];
    for (const r of TABLE.conditions || []) {
      const code = r.kind === "Entry condition" ? EC[r.id] : AC[r.id];
      if (!code) out.push(`${r.id}: no code`);
      if (r.kind === "Action condition" && r.next_state !== "Stay") {
        const tv = (r.enters_via || "").split("/").map(s => s.trim()).filter(Boolean), via = AC[r.id] && AC[r.id].via;
        if (typeof via === "string" && !tv.includes(via)) out.push(`${r.id}: code enters ${via}, table says ${r.enters_via}`);
        if (typeof via === "function" && tv.length < 2) out.push(`${r.id}: code chooses the entry condition, table names one`);
      }
    }
    for (const id in EC) if (!ROW[id]) out.push(`${id}: code without table row`);
    for (const id in AC) if (!ROW[id]) out.push(`${id}: code without table row`);
    return out;
  }

  // ------------------------------------------------------------------ scooter (EV) model: IR-01
  class Scooter {
    constructor(sim, o) { this.sim = sim; this.key = "A"; this.k = false; this.st = "OFF"; this.t0 = 0; this.can = false; this.c = {}; this.cT = {}; this.inj = {};
                          this.en = 0; this.stop = 0; this.iReq = 0; this.mute = 0; this.canStart = -1e9; this.sleepAfterDone = o.sleepAfterDone ?? 0; }
    get car() { return SCOOTERS[this.key]; }
    rxFrame(fr) { if (!this.can && this.st === "OFF") return; const v = dec(fr.id, fr.d); if (v) { this.c[fr.id] = v; this.cT[fr.id] = fr.t; } }
    cv(id, n) { return this.c[id] ? this.c[id][n] : undefined; }
    go(st) { this.st = st; this.t0 = this.sim.t; }
    plug() { const w = this.sim.w; if (w.plugged) return; w.plugged = true; if (!this.k) this.go("START"); this.sim.ev(`Scooter ${this.key} plugged in`); }
    unplug(force) {
      const w = this.sim.w; if (!w.plugged) return false;
      if (w.latch && !force) { this.sim.ev("Unplug refused: the connector is latched (turn the key ON)"); return false; }
      w.plugged = false; w.latch = false; this.can = false; this.go("OFF"); this.en = 0; this.stop = 0; this.iReq = 0;
      if (force) { this.sim.ev("Connector forced out under load"); setTimeoutSim(this.sim, 15, () => { w.evCont = false; }); } else w.evCont = false;
      this.sim.ev(`Scooter ${this.key} unplugged`); return true;
    }
    keyOn() { if (this.k) return; this.k = true; this.sim.ev("Key ON");
              if (["CHG", "PRE", "STOP"].includes(this.st)) { this.stop = 1; this.stopWhy = "key"; this.go("STOP"); } else if (this.can) { this.stop = 1; this.go("KEYOFFCAN"); } }
    keyOff() { if (!this.k) return; this.k = false; this.sim.ev("Key OFF"); if (this.sim.w.plugged && !this.can) this.go("START"); }
    step() {
      const S = this.sim, w = S.w, t = S.t, p = w.pack, c508 = this.c[0x508] || {}, c509 = this.c[0x509] || {};
      if (this.mute && t >= this.mute) { this.mute = 0; this.canStart = t; this.sim.ev("Scooter CAN back (VIN re-sent, IR-01)"); }
      const dt = t - this.t0;
      switch (this.st) {
        case "OFF": break;
        case "START": if (dt >= 300) { this.can = true; this.canStart = t; this.en = 0; this.stop = 0; this.iReq = 0; this.c = {}; this.go("HS"); } break;
        case "HS": if (c508.ev_authentication_status === 2 && t - this.canStart >= 1100 && this.cT[0x508] > this.canStart) this.go("LATCH"); break;
        case "LATCH": if (w.latch) { this.go("EN"); break; } if (!this.inj.noLatch && dt >= 300) { w.latch = true; this.go("EN"); } break;
        case "EN": if (!w.latch) { this.go("LATCH"); break; } if (dt >= 200 && !this.inj.noPerm) { this.en = 1; this.go("WREADY"); } break;
        case "WREADY": if (w.evCont && w.iOut < 1) w.evCont = false; if (c508.ev_supply_equipment_ready === 1 && c508.evse_charging_disable === 0) this.go("PRE"); if (!w.latch) this.go("LATCH"); break;
        case "PRE": {
          const vb = w.vBat(0);
          if (c509.dc_output_voltage !== undefined && Math.abs(c509.dc_output_voltage - vb) <= 5) { if (dt >= 50) { w.evCont = true; this.iReq = p.iBms; this.go("CHG"); } } else this.t0 = t;
          if (c508.ev_supply_equipment_ready === 0) this.go("WREADY");
          break;
        }
        case "CHG": {
          this.iReq = p.iBms;
          const full = w.soc >= 0.995 && w.iOut < p.iTerm;
          this.fullT = full ? (this.fullT ?? t) : undefined;
          if (this.fullT !== undefined && t - this.fullT >= 10000) { this.stop = 1; this.stopWhy = "full"; this.go("STOP"); }
          if (c508.ev_supply_equipment_ready === 0 && t - this.t0 > 300) { if (w.iOut < 1) w.evCont = false; this.iReq = 0; this.go("WREADY"); }
          break;
        }
        case "STOP":
          this.iReq = 0;
          if ((c509.dc_output_current ?? 99) < 1 || w.iOut < 1) {
            if (w.evCont) w.evCont = false;
            this.en = 0;
            if (this.stopWhy === "key") { w.latch = false; this.go("KEYOFFCAN"); } else { this.stop = 0; this.go("DONE"); }
          }
          break;
        case "KEYOFFCAN": if (w.latch) w.latch = false; if (dt >= 300) { this.can = false; this.en = 0; this.stop = 0; this.go("KEY"); this.sim.ev("Scooter CAN off (key ON)"); } break;
        case "KEY": break;
        case "DONE": if (this.sleepAfterDone && dt >= this.sleepAfterDone) { this.can = false; this.go("SLEEP"); this.sim.ev("Scooter BMS asleep (CAN off), connector still latched"); } break;
        case "SLEEP": break;
      }
    }
    tx(t) {
      if (!this.can || this.mute || this.sim.live && this.sim.live.role !== "EV") return;
      const w = this.sim.w, p = w.pack, I = this.inj, ph = t % 100, s = t % 1000, B = this.sim.bus;
      if (ph === 50) {
        B.send("EV", 0x500, enc(0x500, { energy_transfer_system_error: I.bmsErr ? 1 : 0, ev_charging_enabled: this.en, ev_charging_position: I.wrongPos ? 1 : 0,
             ev_charging_stop_control: this.stop, wait_request_to_delay_energy_transfer: I.delay ? 1 : 0, digital_communication_toggle: 0,
             requested_dc_output_current: this.iReq, dc_output_voltage_target_parameter: p.vCv, dc_output_voltage_limit_parameter: I.vlim ? 130 : p.vLim }));
        B.send("EV", 0x501, enc(0x501, { control_protocol_number: I.proto ? 2 : 1, battery_soc: this.socRep ?? Math.floor(w.soc * 100), maximum_charging_time: 600,
             estimated_charging_time: Math.round((1 - w.soc) * p.Q / 14 * 60) }));
        B.send("EV", 0x502, enc(0x502, { ev_voltage_control_option: this.sim.o.vco ? 1 : 0 }));
        B.send("EV", 0x503, enc(0x503, { requested_charging_mode: I.ac ? 0 : 1, ev_connector_latch_status: w.latch ? 1 : 0, ev_charging_error: I.bmsErr ? 1 : 0 }));
        B.send("EV", 0x505, enc(0x505, { battery_voltage: w.vBat(w.evCont ? w.iOut : 0), battery_current: Math.max(0, w.evCont ? w.iOut : 0) }));
      }
      if (s === 60) {
        const car = this.car;
        B.send("EV", 0x580, enc(0x580, { ev_id_low: car.id.slice(0, 8) })); B.send("EV", 0x581, enc(0x581, { ev_id_high: car.id.slice(8) }));
        B.send("EV", 0x582, enc(0x582, { ev_protocol_id_low: EV_PROT.slice(0, 8) })); B.send("EV", 0x583, enc(0x583, { ev_protocol_id_high: EV_PROT.slice(8) }));
        if ((this.c[0x508] || {}).ev_authentication_status !== 2 || t - this.canStart < 1100) {
          B.send("EV", 0x588, enc(0x588, { ev_vin_wmi: car.vin.slice(0, 3) })); B.send("EV", 0x589, enc(0x589, { ev_vin_vds: car.vin.slice(3, 9) }));
          B.send("EV", 0x58A, enc(0x58A, { ev_vin_vis: car.vin.slice(9) }));
        }
      }
    }
  }
  function setTimeoutSim(sim, ms, f) { sim.timers.push({ t: sim.t + ms, f }); }

  // ------------------------------------------------------------------ simulation
  class Sim {
    constructor(o = {}) {
      this.o = Object.assign({ pack: "lfp", soc0: 0.2, ambient: 25, vco: false }, o);
      this.K = Object.assign({}, K, o.K || {}); this.t = 0; this.dt = 1; this.timers = []; this.rules = []; this.events = []; this.sessions = []; this.meas = []; this.states = [];
      this.hist = { t: [], v: [], i: [], soc: [], p: [], th: [] }; this.histDt = o.histDt || 1000;
      this.w = new World(this, this.o); this.bus = new Bus(this); this.c = new Charger(this); this.e = new Scooter(this, this.o);
      if (o.scooter) this.e.key = o.scooter;
      this.c.powerOn();
    }
    ev(txt, code) { this.events.push({ t: this.t, st: this.c.st, txt, code }); if (this.events.length > 5000) this.events.shift(); }
    rule(id, from, to, via) { const r = ROW[id.split(" ")[0]] || {}; this.rules.push({ t: this.t, id, from, to, via, cls: r.priority_class || "", rank: r.rank, kind: r.kind || "" });
                              if (this.rules.length > 8000) this.rules.shift(); }
    stateChange(st, why) { this.states.push({ t: this.t, st, why }); if (this.states.length > 4000) this.states.shift(); }
    measure(name, val, lim) { this.meas.push({ t: this.t, name, val: Math.round(val * 10) / 10, lim: Math.round(lim * 10) / 10, ok: val <= lim + 1e-9 }); }
    step() {
      const t = ++this.t;
      if (this.timers.length) { const due = this.timers.filter(x => x.t <= t); this.timers = this.timers.filter(x => x.t > t); due.forEach(x => x.f()); }
      this.w.step(this.dt);
      const role = this.live && this.live.role;
      if (role === "EVSE") this.w.benchEV(this.c);          // live CAN, charger simulated: the real scooter is the load
      if (role !== "EVSE" && role !== "MON") this.e.step();
      if (role !== "EV" && role !== "MON") this.c.step();
      const c = this.c;
      if (c.alive && c.can && (!this.live || this.live.role === "EVSE")) {
        if (t % 100 === 0) this.txCharger(t);
        if (t % 1000 === 10) {
          this.bus.send("EVSE", 0x584, enc(0x584, { evse_id_low: CHG_ID.slice(0, 8) })); this.bus.send("EVSE", 0x585, enc(0x585, { evse_id_high: CHG_ID.slice(8) }));
          this.bus.send("EVSE", 0x586, enc(0x586, { evse_protocol_id_low: CHG_PROT.slice(0, 8) })); this.bus.send("EVSE", 0x587, enc(0x587, { evse_protocol_id_high: CHG_PROT.slice(8) }));
        }
      }
      this.e.tx(t);
      if (t % this.histDt === 0) { const h = this.hist, w = this.w; h.t.push(t); h.v.push(w.vConn); h.i.push(w.iOut); h.soc.push(w.soc * 100); h.p.push(w.vChg * w.iOut); h.th.push(w.Ths);
                                   if (h.t.length > 20000) for (const k in h) h[k].splice(0, 5000); }
    }
    txCharger(t) {
      const c = this.c, x = c.tx, b = c.bits || {}, w = this.w;
      this.bus.send("EVSE", 0x508, enc(0x508, { charging_system_error: x.cse, ev_supply_equipment_malfunction: x.mal, ev_incompatibility: x.incompat, wait_for_authentication: x.waitAuth,
        ev_authentication_status: x.auth, ev_supply_equipment_stop_control: x.stopCtl, ev_supply_equipment_status: x.status, ev_supply_equipment_ready: x.ready,
        waiting_state_before_charging_start: 0, evse_charging_disable: x.disable, digital_communication_toggle: 0, request_to_unlock_latch: x.unlock,
        rated_dc_output_voltage: K.V, available_dc_output_current: x.iAdv, confirmed_dc_output_voltage_limit: x.confLim === null ? 6553.5 : x.confLim }));
      this.bus.send("EVSE", 0x509, enc(0x509, { control_protocol_number: 1, available_dc_output_power: K.P, dc_output_voltage: w.vConn, dc_output_current: Math.max(0, w.iOut),
        remaining_charging_time: x.status ? c.remain() : 65535 }));
      this.bus.send("EVSE", 0x510, enc(0x510, { se_voltage_control_option: x.vco }));
      this.bus.send("EVSE", 0x50A, enc(0x50A, Object.assign({ ac_charging_capability: 0, dc_charging_capability: 1, safe_to_unlatch_connector: x.safe, charging_mode: 0,
        short_circuit_detected: c.bitsSc || b.short_circuit_detected || 0 }, b)));
      if (c.flagT && !c.flagT.sent) { c.flagT.sent = true; this.measure(`TB-17 Fault flag ${c.flagT.code} on the bus`, t - c.flagT.t, 120); }
      if (c.mErr && c.mErr.fall === undefined && c.st === "D4") { c.mErr.fall = t; }
    }
    run(ms) { const end = this.t + ms; while (this.t < end) this.step(); }
    until(pred, max) { const end = this.t + max; while (this.t < end) { this.step(); if (pred(this)) return this.t; } return -1; }
    // ---------- user and test inputs
    plug() { this.e.plug(); } unplug(force) { return this.e.unplug(force); }
    keyOn() { this.e.keyOn(); } keyOff() { this.e.keyOff(); }
    setScooter(k) { if (this.w.plugged) return false; this.e.key = k; return true; }
    mains(v) { this.w.mainsV = v; }
    mainsSwitch(on) { const w = this.w; if (on === w.mainsOn) return; w.mainsOn = on; this.ev(on ? "Mains ON" : "Mains OFF (power cut)"); if (on) this.c.powerOn(); else this.c.powerLoss(); }
    ambient(T) { this.w.amb = T; }
    inject(k, on) { const w = this.w, e = this.e;
      if (["bmsErr", "ac", "vlim", "proto", "noLatch", "noPerm", "wrongPos", "delay"].includes(k)) e.inj[k] = on;
      else if (k === "canDrop") { e.mute = this.t + 2000; this.ev("Scooter CAN dropout for 2 s"); }
      else if (k === "forceOut") e.unplug(true);
      else if (k === "watchdog") { this.c.nvm.wdog.push(this.t); this.c.code("E501", "controller reset"); this.c.alive = false; this.w.relays = false; setTimeoutSim(this, 100, () => { this.c.powerOn(); }); }
      else { w.inj[k] = on ? (k === "ovRun" ? this.t : true) : false; if (!on && k === "weld") w.weldOnce = false; }
      this.ev(`${on ? "Inject" : "Clear"}: ${k}`); }
    app(cmd, arg) { const c = this.c; c.appT = this.t;
      if (cmd === "approve") { c.app.decision = "approve"; c.app.pair = !!arg; } else if (cmd === "refuse") c.app.decision = "refuse";
      else if (cmd === "startNow") c.app.startNow = true; else if (cmd === "stop") { c.app.stop = true; c.app.stopT = this.t; }
      else if (cmd === "schedule") c.hold = { until: this.t + arg, override: false }; else if (cmd === "disable") c.app.unav = "disabled"; else if (cmd === "enable") c.app.unav = null;
      else if (cmd === "update") c.app.unav = "update"; else if (cmd === "service") c.app.service = true; else if (cmd === "button") { c.app.button = true; if (c.st === "D3") { c.app.stop = true; c.app.stopT = this.t + 50; } if (c.st === "B4") c.app.startNow = true; }
      this.ev(`App / button: ${cmd}`); }
  }

  // ------------------------------------------------------------------ scenarios: executable test cases (reference vectors)
  const MIN = 60000;
  const fired = (s, id) => s.rules.some(r => r.id === id || r.via === id);
  const SC = [
    { id: "S01", title: "Power-on and standby frames (charger transmits first)", tc: "TC-STM-01", fn: (s, ck) => {
        s.run(1400); ck("INIT: no CAN during the self-test", s.bus.n === 0);
        s.run(400); ck("A after the self-test", s.c.st === "A");
        s.run(1000); const f = s.bus.lastBy[0x508], v = f && dec(0x508, f.d);
        ck("508H standby: ev_incompatibility = 1, evse_charging_disable = 1, available 20.0 A", v && v.ev_incompatibility === 1 && v.evse_charging_disable === 1 && v.available_dc_output_current === 20);
        const p = dec(0x509, s.bus.lastBy[0x509].d); ck("509H available_dc_output_power = 750 W", p.available_dc_output_power === 750); } },
    { id: "S02", title: "Plug in, authenticate (paired VIN), charge, end of charge, stays latched, key ON → A", tc: "TC-STM-08", o: { soc0: 0.985 }, fn: (s, ck) => {
        s.run(2000); s.plug();
        ck("Reaches D3 (charging)", s.until(x => x.c.st === "D3", 20000) > 0);
        ck("Path B1 → B2 → B2A → B3 → B4 → D1 → D2 → D3", ["B1", "B2", "B2A", "B3", "B4", "D1", "D2", "D3"].every(st => s.states.some(x => x.st === st)));
        ck("Ends in E1 (complete)", s.until(x => x.c.st === "E1", 40 * MIN) > 0);
        s.run(5000); ck("E1: request_to_unlock_latch = 0 and connector still latched", s.c.tx.unlock === 0 && s.w.latch);
        ck("Normal stop timing within the budget", s.meas.filter(m => m.name.startsWith("TB-0")).every(m => m.ok) && s.meas.some(m => m.name.startsWith("TB-03")));
        s.keyOn(); ck("Key ON → scooter unlatches, CAN off → A", s.until(x => x.c.st === "A", 5000) > 0 && !s.w.latch); } },
    { id: "S03", title: "Key-ON pause and resume with the same VIN (no re-authentication)", tc: "TC-SES-01", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(5000);
        s.keyOn(); ck("PAUSE after key ON", s.until(x => x.c.st === "PAUSE", 5000) > 0);
        ck("Scooter stop handled at 200 A/s, start ≤ 30 ms", s.meas.some(m => m.name.startsWith("TB-03") && m.ok));
        s.run(20000); s.keyOff();
        ck("Resumes through B3 (same VIN)", s.until(x => x.c.st === "B3", 6000) > 0 && fired(s, "AC-PAUSE-04"));
        ck("Charging again", s.until(x => x.c.st === "D3", 15000) > 0);
        ck("No new authentication (no EC-B2A rows after the pause)", !s.rules.filter(r => r.t > 30000).some(r => r.id.startsWith("EC-B2A"))); } },
    { id: "S04", title: "Pause, then a different scooter is plugged in → new session (I606)", tc: "TC-SES-01", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(3000);
        s.keyOn(); s.until(x => x.c.st === "PAUSE", 5000); s.run(2000); s.unplug(); s.setScooter("B"); s.e.k = false; s.plug();
        ck("New session from B2A (I606)", s.until(x => x.c.st === "B2A", 8000) > 0 && s.events.some(e => e.code === "I606"));
        ck("Unknown VIN waits for approval", s.until(x => !!x.c.app.pending, 3000) > 0);
        s.app("approve", true); ck("Approved → charging", s.until(x => x.c.st === "D3", 15000) > 0); } },
    { id: "S05", title: "Pause window expires (10 min) → A", tc: "TC-SES-01", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.keyOn(); s.until(x => x.c.st === "PAUSE", 5000);
        ck("Stays in PAUSE while the scooter is silent", (s.run(5 * MIN), s.c.st === "PAUSE"));
        ck("A after the 10 min window", s.until(x => x.c.st === "A", 6 * MIN) > 0 && s.sessions.some(x => x.why === "paused – not resumed")); } },
    { id: "S06", title: "Unknown VIN refused by the owner → I603, connection blocked", tc: "TC-STM-03", o: { scooter: "B" }, fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => !!x.c.app.pending, 10000); s.app("refuse");
        ck("A with ev_authentication_status = 1 (I603)", s.until(x => x.c.st === "A", 2000) > 0 && s.c.tx.auth === 1 && s.events.some(e => e.code === "I603"));
        s.run(5000); ck("No new attempt while the scooter stays", s.c.st === "A" && s.c.conn.blocked); } },
    { id: "S07", title: "Scooter asks for AC charging → E306, 3 failed attempts, blocked", tc: "TC-STM-02", fn: (s, ck) => {
        s.inject("ac", true); s.run(2000); s.plug(); s.run(30000);
        ck("Never past B2", !s.states.some(x => ["B2A", "B3", "D1"].includes(x.st)));
        ck("E306 logged, ev_authentication_status never 1", s.events.some(e => e.code === "E306") && !s.bus.tr.some(f => f.id === 0x508 && dec(0x508, f.d).ev_authentication_status === 1));
        ck("Blocked after 3 failed attempts", s.c.conn.blocked && s.c.conn.failed === 3); } },
    { id: "S08", title: "Latch never reported → E309", tc: "TC-STM-04", fn: (s, ck) => {
        s.inject("noLatch", true); s.run(2000); s.plug();
        ck("E309 after 5 s in B3", s.until(x => x.events.some(e => e.code === "E309"), 20000) > 0); } },
    { id: "S09", title: "No permission for 60 s → unlock request (I604)", tc: "TC-STM-04", fn: (s, ck) => {
        s.inject("noPerm", true); s.run(2000); s.plug(); s.until(x => x.c.st === "B4", 10000);
        ck("I604 and request_to_unlock_latch = 1 after 60 s", s.until(x => x.c.tx.unlock === 1, 65000) > 0); } },
    { id: "S10", title: "Short circuit in the cable: 3 failed D1 tests → SHUTDOWN (E207)", tc: "TC-STM-05", fn: (s, ck) => {
        s.inject("short", true); s.run(2000); s.plug();
        ck("SHUTDOWN", s.until(x => x.c.st === "SHUTDOWN", 30000) > 0);
        s.run(200); ck("50AH short_circuit_detected = 1", dec(0x50A, s.bus.lastBy[0x50A].d).short_circuit_detected === 1);
        ck("Never energised (no D2)", !s.states.some(x => x.st === "D2")); } },
    { id: "S11", title: "Mains undervoltage during charging → E103, E3, recovery to D3", tc: "TC-FLT-01", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(3000);
        s.mains(170); ck("E103 error shutdown → E3", s.until(x => x.c.st === "E3", 3000) > 0 && s.events.some(e => e.code === "E103"));
        s.mains(230); ck("Recovers through B4 after 10 s in range", s.until(x => x.c.st === "B4", 15000) > 0);
        ck("Charging again", s.until(x => x.c.st === "D3", 15000) > 0); } },
    { id: "S12", title: "Scooter CAN dropout in D3 → E304 → PAUSE → resume", tc: "TC-SES-01", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(3000);
        s.inject("canDrop", true); ck("E304 after 1 s", s.until(x => x.events.some(e => e.code === "E304"), 2000) > 0);
        const back = s.until(x => x.c.st === "D3", 20000);
        ck("Resumed without a new session", back > 0 && (fired(s, "AC-PAUSE-04") || fired(s, "AC-E3-02")) && s.sessions.length === 0); } },
    { id: "S13", title: "Connector forced out under load → current collapse, < 1 A within 30 ms", tc: "TC-FLT-01", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(5000);
        s.inject("forceOut", true); s.run(1500);
        ck("E308 emergency", s.events.some(e => e.code === "E308"));
        const m = s.meas.find(x => x.name.startsWith("Emergency")); ck("Output < 1 A within 30 ms", m && m.ok);
        ck("Back to idle: D4 → E3 → A once the scooter is gone", s.until(x => x.c.st === "A", 5000) > 0 && s.states.map(x => x.st).join(" ").includes("D4 E3 A")); } },
    { id: "S14", title: "Power cut while charging → restart → PAUSE → resume", tc: "TC-STM-10", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(5000);
        s.mainsSwitch(false); s.run(3000); s.mainsSwitch(true);
        ck("PAUSE after the restart (session restored)", s.until(x => x.c.st === "PAUSE", 5000) > 0);
        ck("Charging again", s.until(x => x.c.st === "D3", 25000) > 0); } },
    { id: "S15", title: "Scheduled start and start-now button", tc: "TC-SES-02", fn: (s, ck) => {
        s.app("schedule", 5 * MIN); s.run(2000); s.plug();
        ck("Holds in B4 (Scheduled)", s.until(x => x.c.st === "B4", 10000) > 0 && (s.run(30000), s.c.st === "B4"));
        s.app("startNow"); ck("Start now → D3", s.until(x => x.c.st === "D3", 10000) > 0); } },
    { id: "S16", title: "Relay weld → found by the D1 pre-check → SHUTDOWN (E212)", tc: "TC-STM-10", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.inject("weld", true); s.run(2000);
        s.keyOn(); s.until(x => x.c.st === "PAUSE", 6000); s.run(2000); s.keyOff();
        ck("E212 → SHUTDOWN", s.until(x => x.c.st === "SHUTDOWN", 20000) > 0 && s.events.some(e => e.code === "E212"));
        ck("Service cause kept over a power cycle", (s.mainsSwitch(false), s.run(500), s.mainsSwitch(true), s.run(4000), s.c.st === "SHUTDOWN")); } },
    { id: "S17", title: "High ambient: heatsink derating, ≤ 1 change of available current per 20 s", tc: "TC-STM-07", o: { ambient: 48, soc0: 0.2 }, fn: (s, ck) => {
        s.w.Ths = 79; s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(12 * MIN);
        const adv = s.bus.tr.filter(f => f.id === 0x508).map(f => [f.t, dec(0x508, f.d).available_dc_output_current]);
        const ch = adv.filter((x, i) => i && x[1] !== adv[i - 1][1]).map(x => x[0]);
        ck("Derating active", s.c.derate.lim < 20);
        ck("Changes at least 20 s apart (DCO-021)", ch.every((t, i) => !i || t - ch[i - 1] >= 20000)); } },
    { id: "S18", title: "Key ON while the scooter reports 100 % during ramp-down → idle (AC-D4-09)", tc: "TC-STM-08", fn: (s, ck) => {
        s.run(2000); s.plug(); s.until(x => x.c.st === "D3", 20000); s.run(5000); s.e.socRep = 100; s.keyOn();
        ck("Ramp-down (D4)", s.until(x => x.c.st === "D4", 1000) > 0);
        ck("Idle (A) within 3 s, through AC-D4-09", s.until(x => x.c.st === "A", 3000) > 0 && fired(s, "AC-D4-09"));
        ck("Session closed, not paused", s.sessions.length === 1 && s.sessions[0].why === "scooter ended – CAN off" && !s.states.some(x => x.st === "PAUSE")); } },
    { id: "S19", title: "Every way out of ramp-down ends in idle (stop-case matrix)", tc: "TC-STM-08", fn: (s, ck) => {
        const mk = () => { const x = new Sim({ histDt: 60000 }); x.run(2000); x.plug(); x.until(y => y.c.st === "D3", 20000); x.run(3000); return x; };
        const idle = (x, ms) => x.until(y => y.c.st === "A", ms) > 0;
        let x = mk(); x.app("stop"); x.run(20000); x.keyOn(); ck("App stop → E1 → key ON → A", idle(x, 5000) && x.states.map(y => y.st).join(" ").includes("D4 E1 A"));
        x = mk(); x.app("button"); x.run(20000); x.keyOn(); ck("Button stop → E1 → key ON → A", idle(x, 5000) && x.states.map(y => y.st).join(" ").includes("D4 E1 A"));
        x = mk(); x.keyOn(); ck("Key ON below 100 % → PAUSE → A when the window ends", idle(x, x.K.RESUME + 10000) && x.states.map(y => y.st).join(" ").includes("D4 PAUSE A"));
        x = mk(); x.mains(170); x.run(15000); x.keyOn(); ck("Error (mains low) → E3 → key ON → A", idle(x, 5000) && x.states.map(y => y.st).join(" ").includes("D4 E3 A"));
        x = mk(); x.inject("forceOut", true); ck("Pulled out under load → E3 → A", idle(x, 5000) && x.states.map(y => y.st).join(" ").includes("D4 E3 A"));
        x = mk(); x.e.socRep = 100; x.keyOn(); ck("Key ON at 100 % → A (AC-D4-09)", idle(x, 5000) && x.states.map(y => y.st).join(" ").includes("D4 A"));
        x = mk(); x.e.mute = x.t + 99 * MIN; ck("CAN lost for good → E3 → PAUSE → A", idle(x, x.K.RESUME + 10000) && x.states.map(y => y.st).join(" ").includes("D4 E3 PAUSE A"));
        s.run(1); } },
    { id: "S20", title: "Fault during the D1 tests → E3 → recovers → charging (AC-D1-10)", tc: "TC-FLT-01", fn: (s, ck) => {
        s.run(2000); s.plug(); ck("Reaches the D1 tests", s.until(x => x.c.st === "D1", 20000) > 0);
        s.inject("link", true); ck("Power-module link lost in D1 → E3 through AC-D1-10", s.until(x => x.c.st === "E3", 1000) > 0 && fired(s, "AC-D1-10"));
        ck("Test voltage off, output ≤ 60 V", s.w.vConn <= 60 && !s.w.relays);
        s.inject("link", false); ck("Link back → B4 → D1 → D3 charging", s.until(x => x.c.st === "D3", 20000) > 0 && s.states.map(x => x.st).join(" ").includes("E3 B4 D1 D2 D3")); } },
    { id: "S21", title: "Supply fault in B4 holds the start; start follows when it clears (AC-B4-11)", tc: "TC-FLT-01", fn: (s, ck) => {
        s.run(2000); s.app("schedule", 300000); s.plug(); ck("Scheduled hold in B4", s.until(x => x.c.st === "B4", 20000) > 0);
        s.mains(170); s.run(2000); ck("E103 raised", !!s.c.faults.E103);
        s.app("startNow"); s.run(5000); ck("Start now pressed: stays in B4 while the fault is active", s.c.st === "B4" && fired(s, "AC-B4-11"));
        s.mains(230); ck("Mains back: D1 starts once E103 clears (10 s above 190 V)", s.until(x => x.c.st === "D1", 20000) > 9000);
        ck("Then charging", s.until(x => x.c.st === "D3", 20000) > 0); } },
  ];
  function runScenario(sc) {
    const s = new Sim(Object.assign({ histDt: 5000 }, sc.o || {})), checks = [];
    const ck = (what, ok) => checks.push({ what, ok: !!ok });
    let err = null; try { sc.fn(s, ck); } catch (e) { err = String(e && e.stack || e); checks.push({ what: "No exception", ok: false }); }
    return { id: sc.id, title: sc.title, tc: sc.tc, pass: checks.length > 0 && checks.every(x => x.ok), checks, err, sim: s };
  }

  return { Sim, SPEC, TABLE, PROT, ERRT, ROW, enc, dec, binding, SCENARIOS: SC, runScenario, PACKS, SCOOTERS, K, VER: "/*VER*/" };
})();
if (typeof module !== "undefined") module.exports = V900C;
