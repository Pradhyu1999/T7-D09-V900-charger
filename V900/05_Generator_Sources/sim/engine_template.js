// V900 ideal CAN session engine (current design, Dec 2026): 750 W, CAN-only detection (no CP, no PP sense), EVSE transmits first,
// key-ON pause and resume (same VIN, no re-authentication), connector stays latched after a full charge until the user turns the key ON.
// Deterministic: simulate(cfg) precomputes the whole session. Byte layout and signal names = DBC LECCS_IS17017-31_V2_V900.dbc
// (Draft IS 17017-31 Version 2, Tables FF.2 / FF.3); the signal table below is generated from that DBC by make_sim.py.
const CANSim = (() => {
  const BIT_S = 2e-6;                     // 500 kbit/s
/*SPEC*/
  const PACKS = {
    lfp: { name: "51.2 V LFP · 16S · 50 Ah · 2.56 kWh", cells: 16, Q: 50, vCv: 58.4, vLim: 60.0, R0: 0.035, R1: 0.045, tau: 90, iTerm: 2.5, iBms: 25,
           ocv: [[0, 2.9], [.05, 3.18], [.1, 3.23], [.2, 3.27], [.3, 3.29], [.4, 3.30], [.5, 3.31], [.6, 3.32], [.7, 3.33], [.8, 3.34], [.9, 3.36], [.95, 3.40], [.98, 3.48], [1, 3.65]],
           evId: "LEVSIM16SLFP50AH" },
    nmc: { name: "72 V NMC · 20S · 50 Ah · 3.6 kWh", cells: 20, Q: 50, vCv: 84.0, vLim: 86.0, R0: 0.05, R1: 0.05, tau: 120, iTerm: 2.5, iBms: 25,
           ocv: [[0, 3.0], [.05, 3.45], [.1, 3.55], [.2, 3.62], [.3, 3.68], [.4, 3.74], [.5, 3.80], [.6, 3.87], [.7, 3.94], [.8, 4.02], [.9, 4.10], [.95, 4.15], [1, 4.20]],
           evId: "LEVSIM20SNMC50AH" },
  };
  const VIN = "MD9SMLT7DPR000001", CHG_ID = "V900SN0000000123", CHG_PROT = "IS17017-31V2DC09", EV_PROT = "IS17017-31V2EV01";
  const P_RATED = 750, I_RATED = 20.0, V_RATED = 120.0, V_OCV_TEST = 58.4, PAUSE_S = 20, KEY_END_S = 15;
  const STATES = ["A", "B1", "B2", "B2A", "B3", "B4", "D1", "D2", "D3", "PAUSE", "D4", "E1", "UNLATCH", "A "];

  function ocvOf(p, soc) {
    const t = p.ocv; if (soc <= 0) return t[0][1] * p.cells; if (soc >= 1) return t[t.length - 1][1] * p.cells;
    for (let i = 1; i < t.length; i++) if (soc <= t[i][0]) { const [x0, y0] = t[i - 1], [x1, y1] = t[i]; return (y0 + (y1 - y0) * (soc - x0) / (x1 - x0)) * p.cells; }
  }
  // ---------- CAN frame bits: CRC-15 and stuff bits (ISO 11898-1 classical base frame)
  function frameInfo(id, data) {
    const b = [0];
    for (let i = 10; i >= 0; i--) b.push((id >> i) & 1);
    b.push(0, 0, 0);
    for (let i = 3; i >= 0; i--) b.push((data.length >> i) & 1);
    for (const x of data) for (let i = 7; i >= 0; i--) b.push((x >> i) & 1);
    let crc = 0;
    for (const bit of b) { const nx = bit ^ ((crc >> 14) & 1); crc = (crc << 1) & 0x7fff; if (nx) crc ^= 0x4599; }
    for (let i = 14; i >= 0; i--) b.push((crc >> i) & 1);
    let stuff = 0, last = b[0], run = 1;
    for (let i = 1; i < b.length; i++) {
      if (b[i] === last) run++; else { last = b[i]; run = 1; }
      if (run === 5) { stuff++; last = 1 - last; run = 1; }
    }
    return { crc, stuff, bits: b.length + stuff + 13 };   // + CRC delim, ACK slot, ACK delim, EOF 7, IFS 3
  }
  const u16 = v => { v = Math.max(0, Math.min(65535, Math.round(v))); return [v & 255, v >> 8]; };
  const chars = (s, a, n) => Array.from({ length: 8 }, (_, i) => (i < n ? s.charCodeAt(a + i) || 0 : 0) & 255);
  const r1 = x => Math.round(x * 10) / 10;

  function simulate(cfg) {
    const p = PACKS[cfg.pack || "lfp"], soc0 = cfg.soc0 ?? 0.2, DT = 0.01, keyOn = cfg.keyOn !== false;
    const keySoc = Math.min(0.9, soc0 + 0.10);
    // storage
    let cap = 1 << 20, n = 0;
    let fT = new Float64Array(cap), fId = new Uint16Array(cap), fD = new Uint8Array(cap * 8), fB = new Uint8Array(cap);
    const grow = () => { cap *= 2; const a = new Float64Array(cap); a.set(fT); fT = a; const b = new Uint16Array(cap); b.set(fId); fId = b;
                         const c = new Uint8Array(cap * 8); c.set(fD); fD = c; const d = new Uint8Array(cap); d.set(fB); fB = d; };
    const S = { t: [], st: [], cp: [], v: [], i: [], ireq: [], soc: [], kwh: [], p: [] };
    const events = [], stT = [];
    const cache = {};
    let busFree = 0;
    // ---------- model state (charger standby values from power ON)
    const m = { st: 0, cp: 0, pp: 0, chgTx: true, evTx: false, evLatch: false, enabled: false, evCont: false, stop: false, commStop: false,
                incompat: true, waitAuth: true, auth: 0, vinTx: false, relays: false, ready: false, status: false, stopCtl: false, disable: true, unlock: false,
                safe: true, confVlim: 6553.5, iAdv: I_RATED, iReq: 0, iOut: 0, vOut: 0, soc: soc0, vp: 0, kwh: 0, cv: false, tStop: null, ramp: 100, sessVin: null };
    const ev = (t, txt) => events.push({ t, txt, st: STATES[m.st] });
    const go = (t, s, txt) => { m.st = STATES.indexOf(s); stT.push({ st: s, t }); if (txt) ev(t, txt); };
    const vTerm = I => ocvOf(p, m.soc) + I * p.R0 + m.vp;
    const remain = () => { const i = m.iOut > 1 ? m.iOut : Math.min(m.iAdv, P_RATED / Math.max(vTerm(0), 1)); return Math.max(0, Math.round(((Math.max(0, 0.97 - m.soc) * p.Q) / i) * 60 + (m.soc < 0.995 ? 6 : 0))); };
    function payload(id) {
      switch (id) {
        case 0x500: return [0, (m.enabled ? 1 : 0) | (m.stop ? 8 : 0) | (m.commStop ? 32 : 0), ...u16(m.iReq * 10), ...u16(p.vCv * 10), ...u16(p.vLim * 10)];
        case 0x501: return [1, m.tStop !== null ? 100 : Math.min(99, Math.floor(m.soc * 100)), ...u16(600), ...u16(remain()), 0, 0];
        case 0x502: return [0, 0, 0, 0, 0, 0, 0, 0];
        case 0x503: return [1 | (m.evLatch ? 2 : 0), 0, 0, 0, 0, 0, 0, 0];
        case 0x505: return [...u16((m.evCont ? vTerm(m.iOut) : vTerm(0)) * 10), ...u16(m.iOut * 10), 0, 0, 0, 0];
        case 0x508: return [(m.incompat ? 4 : 0) | (m.waitAuth ? 8 : 0) | (m.auth << 4),
                            (m.stopCtl ? 1 : 0) | (m.status ? 2 : 0) | (m.ready ? 8 : 0) | (m.disable ? 32 : 0) | (m.unlock ? 128 : 0),
                            ...u16(V_RATED * 10), ...u16(m.iAdv * 10), ...u16(m.confVlim * 10)];
        case 0x509: return [1, P_RATED / 50, ...u16(m.vOut * 10), ...u16(m.iOut * 10), ...u16(m.status ? remain() : 65535)];
        case 0x510: return [0, 0, 0, 0, 0, 0, 0, 0];
        case 0x50A: return [2 | (m.safe ? 4 : 0), 0, 0, 0, 0, 0, 0, 0];
        case 0x580: return chars(p.evId, 0, 8);   case 0x581: return chars(p.evId, 8, 8);
        case 0x582: return chars(EV_PROT, 0, 8);  case 0x583: return chars(EV_PROT, 8, 8);
        case 0x584: return chars(CHG_ID, 0, 8);   case 0x585: return chars(CHG_ID, 8, 8);
        case 0x586: return chars(CHG_PROT, 0, 8); case 0x587: return chars(CHG_PROT, 8, 8);
        case 0x588: return chars(VIN, 0, 3);      case 0x589: return chars(VIN, 3, 6);    case 0x58A: return chars(VIN, 9, 8);
      }
    }
    function send(tk, ids) {
      ids.sort((a, b) => a - b);
      let t0 = Math.max(tk, busFree);
      for (const id of ids) {
        const d = payload(id), key = d.join(",");
        let c = cache[id];
        if (!c || c.key !== key) { c = cache[id] = { key, info: frameInfo(id, d) }; }
        if (n >= cap) grow();
        fT[n] = t0; fId[n] = id; fD.set(d, n * 8); fB[n] = c.info.bits; n++;
        t0 += c.info.bits * BIT_S;
      }
      busFree = t0;
    }
    // ---------- timeline (ideal: fixed reaction times, no faults, no jitter)
    let T = { plug: 2.0, chg0: 0 }, k = 0, tEnd = Infinity;
    go(0, "A", "Power ON: AC power available, self-test passed → Idle. The EVSE transmits first: 0x508 se_param_1 (ev_incompatibility = 1 Incompatible, " +
               "wait_for_authentication = 1, ev_authentication_status = 0 Pending, evse_charging_disable = 1 Disabled), 0x509 se_param_2 (available_dc_output_power = 15 → 750 W), " +
               "0x510 and 0x50A se_param_4 (dc_charging_capability = 1, safe_to_unlatch_connector = 1) every 100 ms; 0x584–0x587 every 1 s. " +
               "No scooter is on the bus yet, so nobody ACKs these frames (shown here as sent; the real controller goes error-passive or uses one-shot mode)");
    while (true) {
      const t = +(k * DT).toFixed(2); const at = x => x !== undefined && t >= x - 1e-6;
      if (t > tEnd) break;
      const ms = Math.round(t * 1000) % 100;
      const S_ = STATES[m.st];
      // ---- 1. detection, compatibility, authentication
      if (S_ === "A" && at(T.plug) && !m.evTx) { m.pp = 1; m.evTx = true; m.vinTx = true;
        ev(t, "Scooter connected: its PP-Detect sees PP-R 150 Ω and it starts 0x500–0x505 and 0x580–0x583 every 100 ms, VIN in 0x588–0x58A. The charger has no CP and no PP sense"); T.det = +(t + 0.10).toFixed(2); }
      if (S_ === "A" && at(T.det)) {
        go(t, "B1", "First 0x500 ev_param_1 received → EV detected. Charger temperature below threshold"); T.hs = +(t + 0.10).toFixed(2); }
      if (S_ === "B1" && at(T.hs)) {
        go(t, "B2", `Compatibility check (6 s): 0x501 control_protocol_number = 1 Version_2 · 0x503 requested_charging_mode = 1 DC_Charging · 0x500 dc_output_voltage_limit_parameter ${p.vLim.toFixed(1)} V ≤ 0x508 rated_dc_output_voltage ${V_RATED.toFixed(1)} V`); T.cmp = +(t + 0.10).toFixed(2); }
      if (S_ === "B2" && at(T.cmp)) { m.incompat = false; m.confVlim = p.vLim; m.iAdv = r1(Math.min(I_RATED, P_RATED / vTerm(0))); m.auth = 3;
        go(t, "B2A", `Compatible → ev_incompatibility = 0 Compatible · confirmed_dc_output_voltage_limit = ${p.vLim.toFixed(1)} V · available_dc_output_current = ${m.iAdv.toFixed(1)} A (750 W ÷ ${vTerm(0).toFixed(1)} V) · ev_authentication_status = 3 In_Progress`); T.vin = +(t + 0.10).toFixed(2); }
      if (S_ === "B2A" && at(T.vin) && !T.vinChk) { T.vinChk = 1;
        ev(t, `VIN ${VIN} read from 0x588 ev_vin_wmi (WMI ${VIN.slice(0, 3)}) · 0x589 ev_vin_vds (VDS ${VIN.slice(3, 9)}) · 0x58A ev_vin_vis (VIS ${VIN.slice(9)}); found in the paired list`); T.ok = +(t + 0.30).toFixed(2); }
      if (S_ === "B2A" && at(T.ok) && m.auth === 3) { m.auth = 2; m.sessVin = VIN;
        ev(t, "ev_authentication_status = 2 Success (60 s limit); the scooter stops sending 0x588–0x58A (sent only until authentication is complete)"); T.vinOff = +(t + 0.10).toFixed(2); T.b3 = +(t + 0.30).toFixed(2); }
      if (T.vinOff && at(T.vinOff) && m.vinTx) { m.vinTx = false; T.vinOff = 0; }
      if (S_ === "B2A" && at(T.b3)) { m.evLatch = true;
        go(t, "B3", "Latching: the scooter drives its latch → 0x503 ev_connector_latch_status = 1 Latched (5 s limit)"); T.en = +(t + 0.10).toFixed(2); }
      // ---- 2. permission, safety checks, start (also the resume path)
      if (S_ === "B3" && at(T.en)) { m.enabled = true; m.stop = false;
        go(t, "B4", "Permission: 0x500 ev_charging_enabled = 1 Enabled, ev_charging_position = 0 Appropriate_Position; no charger fault (charging_system_error = 0). evse_charging_disable stays 1 until D2"); T.d1 = +(t + 0.05).toFixed(2); }
      if (S_ === "B4" && at(T.d1)) { m.vOut = V_OCV_TEST;
        go(t, `D1`, `Safety checks with the scooter contactor open: the EVSE turns on ${V_OCV_TEST} V no-load (OCV) and runs the short-circuit test (up to 3 tries); 0x500 requested_dc_output_current = 0 A`); T.d1b = +(t + 1.0).toFixed(2); }
      if (S_ === "D1" && at(T.d1b) && !T.d1ok) { T.d1ok = 1; m.vOut = 0;
        ev(t, `${V_OCV_TEST} V reached with no current → no short circuit (short_circuit_detected = 0 Error_Free); polarity and insulation OK; test voltage off`); T.d2 = +(t + 0.5).toFixed(2); }
      if (S_ === "D1" && T.d1ok && at(T.d2)) { m.ready = true; m.disable = false; m.safe = false;
        go(t, "D2", "Start: evse_charging_disable = 0 Enabled · ev_supply_equipment_ready = 1 Ready · 0x50A safe_to_unlatch_connector = 0 Keep_Latched"); T.cont = +(t + 0.30).toFixed(2); }
      if (S_ === "D2" && at(T.cont) && !m.evCont) { m.evCont = true;
        ev(t, `The scooter sees ev_supply_equipment_ready = 1 and closes its battery contactor; 0x505 battery_voltage = ${vTerm(0).toFixed(1)} V`); T.match = +(t + 0.10).toFixed(2); }
      if (S_ === "D2" && m.evCont && at(T.match) && !m.relays) { m.vOut = vTerm(0); m.relays = true; m.status = true; m.iReq = Math.min(p.iBms, m.iAdv); T.atSet = 0;
        go(t, "D3", `Output matched to battery_voltage (${m.vOut.toFixed(1)} V) and switched on → ev_supply_equipment_status = 1 Charging; the scooter raises requested_dc_output_current to ${m.iReq.toFixed(1)} A; current ramps at 20 A/s`); }
      if (S_ === "D3" && !T.atSet && m.iOut > 0 && Math.abs(m.iOut - Math.min(m.iReq, m.iAdv, P_RATED / Math.max(m.vOut, 1))) < 0.05) { T.atSet = 1;
        ev(t, `Current at set-point ${m.iOut.toFixed(1)} A (${(m.iOut * m.vOut).toFixed(0)} W, limited to 750 W = available_dc_output_power 15 × 50 W)`); }
      // ---- 3. key-ON pause and resume
      if (S_ === "PAUSE") {
        if (m.iOut < 1 && m.relays) { m.relays = false; m.status = false; m.ready = false; m.disable = true; T.pOff = 1;
          ev(t, "I < 1 A → output off: ev_supply_equipment_status = 0 Standby · ev_supply_equipment_ready = 0 Not_Ready · evse_charging_disable = 1 Disabled; output discharging"); T.pOpen = +(t + 0.2).toFixed(2); T.pCan = +(t + 0.6).toFixed(2); }
        if (T.pOpen && at(T.pOpen)) { T.pOpen = 0; m.evCont = false; m.stopCtl = false; ev(t, "The scooter opens its charging contactor; ev_supply_equipment_stop_control back to 0 Operating"); }
        if (T.pOff && !m.safe && m.vOut <= 10) { m.safe = true; T.pOff = 0; ev(t, `Output ${m.vOut.toFixed(0)} V, I = 0 → 0x50A safe_to_unlatch_connector = 1 Safe_To_Unlatch. The scooter keeps the connector latched`); }
        if (T.pCan && at(T.pCan)) { T.pCan = 0; m.evTx = false; m.vinTx = false;
          ev(t, `Key still ON: the scooter's charging CAN stops (0x500–0x505 silent). The EVSE keeps transmitting; session kept (VIN, ${m.kwh.toFixed(3)} kWh); ev_authentication_status stays 2 Success; resume window running (TBC)`); T.kOff = +(t + PAUSE_S).toFixed(2); }
        if (T.kOff && at(T.kOff)) { T.kOff = 0; m.evTx = true; m.vinTx = true; m.stop = false; m.enabled = false;
          ev(t, "Key OFF: the scooter restarts its charging CAN, VIN in 0x588–0x58A"); T.vChk = +(t + 0.25).toFixed(2); }
        if (T.vChk && at(T.vChk)) { T.vChk = 0; T.d1ok = 0;
          go(t, "B3", `VIN ${VIN} = VIN of the paused session → resume without re-authentication (ev_authentication_status stays 2). Latch check: 0x503 ev_connector_latch_status = 1 Latched`); T.vinOff = +(t + 0.10).toFixed(2); T.en = +(t + 0.10).toFixed(2); }
      }
      // ---- 4. end of charge: ramp-down, output off, latched until key ON, unplug, back to idle
      if (S_ === "D4") {
        if (m.iOut < 1 && m.relays) { m.relays = false; m.status = false; m.ready = false;
          ev(t, "I < 1 A → output off (D4): ev_supply_equipment_status = 0 Standby, ev_supply_equipment_ready = 0 Not_Ready; output discharging"); T.evOpen = +(t + 0.3).toFixed(2); }
        if (T.evOpen && at(T.evOpen) && m.evCont) { m.evCont = false; m.enabled = false; ev(t, "The scooter opens its contactor; 0x500 ev_charging_enabled = 0 Disabled"); }
        if (!m.evCont && T.evOpen && m.vOut <= 10 && at(+(T.evOpen + 0.2).toFixed(2))) { m.disable = true; m.safe = true; m.unlock = false; m.stopCtl = false;
          go(t, "E1", `Charge complete (E1): evse_charging_disable = 1 Disabled · safe_to_unlatch_connector = 1 Safe_To_Unlatch · request_to_unlock_latch = 0 No_Request → the connector stays latched until key ON. Session stored: ${m.kwh.toFixed(3)} kWh`); T.kon = +(t + KEY_END_S).toFixed(2); }
      }
      if (S_ === "E1" && at(T.kon)) { m.evLatch = false; m.stop = false;
        go(t, "UNLATCH", "Key ON (user): the scooter unlatches itself → 0x503 ev_connector_latch_status = 0 Unlatched (the charger never sent an unlock request)"); T.unplug = +(t + 3.0).toFixed(2); }
      if (S_ === "UNLATCH" && at(T.unplug) && m.evTx) { m.pp = 0; m.evTx = false;
        ev(t, "User unplugs; the scooter's CAN stops. With no PP sense the charger waits for 1.2 s without 0x500"); T.gone = +(t + 1.2).toFixed(2); }
      if (S_ === "UNLATCH" && at(T.gone)) {
        Object.assign(m, { incompat: true, auth: 0, confVlim: 6553.5, iAdv: I_RATED, disable: true, safe: true, ready: false, status: false, stopCtl: false, sessVin: null });
        go(t, "A ", "No 0x500 for 1.2 s → back to Idle. The EVSE keeps transmitting its standby frames (ev_incompatibility = 1, ev_authentication_status = 0 Pending, confirmed_dc_output_voltage_limit = Not_Available)"); tEnd = +(t + 2.0).toFixed(2); }
      // ---- EV BMS (every 100 ms at +50 ms offset, before its frames)
      if (ms === 50 && STATES[m.st] === "D3") {
        const vt = vTerm(m.iOut);
        const iCc = Math.min(m.iAdv, p.iBms, Math.floor(((P_RATED - 5) / Math.max(vt, 1)) * 10) / 10);
        const iCv = (p.vCv - ocvOf(p, m.soc) - m.vp) / p.R0;
        let ir = Math.max(0, Math.floor(Math.min(iCc, iCv) * 10) / 10);
        if (keyOn && !T.keyDone && m.soc >= keySoc) { T.keyDone = 1; m.stop = true; m.enabled = false; ir = 0; m.stopCtl = true; m.ramp = 200;
          go(t, "PAUSE", `Key ON at SoC ${(m.soc * 100).toFixed(1)} % (user): 0x500 ev_charging_stop_control = 1 After_Transition · ev_charging_enabled = 0 · requested_dc_output_current → 0; charger ev_supply_equipment_stop_control = 1 Shutdown_Or_Stop; ramp-down 200 A/s`); }
        else {
          if (!m.cv && iCv < iCc) { m.cv = true; ev(t, `CV phase: terminal ${p.vCv.toFixed(1)} V reached at SoC ${(m.soc * 100).toFixed(1)} %; current tapers`); }
          if (m.cv && ir <= p.iTerm) { m.stop = true; ir = 0; m.tStop = t; T.stop0 = t; m.stopCtl = true; m.ramp = 100;
            go(t, "D4", `Battery full: 0x501 battery_soc = 100 % · 0x500 ev_charging_stop_control = 1 After_Transition · requested_dc_output_current = 0 → ev_supply_equipment_stop_control = 1 Shutdown_Or_Stop; ramp-down ≥ 100 A/s`); }
        }
        m.iReq = ir;
      }
      // ---- charger power stage (ideal slew 20 A/s up, 100 or 200 A/s down; clamps to 750 W and the advertised current)
      if (m.relays && m.evCont) {
        const lim = Math.min(m.iReq, m.iAdv, P_RATED / Math.max(m.vOut, 1));
        m.iOut = m.iOut < lim ? Math.min(lim, m.iOut + 20 * DT) : Math.max(lim, m.iOut - m.ramp * DT);
        m.soc += m.iOut * DT / 3600 / p.Q;
        m.vp += DT * (m.iOut * p.R1 - m.vp) / p.tau;
        m.vOut = vTerm(m.iOut);
        m.kwh += m.vOut * m.iOut * DT / 3.6e6;
      } else {
        m.iOut = 0;
        m.vp += DT * (-m.vp) / p.tau;
        const s = STATES[m.st];
        if (s === "PAUSE" || s === "D4" || s === "E1" || s === "UNLATCH") m.vOut *= Math.exp(-DT / 0.15);
        else if (s !== "D1" && s !== "D2") m.vOut = 0;
      }
      // ---- bus
      const q = [];
      if (m.chgTx && ms === 0) { q.push(0x508, 0x509, 0x510, 0x50A); if (Math.round((t - T.chg0) * 10) % 10 === 0) q.push(0x584, 0x585, 0x586, 0x587); }
      if (m.evTx && ms === 50) { q.push(0x500, 0x501, 0x502, 0x503, 0x505, 0x580, 0x581, 0x582, 0x583); if (m.vinTx) q.push(0x588, 0x589, 0x58A); }
      if (q.length) send(t, q);
      // ---- samples (100 ms)
      if (ms === 0) { S.t.push(t); S.st.push(m.st); S.cp.push(m.cp); S.v.push(m.vOut); S.i.push(m.iOut); S.ireq.push(m.iReq); S.soc.push(m.soc); S.kwh.push(m.kwh); S.p.push(m.vOut * m.iOut); }
      k++;
    }
    const states = stT.map((s, i) => ({ st: s.st, t0: s.t, t1: i + 1 < stT.length ? stT[i + 1].t : tEnd }));
    return { pack: p, soc0, keyOn, frames: { t: fT.subarray(0, n), id: fId.subarray(0, n), d: fD.subarray(0, n * 8), bits: fB.subarray(0, n), n }, samples: S, events, states, tEnd };
  }
  return { simulate, SPEC, PACKS, frameInfo, STATES, BIT_S };
})();
if (typeof module !== "undefined") module.exports = CANSim;
