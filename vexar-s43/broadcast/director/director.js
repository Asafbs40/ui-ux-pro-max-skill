// The VEXAR broadcast director. Pure logic: no screen, no network, so it runs in the browser and in Node (eval.mjs, test_director.mjs).
// It reads the race several times a second, asks a small trained model where the next pass is coming, scores every shot every camera can give,
// and cuts to the best one. It never sends anything to a car or a driver.
// World: { t, phase: 'grid'|'race'|'done', flag: null|'yellow'|'red', off: car index|null, left: seconds to the end of time, last: last lap has begun,
//          cars: [{ i, num, d (mm since the start line, laps included), v (mm/s), fin, ob (onboard picture healthy) }] in race order, down: Set of cameras without a healthy picture }
const sig = x => 1 / (1 + Math.exp(-x)), clamp = (x, a, b) => x < a ? a : x > b ? b : x
export const RULE = { min: 3, max: 7.8, maxBattle: 14, lost: .5, look: 4, unseen: 40, replayEvery: 30, replayLen: 2.6, finishLead: 2.6, wideEvery: 75, pass: 3.2, fight: .8, near: .3, dur: 4.5, lock: .17, stay: .6, on: .95 }      // tuned on training heats only (tune.mjs)
const R0 = { empty: 1, past: 200 }
export const PAN = 900      // mm of road on each side of the subject that a close picture still holds

// ---- will the car behind pass in the next 5 seconds? logistic regression, weights from train.mjs
export const features = (g, close, pos, bunch, late) => [1, g, Math.exp(-g / .18), Math.exp(-g / .6), clamp(close, -.3, .3) * Math.exp(-g / .8), pos === 0 ? 1 : 0, bunch ? 1 : 0, late ? 1 : 0]
export const pPass = (w, x) => sig(x.reduce((s, q, i) => s + q * w[i], 0))

export class Director {
  constructor({ L, vis, weights, onlyOnboardReplay = false }) { Object.assign(this, { L, vis, w: weights, onlyOn: onlyOnboardReplay }); this.reset() }
  reset() { Object.assign(this, { shot: null, log: [], gaps: {}, air: {}, seen: {}, used: {}, moments: [], order: null, tReplay: -99, lastT: null, hold: false, pin: null, finT: -99, offT: -99, offCar: null, startT: null, stories: [], board: [], t: 0 }) }
  see(d) { const n = this.vis.length; return this.vis[Math.floor(((d / this.L) % 1 + 1) % 1 * n)] }
  // seconds from now that a camera keeps this car, looking ahead at its present speed. 0 = not in the picture now
  keeps(cam, c, max = this.R.look) { if (!this.see(c.d).includes(cam)) return 0; for (let q = .25; q <= max; q += .25) if (!this.see(c.d + c.v * q).includes(cam)) return q - .25; return max }
  get R() { return RULE }

  read(W) {      // the race as stories, each with a value
    const S = [], C = W.cars.filter(c => c.fin == null), R = this.R, { t } = W
    if (W.phase === 'grid') return [{ k: 'grid', cars: [W.cars[0]], val: 5, why: 'grid' }]
    if (this.startT == null) this.startT = t
    const lead = W.cars[0], dLine = ((-lead.d % this.L) + this.L) % this.L
    if (W.last && lead.fin == null && dLine / Math.max(lead.v, 300) < R.finishLead) S.push({ k: 'finish', cars: [lead, C[1] || lead], val: 6, why: 'finish' })
    if (W.cars.some(c => c.fin != null)) { const next = C[0], dn = next ? ((-next.d % this.L) + this.L) % this.L / Math.max(next.v, 300) : 99; if (t - this.finT < 1 || dn < 1.5) S.push({ k: 'finish', cars: [next || lead], val: 5, why: 'finish' }) }
    if (t - this.startT < 5) S.push({ k: 'start', cars: [C[Math.min(1, C.length - 1)] || lead, C[C.length - 1] || lead], val: 4, why: 'start' })
    if (this.offCar != null && t - this.offT < 5) { const c = C.find(c => c.i === this.offCar); c && S.push({ k: 'off', cars: [c], val: 2.1, why: 'off' }) }
    C.forEach((b, j) => {
      const a = C[j - 1], deb = t - (this.seen[b.i] ?? this.startT)
      if (a) { const dist = a.d - b.d, g = Math.max(0, dist) / Math.max(b.v, 400), key = b.i + '>' + a.i, h = this.gaps[key] ||= []; h.push([t, g]); while (h.length > 2 && t - h[0][0] > 2) h.shift(); const close = h.length > 4 ? (h[0][1] - g) / Math.max(.5, t - h[0][0]) : 0
        const p = pPass(this.w, features(g, close, j - 1, C[j + 1] && (b.d - C[j + 1].d) / Math.max(b.v, 400) < .5, W.last || W.left < 30)); if (g < 2.2) S.push({ k: 'battle', cars: [a, b], g, p, val: (R.pass * p + R.fight * Math.exp(-g / R.near)) * ([1.35, 1.12, 1][j - 1] ?? .92), why: p > .5 ? 'pass' : 'battle' }) }
      S.push({ k: 'car', cars: [b], val: .16 + (j === 0 ? .1 : 0) + (deb > R.unseen ? 2.4 : .55 * Math.pow(deb / R.unseen, 2)), why: deb > R.unseen * .6 ? 'unseen' : j === 0 ? 'leader' : 'car' })
    })
    return S.sort((a, b) => b.val - a.val)
  }
  // every picture that can tell a story: how good it is there
  shots(s, W) {
    const out = [], [a, b = a] = s.cars, near = Math.abs(a.d - b.d), ok = id => !W.down?.has(id), R = this.R
    if (s.k === 'grid') { const o = ['C3', 'C4', 'C1'].filter(ok).map((cam, i) => ({ cam, q: 1 - i * .2, dur: 9 })); return o.length || !a.ob ? o : [{ cam: 'on', car: a, q: .5, dur: 9 }] }
    if (s.k === 'finish') return ['C4', 'C3', 'C9', 'C1'].filter(ok).map((cam, i) => ({ cam, q: 1 - i * .2, dur: 4 }))
    if (s.k === 'start' && W.t - this.startT < 2.2 && ok('C3')) out.push({ cam: 'C3', q: 1.2, dur: 2 })
    this.see(a.d).forEach((cam, i) => { if (!ok(cam)) return; const da = this.keeps(cam, a), db = a === b ? da : this.keeps(cam, b), both = near < PAN * 1.5 && db > 0, dur = both ? Math.min(da, db) : da; if (dur < .5) return; out.push({ cam, q: (1 - .1 * i) * (a === b ? 1 : both ? 1 - near / 9000 : .35) * (.35 + .65 * Math.min(1, dur / R.dur)), dur }) })
    if (b.ob && a !== b && near > 110 && near < 1700) out.push({ cam: 'on', car: b, q: R.on - .35 * Math.abs(near - 380) / 1700, dur: R.look })      // from the car behind: the one in front fills the picture
    if (a.ob && a !== b && near < 1100) out.push({ cam: 'on', car: a, q: .3, dur: R.look })
    if (a === b && a.ob) out.push({ cam: 'on', car: a, q: s.k === 'off' ? .5 : .72, dur: R.look })
    if (ok('C1')) out.push({ cam: 'C1', q: W.t - (this.used.C1 ?? this.startT ?? 0) > R.wideEvery ? 1.3 : .22, dur: 5 })
    return out
  }
  stillGood(W) { const s = this.shot, c = W.cars.find(c => c.i === s.car); if (s.cam === 'on') { if (!c?.ob) return false; if (s.k !== 'battle' || c.fin != null) return true; const o = W.cars.filter(q => q.i !== s.car && s.cars.includes(q.i)); const ahead = o.some(q => q.d - c.d > -R0.past && q.d - c.d < 2200); if (ahead) this.emptyT = null; else this.emptyT ??= W.t; return ahead || W.t - this.emptyT < R0.empty }      // after the pass the car in front has nobody in its picture
     if (W.down?.has(s.cam)) return false; if (s.cam === 'C1' || ['grid', 'finish'].includes(s.k) || s.k === 'start' && s.cam === 'C3' && W.t - s.t0 < 3) return true; return s.cars.some(i => { const q = W.cars.find(c => c.i === i); return q && this.see(q.d).includes(s.cam) }) }
  event(e, W) {      // from timing and race control: { k: 'pass'|'off'|'fin'|'clear'|'fastest', car, other, t }
    if (e.k === 'off') { this.offT = e.t; this.offCar = e.car } if (e.k === 'clear') this.offCar = null; if (e.k === 'fin') this.finT = e.t
    if (['pass', 'off'].includes(e.k) && !(e.approx && e.k === 'pass')) {      // approx: the line only tells that a pass happened, not when, so there is nothing to replay
      const c = W.cars.find(c => c.i === e.car), pos = W.cars.indexOf(c); this.moments.push({ ...e, val: e.k === 'off' ? 1.4 : [1.6, 1.2, 1][pos] ?? .8, d: c?.d, live: !!this.shot && this.shot.cars.includes(e.car) && !this.shot.replay && this.shot.cam !== 'C1' }) }
  }
  #replay(W) {
    const { t } = W, R = this.R; this.moments = this.moments.filter(m => t - m.t < 24); if (t - this.tReplay < R.replayEvery || W.last || W.left < 25 || W.flag || t - this.startT < 15 || !this.shot || t - this.shot.t0 < R.min) return null
    if (this.stories.some(s => s.p > .42 || s.val > 1.5 && s.k !== 'car')) return null; const m = this.moments.filter(m => t - m.t > 1.6).sort((a, b) => b.val + (b.live ? 0 : .5) - a.val - (a.live ? 0 : .5))[0]; if (!m) return null
    const liveCam = m.live ? this.log.findLast(s => s.t0 <= m.t)?.cam : null, cams = this.onlyOn ? [] : this.see(m.d).filter(id => !W.down?.has(id)), cam = cams.find(c => c !== liveCam) || (m.other != null ? 'on' : cams[0]) || 'on'; this.moments = this.moments.filter(q => q !== m); this.tReplay = t
    return { cam, car: cam === 'on' ? m.other ?? m.car : m.car, cars: [m.car, m.other].filter(x => x != null), k: 'replay', why: m.k === 'off' ? 'replayOff' : 'replayPass', replay: { from: m.t - 1.7, to: m.t + .9, speed: .5 } }
  }
  cutTo(s, W) { if (this.shot) this.used[this.shot.cam + (this.shot.cam === 'on' ? this.shot.car : '')] = W.t; if (this.shot?.cam === 'C1' || s.cam === 'C1') this.used.C1 = W.t; this.emptyT = null; this.shot = { ...s, t0: W.t }; this.log.push(this.shot); return this.shot }
  tick(W) {      // returns the shot that should be on air now
    const { t } = W, R = this.R, dt = this.lastT == null ? 0 : clamp(t - this.lastT, 0, .5); this.lastT = t; this.t = t; const st = this.stories = this.read(W)
    if (this.shot && !this.shot.replay) { const on = this.shot.cam === 'on' ? [this.shot.car] : this.shot.cam === 'C1' ? [] : W.cars.filter(c => this.shot.cars.includes(c.i) && this.see(c.d).includes(this.shot.cam)).map(c => c.i); for (const i of on) { this.air[i] = (this.air[i] || 0) + dt; if (t - this.shot.t0 > 1.5) this.seen[i] = t } }
    if (this.pin) { const c = W.cars.find(c => c.i === this.pin.car) || W.cars[0], on = this.pin.cam === 'on'; const bad = on ? !c.ob : W.down?.has(this.pin.cam); if (!bad) { if (this.shot?.pin !== this.pin) this.cutTo({ cam: this.pin.cam, car: c.i, cars: [c.i], k: 'pin', why: 'producer', pin: this.pin }, W); return this.shot } }      // the producer decides. Only a dead picture overrides that
    if (this.shot?.k === 'finish' && st.some(s => s.k === 'finish') && this.shot.cam !== 'on') return this.shot
    const B = this.board = [], rec = this.shot, age = rec ? t - rec.t0 : 99
    for (const s of st.slice(0, 7)) for (const x of this.shots(s, W)) {
      const car = x.car?.i ?? s.cars[0].i, key = x.cam + (x.cam === 'on' ? car : ''), same = rec && !rec.replay && rec.cam === x.cam && (x.cam !== 'on' || rec.car === car) && (x.cam === 'C1' || rec.cars.some(i => s.cars.some(c => c.i === i)))
      const ago = t - (this.used[key] ?? -99); let v = s.val * x.q; if (!same && s.val < 3) { v *= ago < 10 ? .72 : 1; v *= x.cam === 'on' && rec?.cam === 'on' ? .8 : 1; v *= rec?.cam === x.cam && x.cam !== 'on' ? .7 : 1 } B.push({ s, cam: x.cam, car, v, same })
    }
    B.sort((a, b) => b.v - a.v); const cur = B.find(b => b.same), best = B.find(b => !b.same) || B[0]; if (!best) return rec
    const go = b => this.cutTo({ cam: b.cam, car: b.car, cars: b.s.cars.map(c => c.i), k: b.s.k, why: b.s.why, p: b.s.p, g: b.s.g }, W)
    if (!rec) return go(B[0])
    if (rec.replay) { const len = (rec.replay.to - rec.replay.from) / rec.replay.speed, hot = st.some(s => s.p > .6 && s.g < .25 || s.k === 'off' || s.k === 'finish'); return age >= len || W.flag && age > .6 || hot && age > 1.2 ? go(B[0]) : rec }
    const good = this.stillGood(W); if (!good && (age > R.lost || rec.cam === 'on' || W.down?.has(rec.cam))) return go(best)
    if (this.hold) return rec
    const urgent = best.s.val >= 4 && (best.s.k === 'finish' || !(cur && cur.s.val >= 4)) && !(rec.k === best.s.k && good); if (urgent && age > .8) return go(best); if (age < (rec.k === 'finish' && !st.some(s => s.k === 'finish') ? 1.5 : R.min)) return rec
    if (rec.k === 'battle' && good && age < R.maxBattle + 3) { const [a, b] = rec.cars.map(i => W.cars.find(c => c.i === i)); if (a && b && a.fin == null && b.fin == null && Math.abs(a.d - b.d) / Math.max(b.v, 400) < R.lock && (rec.cam === 'on' || this.see(a.d).includes(rec.cam) && this.see(b.d).includes(rec.cam))) return rec }      // side by side: never leave now
    const rp = this.#replay(W); if (rp) return this.cutTo(rp, W)
    const max = rec.k === 'battle' ? R.maxBattle : R.max, stay = (cur?.v ?? .1) * (1 + R.stay * (1 - age / max)) + (age < max ? .12 : -.3); return best.v > stay ? go(best) : rec
  }
}
