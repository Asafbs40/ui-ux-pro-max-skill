// The hangar: what the director gets from real equipment. Read only. Nothing here can reach a car or a driver.
//   the gateway (hangar/gateway, "broadcast"): every crossing of the light line, race control's flags, and a copy of each car's picture
//   the track cameras: capture devices of this computer (HDMI or USB), one for each camera of the plan
// Measured: order, gaps and lap times, all from the light line. Calculated: where a car is between two crossings (locate.js). The screen shows only the measured ones.
import { Locator } from './locate.js'
const KEEP = 24      // seconds of each car's picture kept for a replay
// The heat itself, without any screen: test_director.mjs runs it in Node.
export class LiveRace {
  constructor({ L, prof, lap, secs = 240, cars }) { Object.assign(this, { L, prof, lapT: lap, secs, ids: cars.map(c => String(c.id)), cars: cars.map((c, i) => ({ i, num: c.num, names: c.names, name: c.names?.[0] ?? '', col: c.col })) }); this.reset(null) }
  reset(t0) { Object.assign(this, { t0, ev: [], laps: this.cars.map(() => []), fin: this.cars.map(() => null), loc: new Locator({ L: this.L, prof: this.prof, lap: this.lapT }), ord: this.cars.map((_, i) => i), yellow: null, red: false, lastLap: false, best: null, health: {} }); this.cars.forEach((_, i) => this.loc.start(i, 0)) }
  session(t) { this.reset(t); this.ev.push({ k: 'go' }) }
  cross(id, gt) {
    const i = this.ids.indexOf(String(id)); if (i < 0 || this.t0 == null || this.fin[i] != null) return; const t = gt - this.t0, P = this.laps[i]; if (t < 0) return
    if (!P.length) { const c = this.loc.cars[i]; c.t = t; c.std = 0 } else { this.loc.cross(i, t); const lap = t - P.at(-1); if (this.best == null || lap < this.best) { const first = this.best == null; this.best = lap; if (!first) this.ev.push({ k: 'fastest', car: i, lap, t }) } }
    P.push(t); const was = this.ord, now = this.cars.map((_, q) => q).sort((a, b) => (this.fin[a] ?? 1e9) - (this.fin[b] ?? 1e9) || this.laps[b].length - this.laps[a].length || (this.laps[a].at(-1) ?? 1e9) - (this.laps[b].at(-1) ?? 1e9) || was.indexOf(a) - was.indexOf(b)), done = t >= this.secs
    // the order is known only at the line. A change between two crossings is a pass that happened somewhere in that lap: true, but its moment is not known (approx)
    if (P.length > 2) { const same = q => this.laps[q].length >= P.length && this.laps[q][P.length - 1] > this.laps[q][P.length - 2], before = this.cars.map((_, q) => q).filter(q => q !== i && this.laps[q].length >= P.length - 1 && this.laps[q][P.length - 2] < P.at(-2) && !same(q)); const o = before.sort((a, b) => this.laps[b][P.length - 2] - this.laps[a][P.length - 2])[0]; if (o != null) this.ev.push({ k: 'pass', car: i, other: o, lead: now[0] === i && was[0] !== i, t, approx: true }) }
    this.ord = now
    if (done && (this.cars.some((_, q) => this.fin[q] != null) || now[0] === i)) { const win = !this.cars.some((_, q) => this.fin[q] != null); this.fin[i] = t; this.ev.push({ k: win ? 'win' : 'fin', car: i, t }); if (win) this.ev.push({ k: 'fin', car: i, t }) }
    else if (now[0] === i && !this.lastLap && P.length > 1 && this.secs - t < t - P.at(-2)) { this.lastLap = true; this.ev.push({ k: 'last_lap', car: i, t }) }
  }
  flags({ yellow, red }, gt) {
    const t = this.t0 == null ? 0 : gt - this.t0, i = yellow == null ? null : this.ids.indexOf(String(yellow)); if (i !== this.yellow) { if (this.yellow != null) { this.yellow >= 0 && this.loc.halt(this.yellow, t, false); this.ev.push({ k: 'clear', t }) } this.yellow = i; if (i != null && i >= 0) { this.loc.halt(i, t, true); this.ev.push({ k: 'off', car: i, t, approx: true }, { k: 'yellow', car: i, t }) } }
    if (!!red !== this.red) { this.red = !!red; this.cars.forEach((_, q) => q !== this.yellow && this.loc.halt(q, t, this.red)) }
  }
  world(gt, ob = () => true, down = new Set()) {
    if (this.t0 == null) return { t: 0, phase: 'grid', flag: null, left: this.secs, last: false, cars: this.cars.map(c => ({ i: c.i, num: c.num, d: -89, v: 0, fin: null, ob: ob(c.i) })), down }
    const t = gt - this.t0, cars = this.cars.map(c => ({ i: c.i, num: c.num, d: this.loc.d(c.i, t), v: this.red || this.yellow === c.i ? 0 : this.loc.v(c.i, t), fin: this.fin[c.i], ob: ob(c.i) })); cars.sort((a, b) => (a.fin ?? 1e9) - (b.fin ?? 1e9) || b.d - a.d)
    return { t, phase: 'race', flag: this.red ? 'red' : this.yellow != null ? 'yellow' : null, left: Math.max(0, this.secs - t), last: this.lastLap || t >= this.secs, cars, down }
  }
  // what the line measured
  gaps() { const o = this.ord, a = o[0]; return Object.fromEntries(o.map(i => { const n = this.laps[i].length; return [i, n > 1 && this.laps[a][n - 1] != null ? this.laps[i][n - 1] - this.laps[a][n - 1] : null] })) }
  pairGap(a, b) { const n = Math.min(this.laps[a].length, this.laps[b].length); return n > 1 ? Math.abs(this.laps[a][n - 1] - this.laps[b][n - 1]) : null }
  order(W) { return this.ord.map(i => W.cars.find(c => c.i === i)) }
  get lap() { return Math.max(1, ...this.laps.map(p => p.length)) }
  get done() { return this.t0 != null && this.fin.some(x => x != null) && this.fin.every(x => x != null) }
  result() { const B = this.laps.map(p => Math.min(1e9, ...p.slice(1).map((x, k) => x - p[k]))), b = Math.min(...B), f = this.fin[this.ord[0]]; return this.ord.map((i, k) => ({ i, gap: this.fin[i] == null ? '' : k ? '+' + (this.fin[i] - f).toFixed(2) : f.toFixed(2), best: B[i] < 1e9 ? B[i].toFixed(2) : '', fast: B[i] === b && b < 1e9 })) }
}
export class LiveSource extends LiveRace {
  constructor(cfg, track) { super(cfg); Object.assign(this, { k: 'live', track, cfg, off: null, link: false, pics: this.cars.map(() => ({ ring: [], bmp: null, at: -9, busy: false })), vids: {}, tag: 0 }); this.connect(); this.cameras() }
  start() { }      // race control starts a heat, not this page
  get lights() { return null }
  get now() { return performance.now() / 1000 - (this.off ?? 0) }
  has(id) { return !!this.vids[id] }
  connect() {
    const ws = this.ws = new WebSocket(`${this.cfg.gateway.replace(/\/$/, '')}/tv?token=${encodeURIComponent(this.cfg.token)}`); ws.binaryType = 'arraybuffer'; ws.onopen = () => { this.link = true; this.off = null }; ws.onclose = () => { this.link = false; setTimeout(() => this.connect(), 1000) }
    ws.onmessage = ({ data }) => {
      if (typeof data === 'string') { const o = JSON.parse(data); if (o.t != null && o.k === 'state') { const d = performance.now() / 1000 - o.t; this.off = this.off == null ? d : Math.min(d, this.off + .0002); if (o.session != null && o.session !== this.t0) this.session(o.session); this.flags(o, o.t); this.info = o.cars } else if (o.k === 'session') { if (o.t !== this.t0) this.session(o.t) } else if (o.k === 'cross') this.cross(o.car, o.t); return }
      const v = new DataView(data), n = v.getUint8(0), i = this.ids.indexOf(new TextDecoder().decode(new Uint8Array(data, 1, n))); if (i < 0) return; const p = this.pics[i], t = v.getFloat64(1 + n, true), b = new Blob([new Uint8Array(data, 9 + n)], { type: 'image/jpeg' }); p.ring.push([t, b]); while (p.ring[0][0] < t - KEEP) p.ring.shift(); p.at = performance.now() / 1000; this.decode(p, b)
    }
  }
  decode(p, b) { if (p.busy) { p.next = b; return } p.busy = true; createImageBitmap(b).then(m => { p.bmp?.close(); p.bmp = m }, () => { }).finally(() => { p.busy = false; if (p.next) { const n = p.next; p.next = null; this.decode(p, n) } }) }
  async cameras() { for (const [id, dev] of Object.entries(this.cfg.cams || {})) if (dev) this.open(id, dev) }
  async open(id, dev) { const v = this.vids[id] ??= Object.assign(document.createElement('video'), { muted: true, playsInline: true }); v.seen = -9; try { v.srcObject = await navigator.mediaDevices.getUserMedia({ audio: false, video: { deviceId: { exact: dev }, width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 50 } } }); v.srcObject.getVideoTracks()[0].onended = () => setTimeout(() => this.open(id, dev), 2000); const tick = () => { v.seen = performance.now() / 1000; v.requestVideoFrameCallback(tick) }; v.requestVideoFrameCallback(tick); await v.play() } catch { setTimeout(() => this.open(id, dev), 3000) } }
  healthy(i) { return performance.now() / 1000 - this.pics[i].at < .7 }
  step() { this.evs = this.ev; this.ev = [] }
  world() { if (!this.link || this.off == null) return null; const p = performance.now() / 1000, down = new Set(['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10'].filter(c => !this.vids[c] || p - this.vids[c].seen > .7)); return super.world(this.now, i => this.healthy(i), down) }
  thr() { return .7 }
  cover(x, m, w, h) { const mw = m.videoWidth || m.width, mh = m.videoHeight || m.height; if (!mw) return false; const k = Math.max(w / mw, h / mh), a = w / k, b = h / k; x.drawImage(m, (mw - a) / 2, (mh - b) / 2, a, b, 0, 0, w, h); return true }
  picture(x, shot, w, h, dt, at) {
    if (at != null) { const p = this.pics[shot.car], r = p.ring, g = at + this.t0; let j = r.length - 1; while (j > 0 && r[j][0] > g) j--; if (!r[j]) return false; if (this.rb !== r[j][1]) { const b = this.rb = r[j][1]; createImageBitmap(b).then(m => { this.rm?.close(); this.rm = m }, () => { }) } return this.rm ? this.cover(x, this.rm, w, h) : p.bmp ? this.cover(x, p.bmp, w, h) : false }
    this.rb = null; if (shot.cam !== 'on') { const v = this.vids[shot.cam]; return v ? this.cover(x, v, w, h) : false } const b = this.pics[shot.car].bmp; return b ? this.cover(x, b, w, h) : false
  }
}
