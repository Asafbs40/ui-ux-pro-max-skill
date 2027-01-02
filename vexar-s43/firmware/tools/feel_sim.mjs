// Which stick settings drive best? A model thumb on glass drives a lap of VEXAR Summit, in the app's simulator and in the firmware's own car model.
// A model, not a test with people.   node feel_sim.mjs search|final [seeds]
// Thumb: reaches for the place it remembers (no spring to feel, so the memory drifts), moves like a muscle (second order, limited speed), trembles.
// Driver: sees the past (reaction + link delay), predicts part of it, looks ahead, slows when unsure. Numbers: human.mjs and drive_sim.py.
import fs from 'node:fs'; import os from 'node:os'; import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads'; import { fileURLToPath } from 'node:url'
import * as R from '../../app_ui/app/race.js'; import { Stick, FEEL } from '../../app_ui/app/feel.js'; import { Touch, weight } from '../../app_ui/app/touch.js'
const M = JSON.parse(fs.readFileSync(new URL('summit_lap.json', import.meta.url))), T = new R.Track(M.lap, M.L, M.row, M.lineX), clamp = (x, a, b) => x < a ? a : x > b ? b : x
const MM = 0.16, G = 9.81, WB = .0615, LOCK = 25
// reaction s, prediction error, tremor mm, memory drift mm and share of the reach, wandering of the aim, how sure of their speed, muscle rad/s
const WHO = { quick: { re: .2, err: .1, tr: .08, bias: .35, rel: .05, aim: .02, cfd: 1, w: 24 }, average: { re: .27, err: .2, tr: .13, bias: .6, rel: .08, aim: .04, cfd: .93, w: 20 }, beginner: { re: .34, err: .35, tr: .2, bias: .9, rel: .12, aim: .07, cfd: .8, w: 16 } }
// ---- the real car: firmware driveUpdate() for class PRO and the car of drive_sim.py
const FW = { coast: 2, brake: 'v0.13' }, FW12 = { brake: 'v0.12' }
const fwCar = fw => function (c, inp) {
  const dt = R.STEP, T = this.track, q = T.near(c.dist), mu = T.rally(((c.dist % T.L) + T.L) % T.L) ? .8 : .9, thr = clamp(Math.round(inp.thr * 100) / 100, -1, 1), s = Math.round(inp.steer * 100) / 100
  c.ve ??= 0; c.st ??= 0; c.del ??= 0; let tgt = thr * 1250 * (thr < 0 ? .6 : 1); const v = c.ve / 1000, al = v * v * Math.tan(Math.abs(c.st) * LOCK * Math.PI / 180) / WB, aMax = .44 * Math.sqrt(Math.max(0, (.9 * G) ** 2 - al * al))
  if (fw.brake === 'v0.12') { if (tgt >= 0 && tgt < c.ve) tgt = Math.max(tgt, c.ve - aMax * 150) } else if (tgt < c.ve && c.ve > 60) tgt = Math.max(Math.max(0, tgt), c.ve - Math.min(aMax, fw.coast + Math.max(0, -thr) * (aMax - fw.coast)) * 150)
  c.ve += (tgt - c.ve) * Math.min(1, dt / (Math.abs(tgt) > Math.abs(c.ve) && tgt * c.ve >= 0 ? .3 : .15))
  const ev = Math.abs(c.ve) / 1000, cap = ev < .3 ? 1 : Math.min(1, Math.atan(.85 * G * WB / (ev * ev)) * 57.3 / LOCK); c.st = clamp(.5 * s + .5 * s ** 3, -cap, cap)
  c.del += clamp(c.st * LOCK - c.del, -250 * dt, 250 * dt); c.thr = thr
  let k = -Math.tan(c.del * Math.PI / 180) / 61.5, lat = (c.v / 1000) ** 2 * Math.abs(k) * 1000; const g = mu * G; c.slip = lat / g; if (lat > g) { k *= g / lat; lat = g }
  let a = (tgt - c.v) / (Math.abs(tgt) > Math.abs(c.v) && tgt * c.v >= 0 ? .3 : .15) / 1000; const lim = g * .6 * Math.sqrt(Math.max(0, 1 - (lat / g) ** 2)); c.hold = Math.max(0, (c.hold || 0) - dt)
  if (a < -lim && c.v > 100 && lat > .25 * G) { c.spins = (c.spins || 0) + 1; c.hold = 1.5; c.v = c.ve = 0; this.emit('hit', { f: 1 }) }
  a = clamp(a, -lim, lim); c.v += (a - G * q.g) * 1000 * dt; if (thr >= 0 && c.v < 0 || c.hold) c.v = 0
  const ds = c.v * Math.cos(c.rel) / clamp(1 - c.e * q.k, .5, 1.5) * dt; c.dist += ds; c.e += c.v * Math.sin(c.rel) * dt; c.rel += c.v * k * dt - q.k * ds
  const m = q.w - R.WID / 2 - 3; if (Math.abs(c.e) > m) { const sg = Math.sign(c.e), hit = c.v * Math.sin(c.rel) * sg / 1250; c.e = m * sg; if (hit > 0) { if (hit > .1 && this.t - (c.hitT || -9) > .35) { c.hitT = this.t; this.emit('hit', { f: hit }) } c.v *= 1 - Math.min(.7, hit * 1.15); c.ve = c.v; c.rel *= .55 } }
  c.stuck = Math.abs(c.v) < 60 && Math.abs(thr) > .3 || Math.abs(c.rel) > 1.9 ? c.stuck + dt : 0
}
const rng = seed => { let a = seed * 2654435761 >>> 0; const u = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }; return () => Math.sqrt(-2 * Math.log(u() + 1e-12)) * Math.cos(6.28318 * u()) }
// where the thumb must be for a wanted value
const place = (c, v) => { const i = v > 0 ? 1 : 0, a = Math.abs(v); if (a < .004) return 0; let lo = 0, hi = 1; for (let n = 0; n < 14; n++) { const u = (lo + hi) / 2; (1 - c.curve[i]) * u + c.curve[i] * u ** 3 < a ? lo = u : hi = u } return Math.sign(v) * (c.dead + lo * (c.travel[i] - c.dead)) }
class Thumb {
  constructor(cfg, who, n) { this.k = new Stick(cfg); this.c = cfg; this.W = who; this.n = n; this.p = this.v = this.b = this.r = this.z = 0; this.k.down(0) }
  step(want, dt) { const W = this.W, c = this.c, n = this.n, f = Math.sqrt(2 * dt / 3); this.b += -this.b * dt / 3 + W.bias / MM * f * n(); this.r += -this.r * dt / 3 + W.rel * f * n(); this.z += -this.z * dt * 30 + W.tr / MM * Math.sqrt(60 * dt) * n()
    // no stop to lean on: for "all the way" people slide well past it (5 mm here)
    let to = place(c, want) * (1 + this.r); if (Math.abs(want) > .97) to = Math.sign(want) * (c.travel[want > 0 ? 1 : 0] + 5 / MM); if (want !== 0) to += this.b
    const at = this.k.o + to, w = W.w * (60 / Math.max(30, c.travel[1])) ** .35, a = w ** 2 * (at - this.p) - 2 * w * this.v;   // a longer way takes longer (Fitts)
    this.v = clamp(this.v + a * dt, -300 / MM, 300 / MM); this.p += this.v * dt; const o = this.k.o, v = this.k.move(Math.round((this.p + this.z) * 2) / 2); this.b -= .4 * (this.k.o - o); return v }   // a centre that moved under the thumb is only partly noticed
}
export function drive(feel, who, { car = 'app', lag = 0, help = 0, seed = 1, laps = 3, fw = FW, tc = null } = {}) {
  // tc: the vibration. kick mm: every pulse shakes the thumb. centre 0..1: how much of the lost centre a tick gives back. kerb: the driver steers away from a kerb he feels
  const tl = { ms: 0, n: 0, k: {}, t: 0 }; let felt = 0, away = 0, now = 0; const kn = rng(seed * 77 + 5), buzz = new Touch((ms, k) => { tl.ms += ms; tl.n++; tl.k[k] = (tl.k[k] || 0) + 1; if (!tc) return; for (const q of [S, P]) q.v += (tc.kick || 0) / MM * 40 * kn(); if (k === 'centre') S.b *= 1 - (tc.centre || 0); if (k === 'kerb' || k === 'scrape') { felt = h.t; away = Math.sign(c.e) } })
  const W = WHO[who], n = rng(seed * 31 + 7), h = new R.Heat(T, { mode: 'solo', seed, laps, help }), c = h.cars[0], S = new Thumb(feel.steer, W, n), P = new Thumb(feel.thr, W, n); if (car === 'car') h.me = fwCar(fw); h.go = true
  const dly = W.re + lag, hold = 1 / 30, hist = [], out = [], late = []; let nx = 0, aim = 0, ws = 0, wt = 1, hits = 0, e2 = 0, N = 0, rev = 0, dir = 0, ext = 0, res = 0, sp = 0; const lock = car === 'car' ? LOCK : 22, lk = lock * Math.PI / 180
  while (!h.over && h.t < laps * 60) { hist.push([h.t, c.dist, c.e, c.rel, c.v]); while (hist.length > 1 && hist[1][0] <= h.t - dly) hist.shift()
    if (h.t >= nx) { nx = h.t + hold; const [, d, e, rel, v] = hist[0]; let y = rel, p = d, x = e; const past = out.filter(o => o[0] > h.t - dly), m = Math.max(1, past.length), dt = Math.min(dly, h.t) / m
      for (let i = 0; i < m; i++) { const k = -(past[i]?.[1] || 0) * (1 - W.err) + help * T.near(p + 70).k; y += v * dt * (k - T.near(p).k); x += v * dt * Math.sin(y); p += v * dt }
      const look = Math.max(300, v * 2.2 * (dly + .06)), kr = T.near(p + 60).k * .5 + T.near(p + 200).k * .5, w = kr * (1 - help) - x * 2 / look ** 2 - y * 2 / look, a = clamp(Math.atan(-w * R.WB) / lk, -1, 1); let s = a; for (let i = 0; i < 6; i++) s -= (.5 * s + .5 * s ** 3 - a) / (.5 + 1.5 * s * s)
      if (tc?.kerb && h.t - felt > W.re - .04 && h.t - felt < W.re + .2) s = clamp(s + away * tc.kerb, -1, 1); aim += -aim * hold / .25 + W.aim * Math.sqrt(2 * hold / .25) * n(); ws = clamp(s + aim, -1, 1)
      // slower for a tight bend and when near the wall or pointing at it: a real use of the whole throttle and the brake
      let kk = 0; for (let j = 0; j < 8; j++) kk = Math.max(kk, Math.abs(T.near(p + j * 90).k)); const room = T.near(p).w - 25 - Math.abs(x + 250 * Math.sin(y)), go = clamp(W.cfd * (1.12 - kk * 130) + Math.min(0, room - 30) * .004, .35, 1), dv = c.v / 1250 - go; wt = go > .96 ? 1 : dv > .22 ? -clamp(dv * 1.6, .2, 1) : go
      out.push([h.t, Math.tan((.5 * ws + .5 * ws ** 3) * lk) / R.WB]); if (out.length > 40) out.shift() }
    const cur = { steer: S.step(ws, 1 / 120), thr: P.step(wt, 1 / 120) }; now = h.t * 1e3; buzz.stick('steer', cur.steer, S.k.raw, weight(c.slip), now); buzz.stick('thr', cur.thr, P.k.raw, 0, now); late.push([h.t, cur]); while (late.length > 1 && late[1][0] <= h.t - (car === 'app' ? 0 : .005)) late.shift(); h.update(1 / 120, late[0][1])
    for (const E of h.ev) if (E.k === 'hit') buzz.hit(E.f, now); buzz.road({ dist: c.dist, e: c.e, v: c.v, half: T.near(c.dist).w, lap: T.L, slip: c.slip, brake: c.v > 40 ? Math.max(0, -cur.thr) : 0, gravel: T.rally(((c.dist % T.L) + T.L) % T.L) }, now)
    const g = Math.sign(cur.steer - ext); if (Math.abs(cur.steer - ext) > .06) { if (g !== dir) { rev++; dir = g } ext = cur.steer } else if (g === dir) ext = cur.steer
    if (c.v > 200) { e2 += c.e ** 2; N++; sp += c.v } for (const E of h.ev) if (E.k === 'hit') hits++; if (c.stuck > 1.2) { h.marshal(); c.ve = c.del = 0; res++ } }
  const L = Math.max(1, c.times.length), lap = c.times.length ? h.t / L : 60; return { lap, hits: hits / L, rms: Math.sqrt(e2 / N), rev: rev / h.t, res: res / L, spins: (c.spins || 0) / L, v: sp / N, duty: tl.ms / h.t / 10, pps: tl.n / h.t, kinds: tl.k, T: h.t }
}
// every driver, in the simulator with and without the link delay and in the real car's model. Lower is better: seconds a lap, plus what a driver hates
export const SETS = [['app', 0, .2], ['app', .111, 0], ['car', .113, 0]]
export function score(feel, seeds, fw = FW, tc = null) { let J = 0; const rows = []; for (const [car, lag, help] of SETS) for (const who in WHO) { const r = { lap: 0, hits: 0, rms: 0, rev: 0, res: 0, spins: 0, v: 0, duty: 0, pps: 0 }, kinds = {}; for (const seed of seeds) { const q = drive(feel, who, { car, lag, help, seed, laps: 2, fw, tc }); for (const k in q.kinds) kinds[k] = (kinds[k] || 0) + q.kinds[k] / q.T / seeds.length; for (const k in r) r[k] += q[k] / seeds.length } const j = r.lap + 1.5 * r.hits + .03 * r.rms + .5 * r.rev; J += j / 9; rows.push({ car, lag, help, who, j, kinds, ...r }) } return { J, rows } }
// how long from "stop!" in the head to full brake at the car, thumb resting past full throttle
export function stop(feel, who, seed) { const W = WHO[who], P = new Thumb(feel.thr, { ...W }, rng(seed)); for (let i = 0; i < 240; i++) P.step(1, 1 / 120); let b = 0, z = 0; for (let i = 1; i < 120; i++) { const v = P.step(-1, 1 / 120); if (!z && v <= 0) z = i / 120; if (!b && v <= -.9) b = i / 120 } return [z, b] }
// how well a middle speed is held: spread of the throttle around 60 %
export function steady(feel, who, seed, want = .6, axis = 'thr') { const P = new Thumb(feel[axis], WHO[who], rng(seed)); let s = 0, n = 0; for (let i = 0; i < 1200; i++) { const v = P.step(want, 1 / 120); if (i > 120) { s += (v - want) ** 2; n++ } } return Math.sqrt(s / n) }
export const OLD = { app: { steer: { travel: [60, 60], dead: 2.4, curve: [0, 0], grip: 0, slack: 1e9 }, thr: { travel: [34, 58], dead: 2, curve: [0, 0], grip: 0, slack: 1e9 } }, car: { steer: { travel: [70, 70], dead: 3.5, curve: [0, 0], grip: 0, slack: 1e9 }, thr: { travel: [70, 70], dead: 3.5, curve: [0, 0], grip: 0, slack: 1e9 } } }
export async function pool(jobs) { const W = Math.min(os.cpus().length, jobs.length), out = []; let i = 0; await Promise.all(Array.from({ length: W }, () => new Promise((ok, no) => { const w = new Worker(fileURLToPath(import.meta.url), { workerData: 1 }); const next = () => { if (i >= jobs.length) { w.terminate(); return ok() } const k = i++; w.once('message', r => { out[k] = r; next() }); w.postMessage(jobs[k]) }; w.on('error', no); next() }))); return out }
if (!isMainThread) parentPort.on('message', ({ feel, seeds, fw, tc }) => parentPort.postMessage(score(feel, seeds, fw, tc)))
else if (process.argv[2] === 'base') { const t = Date.now(), r = await pool([OLD.app, OLD.car].map(feel => ({ feel, seeds: [1, 2, 3, 4, 5, 6] }))); r.forEach((x, i) => { console.log(['old app', 'old car page'][i], x.J.toFixed(2)); for (const q of x.rows) console.log('  ', q.car, q.lag, q.help, q.who.padEnd(9), ...['lap', 'hits', 'rms', 'rev', 'res', 'spins', 'v'].map(k => k + ' ' + q[k].toFixed(2))) }); console.log(Date.now() - t, 'ms') }
else if (process.argv[2] === 'search') {
  const KEY = [['steer', 'travel', [45, 72]], ['steer', 'dead', [1, 7]], ['steer', 'curve', [-.6, .6]], ['steer', 'grip', [0, 3]], ['steer', 'slack', [4, 60]], ['thr', 'up', [45, 84]], ['thr', 'down', [25, 80]], ['thr', 'dead', [2, 8]], ['thr', 'cu', [-.5, .6]], ['thr', 'cd', [-.5, .8]], ['thr', 'grip', [0, 3]], ['thr', 'slack', [4, 60]]]
  const mk = g => ({ steer: { travel: [g[0], g[0]], dead: g[1], curve: [g[2], g[2]], grip: g[3], slack: g[4] }, thr: { travel: [g[6], g[5]], dead: g[7], curve: [g[9], g[8]], grip: g[10], slack: g[11] } })
  const n = rng(5), u = () => .5 * (1 + Math.tanh(n())), lim = (v, i) => clamp(v, ...KEY[i][2]), t0 = Date.now(), seeds = [1, 2, 3, 4]; let mu = [64, 3, 0, .5, 12, 64, 45, 4, 0, 0, .5, 12], sd = KEY.map(k => (k[2][1] - k[2][0]) * .25), best
  // steering ends at 72 px: on the smallest phone the thumb has no more glass to the left of the centre
  // cross-entropy search: 32 settings a round, the best 8 set the next round; the same drivers and the same trembling for every setting
  for (let g = 0; Date.now() - t0 < (+process.argv[3] || 50) * 1000; g++) { const pop = [mu, ...Array.from({ length: 31 }, () => mu.map((m, i) => lim(m + sd[i] * n(), i)))], r = await pool(pop.map(p => ({ feel: mk(p), seeds: seeds.map(s => s + 10 * (g % 6)) }))), o = pop.map((p, i) => [r[i].J, p]).sort((a, b) => a[0] - b[0]), el = o.slice(0, 8)
    mu = mu.map((_, i) => el.reduce((a, e) => a + e[1][i], 0) / 8); sd = sd.map((s, i) => Math.max((KEY[i][2][1] - KEY[i][2][0]) * .03, .3 * s + .7 * Math.sqrt(el.reduce((a, e) => a + (e[1][i] - mu[i]) ** 2, 0) / 8))); best = o[0]; console.log(g, best[0].toFixed(2), r[0].J.toFixed(2), mu.map(x => +x.toFixed(2)).join(' ')) }
  console.log(KEY.map((k, i) => k[0] + '.' + k[1] + ' ' + mu[i].toFixed(2) + ' ±' + sd[i].toFixed(2)).join('\n')) }
else if (process.argv[2] === 'final') {   // the chosen setting against the old ones, and each choice taken back alone. Fresh drivers (seeds the search never saw)
  const F = FEEL, v = (a, o) => ({ ...F, [a]: { ...F[a], ...o } }), N = +process.argv[3] || 16, seeds = Array.from({ length: N }, (_, i) => 101 + i), half = k => seeds.filter((_, i) => i % 4 === k)
  const list = { 'old app': OLD.app, 'old car page': OLD.car, NEW: F, 'steer 60': v('steer', { travel: [60, 60] }), 'steer 50': v('steer', { travel: [50, 50] }), 'steer straight': v('steer', { curve: [0, 0] }), 'steer curve .4': v('steer', { curve: [.4, .4] }), 'steer grip 1.5': v('steer', { grip: 1.5 }), 'steer fixed centre': v('steer', { slack: 1e9 }), 'thr 58 34': v('thr', { travel: [34, 58] }), 'thr straight': v('thr', { curve: [0, 0] }), 'thr fixed centre': v('thr', { slack: 1e9 }), 'thr slack 8': v('thr', { slack: 8 }) }
  const names = Object.keys(list), jobs = names.flatMap(n => [0, 1, 2, 3].map(k => ({ feel: list[n], seeds: half(k), fw: n.startsWith('old') ? FW12 : FW }))), r = await pool(jobs), md = a => a.reduce((x, y) => x + y, 0) / a.length
  names.forEach((n, i) => { const q = r.slice(i * 4, i * 4 + 4), f = k => md(q.flatMap(x => x.rows.map(y => y[k]))); const t = [0, 1].map(j => md(Object.keys(WHO).flatMap(w => seeds.map(s => stop(list[n], w, s)[j])))), st = md(Object.keys(WHO).flatMap(w => seeds.map(s => steady(list[n], w, s)))), ss = md(Object.keys(WHO).flatMap(w => seeds.map(s => steady(list[n], w, s, .3, 'steer'))))
    console.log(n.padEnd(20), 'score', md(q.map(x => x.J)).toFixed(2), '±', (Math.sqrt(md(q.map(x => (x.J - md(q.map(x => x.J))) ** 2)) / 3)).toFixed(2), ...['lap', 'hits', 'rms', 'rev'].map(k => k + ' ' + f(k).toFixed(2)), ' lift ms', (t[0] * 1e3).toFixed(0), 'brake ms', (t[1] * 1e3).toFixed(0), ' hold 60 % ±' + (100 * st).toFixed(1), ' steer ±' + (100 * ss).toFixed(1))
    if (i < 3) for (let j = 0; j < 9; j++) { const g = k => md(q.map(x => x.rows[j][k])), y = q[0].rows[j]; console.log('     ', y.car, y.lag, y.who.padEnd(9), ...['lap', 'hits', 'rms', 'rev'].map(k => k + ' ' + g(k).toFixed(2))) } }) }
else if (process.argv[2] === 'brake') {   // firmware: what lifting and the brake stick do. coast = m/s2 when the throttle is let go
  const seeds = Array.from({ length: 16 }, (_, i) => 101 + i), list = [['v0.12', 0], ...[1.2, 2, 2.5, 3.2].map(c => ['new', c])], md = a => a.reduce((x, y) => x + y, 0) / a.length
  const r = await pool(list.flatMap(([brake, coast]) => [0, 1, 2, 3].map(k => ({ feel: FEEL, seeds: seeds.filter((_, i) => i % 4 === k), fw: { brake, coast } })))); list.forEach((l, i) => console.log(...l, [6, 7, 8].map(j => ['lap', 'hits', 'spins', 'rms'].map(k => k + ' ' + md(r.slice(i * 4, i * 4 + 4).map(x => x.rows[j][k])).toFixed(2)).join(' ')).join(' | '))) }

else if (process.argv[2] === 'touch' || process.argv[2] === 'race') {
  const N = +process.argv[3] || 12, seeds = Array.from({ length: N }, (_, i) => 301 + i), q4 = [0, 1, 2, 3].map(k => seeds.filter((_, i) => i % 4 === k)), md = a => a.reduce((x, y) => x + y, 0) / a.length, F = FEEL, st = (t, c, d = 3) => ({ ...F, steer: { ...F.steer, travel: [t, t], curve: [c, c], dead: d } })
  // touch: what the vibration does to the driving, each guess about people alone, from "only shakes the thumb" to all of it.  race: how quick the stick is against how well it drives
  const list = process.argv[2] === 'touch' ? { 'no vibration': [F, null], 'only shakes the thumb': [F, { kick: .05 }], 'shakes twice as much': [F, { kick: .1 }], 'centre felt': [F, { kick: .05, centre: .5 }], 'centre + kerb felt': [F, { kick: .05, centre: .5, kerb: .12 }] }
    : Object.fromEntries([[72, .25], [72, .1], [66, .25], [66, .1], [66, 0], [66, .25, 2], [60, .25], [60, .1], [60, 0], [54, .2], [72, .4], [60, .6]].map(a => [a.join(' / '), [st(...a), { kick: .05, centre: .5, kerb: .12 }]]))
  // left to right, half lock to half lock: the S-bends
  const flick = feel => md(Object.keys(WHO).flatMap(w => seeds.map(s => { const S = new Thumb(feel.steer, WHO[w], rng(s)); for (let i = 0; i < 120; i++) S.step(.5, 1 / 120); for (let i = 1; i < 120; i++) if (S.step(-.5, 1 / 120) <= -.45) return i / 120; return 1 })))
  const names = Object.keys(list), r = await pool(names.flatMap(n => q4.map(s => ({ feel: list[n][0], seeds: s, fw: FW, tc: list[n][1] }))))
  names.forEach((n, i) => { const q = r.slice(i * 4, i * 4 + 4), f = (k, a = [0, 1, 2, 3, 4, 5, 6, 7, 8]) => md(q.flatMap(x => a.map(j => x.rows[j][k]))), J = q.map(x => x.J), ss = md(Object.keys(WHO).flatMap(w => seeds.map(s => steady(list[n][0], w, s, .3, 'steer'))))
    console.log(n.padEnd(24), 'score', md(J).toFixed(2), '±', (Math.sqrt(md(J.map(x => (x - md(J)) ** 2)) / 3)).toFixed(2), ...['lap', 'hits', 'rms', 'rev'].map(k => k + ' ' + f(k).toFixed(2)), ' flick ms', (1e3 * flick(list[n][0])).toFixed(0), 'steer ±' + (100 * ss).toFixed(1))
    if (process.argv[2] === 'touch' && i === names.length - 1) for (let j = 0; j < 9; j++) { const y = q[0].rows[j], K = {}; for (const x of q) for (const k in x.rows[j].kinds) K[k] = (K[k] || 0) + x.rows[j].kinds[k] / 4; console.log('   ', y.car, y.lag, y.who.padEnd(9), 'pulses/s', f('pps', [j]).toFixed(1), 'motor on', f('duty', [j]).toFixed(1) + ' %', Object.entries(K).sort((a, b) => b[1] - a[1]).map(([k, v]) => k + ' ' + v.toFixed(2)).join(' ')) } }) }
