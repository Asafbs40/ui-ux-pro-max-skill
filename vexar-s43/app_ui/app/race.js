// The heat: car model, rivals, contacts, timing. No screen and no sound in here, so it runs in Node (test_race.mjs).
// Units: mm, seconds. Every car lives on the lap: s along the line, e to the left of it, rel = heading against the road.
// Speed class PRO of the car's firmware: 1250 mm/s. Rules 0.6: 6 cars on the 6 start places, the heat ends when the leader finishes the lap after time.
export const CAP = 1250, WB = 61.5, LEN = 98, WID = 44, G = 9810, STEP = 1 / 120
export const LEVEL = { am: [31.9, 32.5, 33.2, 33.9, 34.7], pro: [30.4, 30.7, 31.1, 31.5, 31.9], el: [29.5, 29.7, 30.0, 30.3, 30.6] }      // rivals' target laps, seconds
export const DRIVERS = [{ num: '12', he: 'נועה', en: 'NOA', col: '#ff3b3b' }, { num: '27', he: 'מאיה', en: 'MAYA', col: '#27e07a' }, { num: '31', he: 'איתן', en: 'ETHAN', col: '#b06bff' }, { num: '18', he: 'ליאו', en: 'LEO', col: '#D1D5DB' }, { num: '44', he: 'סם', en: 'SAM', col: '#ffa24b' }]
const LANE = [3, 2, 1, 4, 0, 5]      // grid position 1..6 -> index in the start row (places 4,3,2,5,1,6)
const RALLY = [[7087, 14447], [20849, 24067], [28997, 33379]]      // the three rally stages, mm along the lap (track_plan.py)
const clamp = (x, a, b) => x < a ? a : x > b ? b : x
export class Track {
  constructor(lap, L, row, lineX) {
    this.p = lap; this.N = lap.length; this.L = L * 1000; this.d = this.L / this.N; const { N } = this, w = i => (i + N) % N
    const h = lap.map((_, i) => Math.atan2(lap[w(i + 1)][1] - lap[w(i - 1)][1], lap[w(i + 1)][0] - lap[w(i - 1)][0])), dif = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b))
    const k = h.map((_, i) => dif(h[w(i + 2)], h[w(i - 2)]) / (4 * this.d)); this.h = h; this.k = k.map((_, i) => { let q = 0; for (let j = -4; j <= 4; j++) q += k[w(i + j)]; return q / 9 })
    this.g = lap.map((_, i) => (lap[w(i + 2)][2] - lap[w(i - 2)][2]) / (4 * this.d)); this.row = row.map(y => y - lap[0][1]); this.start = -89; this.dif = dif
  }
  at(s, e = 0) { const u = ((s / this.d) % this.N + this.N) % this.N, i = u | 0, f = u - i, j = (i + 1) % this.N, a = this.p[i], b = this.p[j], h = this.h[i] + this.dif(this.h[j], this.h[i]) * f, l = (x, y) => x + (y - x) * f; return { x: l(a[0], b[0]) - Math.sin(h) * e, y: l(a[1], b[1]) + Math.cos(h) * e, z: l(a[2], b[2]) + 3, h, g: l(this.g[i], this.g[j]), k: l(this.k[i], this.k[j]), w: l(a[3], b[3]) } }
  rally(s) { return RALLY.some(([a, b]) => s > a && s < b) }      // grip .8 there, .9 on tarmac
  near(s) { const i = ((s / this.d | 0) % this.N + this.N) % this.N; return { k: this.k[i], w: this.p[i][3], g: this.g[i] } }
}
const scrub = k => 1 - .15 * Math.min(1, Math.abs(k) * 520)      // a tight line costs speed: that is where the lap time is
export class Heat {
  // mode race | solo. auto: nobody at the wheel of car 0 (broadcast). ghost: trace of the driver's best lap
  constructor(track, { mode = 'race', secs = 120, level = 'am', grid = 3, me = {}, seed = 1, auto = false, ghost = null, laps = 0, help = 0 } = {}) {
    Object.assign(this, { track, mode, secs, auto, ghost, laps, help, t: 0, go: false, over: false, yellow: null, ev: [], rec: [] }); let q = seed * 7919 % 2147483647 || 1; this.rnd = () => (q = q * 48271 % 2147483647) / 2147483647
    const mk = (o, pos) => ({ gp: pos, v: 0, rel: 0, kap: 0, steer: 0, dist: track.start, e: track.row[LANE[pos - 1]], lapAt: 0, n: 0, best: Infinity, last: 0, times: [], trace: [], cur: [], best_trace: null, clean: true, fin: null, spin: 0, spun: 0, slip: 0, thr: 0, stuck: 0, streak: 0, ...o })
    this.cars = [mk({ me: true, num: '07', he: 'את/ה', en: 'YOU', col: '#ffffff', ai: auto ? { T: 31.1, off: 8, react: .3, ph: 2 } : null, ...me }, mode === 'race' ? grid : 1)]
    if (mode === 'race') { const free = [1, 2, 3, 4, 5, 6].filter(p => p !== grid); DRIVERS.forEach((d, i) => this.cars.push(mk({ ...d, ai: { T: LEVEL[level][i], off: [12, -14, 6, -8, 16][i], react: .2 + .25 * this.rnd(), ph: i * 1.7 + seed } }, free[i]))) }
    let sum = 0; for (let i = 0; i < track.N; i++) sum += track.d / scrub(track.k[i]); this.base = sum      // time of a lap at speed 1
    this.trouble = mode === 'race' && this.rnd() < .75 ? { t: secs * (.35 + .35 * this.rnd()), i: 1 + (this.rnd() * 5 | 0) } : null; this.acc = 0; this.rt = 0
  }
  emit(k, v = {}) { this.ev.push({ k, t: this.t, ...v }) }
  update(dt, inp = { steer: 0, thr: 0 }) { this.ev.length = 0; if (!this.go) return; this.acc += Math.min(dt, .12); while (this.acc >= STEP) { this.acc -= STEP; this.step(inp) } }
  step(inp) {
    const { cars, track: T } = this; this.t += STEP
    for (const c of cars) c.ai || c.fin != null ? this.drive(c) : this.me(c, inp)
    this.contacts(); for (const c of cars) this.time(c)
    if (this.trouble && this.t > this.trouble.t) { const c = cars[this.trouble.i]; this.trouble = null; if (c.fin == null) { c.spin = 3.2; c.v *= .3; const s = (c.dist % T.L + T.L) % T.L; this.yellow = { car: c, sec: 1 + Math.min(2, s / T.L * 3 | 0) }; this.emit('yellow', { sec: this.yellow.sec, n: c.num }); this.emit('off', { n: c.num }) } }
    if (this.yellow && this.yellow.car.spin <= 0 && this.yellow.car.v > 500) { this.yellow = null; this.emit('clear') }
    if (this.mode === 'race') { this.order = this.rank(); this.passes() } else this.order = cars
    if ((this.rt += STEP) >= .05) { this.rt -= .05; this.rec.length < 9000 && this.rec.push(cars.flatMap(c => [Math.round(c.dist), Math.round(c.e * 10) / 10, Math.round((c.rel + (c.yaw || 0)) * 1e3) / 1e3])) }
  }
  me(c, inp) {
    const T = this.track, q = T.near(c.dist), s = clamp(inp.steer, -1, 1), th = clamp(inp.thr, -1, 1), x = .5 * s + .5 * s ** 3      // steering expo .5, the firmware's PRO class
    c.steer += clamp(x - c.steer, -STEP / .07, STEP / .07); c.thr = th; const s_ = (c.dist % T.L + T.L) % T.L, mu = T.rally(s_) ? .8 : .9
    const near = T.near(c.dist + 70).k, aid = this.help * (near - (c.e * 2 / 420 ** 2 + c.rel * 2 / 420) * clamp(1 - Math.abs(c.steer) * 1.2, .35, 1)) * clamp(c.v / 400, 0, 1)      // steering help for new drivers: a share of the road's own curve and a light pull to the middle. Off = the real car
    const want = -Math.tan(c.steer * 22 * Math.PI / 180) / WB + aid, lim = mu * G / Math.max(c.v * c.v, 9e4), kap = clamp(want, -lim, lim); c.slip = clamp(Math.abs(want) / lim, 0, 1.4); c.kap += (kap - c.kap) * Math.min(1, STEP / .035)
    const tgt = th > 0 ? CAP * th * scrub(c.kap) * (1 - .35 * clamp(q.g, -.05, .1)) * (c.slip > 1 ? .9 : 1) * (this.t - (c.wallT ?? -9) < .2 ? .5 : 1) : th < -.15 && c.v < 60 ? -260 * -th : 0
    const a = th < -.05 && c.v > 40 ? -4600 * -th : clamp((tgt - c.v) * 5, th > .02 ? -1500 : -1100, 2300); c.v += a * STEP; if (th < -.05 && a < -100 && c.v < 0 && c.v > -30) c.v = 0
    const ds = c.v * Math.cos(c.rel) / clamp(1 - c.e * q.k, .5, 1.5) * STEP; c.dist += ds; c.e += c.v * Math.sin(c.rel) * STEP; c.rel += c.v * c.kap * STEP - q.k * ds; c.rel = Math.atan2(Math.sin(c.rel), Math.cos(c.rel))
    const m = q.w - WID / 2 - 3; if (Math.abs(c.e) > m) { const sg = Math.sign(c.e), into = c.v * Math.sin(c.rel) * sg; c.e = m * sg; if (into > 0) { c.wallT = this.t; const hit = into / CAP; if (hit > .1 && this.t - (c.hitT || -9) > .35) { c.hitT = this.t; this.emit('hit', { f: hit, side: sg }) } c.v *= 1 - Math.min(.7, hit * 1.15); c.rel *= .55 } }
    c.stuck = Math.abs(c.v) < 60 && Math.abs(th) > .3 || Math.abs(c.rel) > 1.9 ? c.stuck + STEP : 0
  }
  marshal(c = this.cars[0]) { c.e = 0; c.rel = 0; c.v = 0; c.kap = 0; c.steer = 0; c.stuck = 0; c.clean = false; c.streak = 0; this.emit('marshal') }
  drive(c) {      // rivals: a target lap, a line of their own, a gap to the car ahead
    const T = this.track, q = T.near(c.dist), A = c.ai || { T: 40, off: 0, react: 0, ph: 0 }; if (this.t < A.react) return; if (c.spin > 0) { c.spin -= STEP; c.v = Math.max(0, c.v - 3000 * STEP); c.yaw = (c.yaw || 0) + (c.spin > 2.2 ? 5 : c.spin < .9 && c.spin > 0 ? -5.5 : 0) * STEP; c.dist += c.v * STEP; if (c.spin <= 0) c.yaw = 0; return }
    let v = this.base / A.T * scrub(q.k) * (1 + .018 * Math.sin(this.t * .31 + A.ph) + .01 * Math.sin(this.t * 1.13 + A.ph * 3)), off = clamp(-Math.sign(q.k) * 0 + q.k * 520 * 26 + A.off, -q.w + 34, q.w - 34); if (c.fin != null) v = Math.min(v, 700)
    if (c.dist < 1500) off = c.e0 ??= c.e; if (c.dist < 1500) { const m = T.near(c.dist + 500).w - 32; off = clamp(off, -m, m) }
    for (const o of this.cars) { if (o === c || o.ghost) continue; const g = o.dist - c.dist, lapd = ((g % T.L) + T.L) % T.L, ds = lapd > T.L / 2 ? lapd - T.L : lapd, de = o.e - c.e; if (ds > 0 && ds < 330 && Math.abs(de) < 62) { if (o.v < c.v + 60) { const side = c.side && Math.abs(c.sideT - this.t) < 1.2 ? c.side : (c.side = o.e > 0 ? -1 : 1); c.sideT = this.t; off = clamp(o.e + side * 66, -q.w + 27, q.w - 27) } if (ds < 125 && Math.abs(de) < 46) v = Math.min(v, Math.max(120, o.v * .93)) } else if (Math.abs(ds) < 118 && Math.abs(de) < 60) { off = clamp(o.e - Math.sign(de || 1) * 62, -q.w + 27, q.w - 27); if (ds > 0) v *= .94 } }
    c.v += clamp((v - c.v) * 6, -4200, 2100) * STEP; const de = clamp((off - c.e) * 2.2, -230, 230) * clamp(c.v / 700, 0, 1); c.le = (c.le || 0) + (de - (c.le || 0)) * STEP / .16; c.e += c.le * STEP; c.rel = Math.atan2(c.le, Math.max(c.v, 200)); c.dist += c.v / clamp(1 - c.e * q.k, .6, 1.4) * STEP; const m = q.w - WID / 2 - 3; c.e = clamp(c.e, -m, m); c.thr = v > c.v - 20 ? .8 : -.4
  }
  contacts() {
    const { cars, track: T } = this; for (let i = 0; i < cars.length; i++) for (let j = i + 1; j < cars.length; j++) { const a = cars[i], b = cars[j]; let ds = ((b.dist - a.dist) % T.L + T.L) % T.L; if (ds > T.L / 2) ds -= T.L; const de = b.e - a.e, os = LEN - Math.abs(ds), oe = WID - Math.abs(de); if (os <= 0 || oe <= 0) continue
      const [f, r] = ds > 0 ? [b, a] : [a, b]; if (oe < os * .55) { const p = oe / 2 * Math.sign(de || 1); a.e -= p; b.e += p; if (a.me && !a.ai) a.rel -= p * .0006 } else { const dv = r.v - f.v; if (dv > 0) { r.v = f.v - dv * .15; f.v += dv * .35 } r.dist -= os * .5; f.dist += os * .5 * (f.spin > 0 ? 0 : 1) }
      if ((a.me && !a.ai) && this.t - (a.hitT || -9) > .4) { a.hitT = this.t; this.emit('hit', { f: .25, side: Math.sign(de), car: b.num }) } }
  }
  time(c) {
    const T = this.track, n = Math.floor(c.dist / T.L), bin = Math.floor(c.dist / 400); if (bin >= 0 && c.trace[bin] == null) c.trace[bin] = this.t
    const cb = Math.floor((c.dist - c.n * T.L) / 400); if (cb >= 0 && c.cur[cb] == null) c.cur[cb] = this.t - c.lapAt; if (n <= c.n || c.fin != null) return
    const lap = this.t - c.lapAt; c.n = n; c.lapAt = this.t; c.last = lap; const clean = c.clean; c.clean = true; c.times.push(+lap.toFixed(3)); if (clean) c.streak++; const pb = clean && lap < c.best; if (pb) { c.best = lap; c.best_trace = c.cur } c.cur = []
    if (c.me) this.emit('lap', { lap, pb, clean }); if (this.mode === 'race' && clean && lap < (this.fast || Infinity) - 1e-6) { this.fast = lap; this.fastBy = c; n > 1 && this.emit('fastest', { n: c.num, lap }) }
    const time = this.mode === 'race' ? this.t >= this.secs : this.laps && n >= this.laps
    if (time && (this.flag || this.mode === 'solo' || this.order?.[0] === c)) { if (!this.flag) { this.flag = true; this.emit('win', { n: c.num }) } c.fin = this.t; c.finN = n; if (c.me) { this.emit('finish'); this.over = true } }
    else if (this.mode === 'race' && this.order?.[0] === c && !this.lastCall && this.secs - this.t < lap) { this.lastCall = true; this.emit('last_lap', { n: c.num }) }
  }
  rank() { const p = c => c.fin != null ? c.finN * this.track.L : c.dist; return [...this.cars].sort((a, b) => p(b) - p(a) || (a.fin ?? 1e9) - (b.fin ?? 1e9) || a.gp - b.gp) }
  passes() { if (this.t < 4) { this.seen = null; return } if ((this.pt = (this.pt || 0) + 1) % 30) return; const o = this.order; if (this.seen) for (let i = 0; i < o.length; i++) { const w = this.seen.indexOf(o[i]); if (w > i && o[i + 1] && o[i].dist - o[i + 1].dist > LEN) { i ? this.emit('pass', { n: o[i].num, m: o[i + 1].num }) : this.emit('lead', { n: o[i].num }); if (o[i].me) this.emit('p_up', { n: i + 1 }); this.seen = [...o] } else if (w > i) return; } this.seen = [...o] }
  pos(c = this.cars[0]) { return (this.order || this.rank()).indexOf(c) + 1 }
  gap(c) { const l = (this.order || this.rank())[0]; if (l === c || c.dist < 400) return 0; const b = c.dist / 400, i = b | 0, a = l.trace[i], z = l.trace[i + 1]; return a == null ? 0 : Math.max(0, this.t - (a + ((z ?? a) - a) * (b - i))) }
  delta(c = this.cars[0], ref = c.best_trace || this.ghost) { if (!ref) return null; const b = (c.dist - c.n * this.track.L) / 400, i = b | 0; if (b < 1 || ref[i] == null) return null; return this.t - c.lapAt - (ref[i] + ((ref[i + 1] ?? ref[i]) - ref[i]) * (b - i)) }
  ghostAt(t = this.t - this.cars[0].lapAt) { const g = this.cars[0].best_trace || this.ghost; if (!g) return null; let i = 0; while (i < g.length - 1 && g[i + 1] < t) i++; const a = g[i], b = g[i + 1]; return b == null ? null : (i + Math.max(0, (t - a) / (b - a))) * 400 }
  left() { return Math.max(0, this.secs - this.t) }
}
export const POINTS = [25, 18, 15, 12, 10, 8]
// A driver made of code: looks ahead, steers to the middle. For tests, and for the demo without hands
export const pilot = (heat, look = 260, gain = 1) => { const c = heat.cars[0], T = heat.track, a = T.near(c.dist + look * .55).k, want = a + (-c.e * 2 / look ** 2 - c.rel * 2 / look) * gain, d = Math.atan(-want * WB) / (22 * Math.PI / 180), y = clamp(d, -1, 1); let s = y; for (let i = 0; i < 6; i++) s -= (.5 * s + .5 * s ** 3 - y) / (.5 + 1.5 * s * s); return { steer: clamp(s, -1, 1), thr: 1 } }
