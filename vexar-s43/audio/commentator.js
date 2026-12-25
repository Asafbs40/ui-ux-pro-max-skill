// Turns timing data into lines. No sound in here, so it can be tested without a browser.
// Rules: 1. the most important line wins, 2. a line that is too old is dropped, 3. a driver hears speech only on a straight,
// 4. never the same wording twice in a row, 5. quiet is allowed.
export class Commentator {
  constructor(bank, who, { gap = who === 'driver' ? 4 : 2.8, stale = who === 'driver' ? 2.5 : 3.5, quiet = 11 } = {}) { Object.assign(this, { bank: bank[who], who, gap, stale, quiet, q: [], used: {}, free: 0, order: 0 }) }
  push(ev, t, v = {}) { const b = this.bank[ev]; if (b) this.q.push({ ev, t, v, prio: b.prio, k: this.order++ }) }
  // ctx: { straight, lang }. dur: seconds a text takes. Returns { ev, text } or null
  next(t, ctx, dur = estimate) {
    this.q = this.q.filter(e => t - e.t <= this.stale + (e.prio >= 9 ? 3 : 0)); const urgent = this.q.some(e => e.prio >= 10)
    if (t < this.free - (urgent ? this.gap : 0)) return null; if (this.who === 'driver' && !ctx.straight) return null
    let e = this.q.sort((a, b) => b.prio - a.prio || b.k - a.k)[0]
    if (!e && this.who !== 'driver' && t - this.free > this.quiet - this.gap) e = { ev: 'fact', v: {}, prio: 1 }
    if (!e) return null; this.q = this.q.filter(x => x !== e && x.ev !== e.ev)
    const L = this.bank[e.ev][ctx.lang], u = this.used[e.ev] = ((this.used[e.ev] ?? -1) + 1) % L.length, text = L[u].replace(/\{(\w)\}/g, (_, k) => e.v[k]); this.free = t + dur(text, ctx.lang) + this.gap; return { ev: e.ev, text, v: e.v, i: u }
  }
}
export const estimate = (s, lang) => .35 + s.split(/\s+/).length * (lang === 'he' ? .42 : .36)
// Race state from the distance each car has covered (mm at a fixed rate): order, passes, laps. In the hangar the same events come from the timing gate and the car tracker.
export class Race {
  constructor(R) { Object.assign(this, { R, n: 0, order: null, best: Infinity, own: Infinity, laps: R.cars.map(() => ({ k: 0, t: 0 })), done: false, seen: {}, me: null }) }
  pos(i, t) { const p = this.R.cars[i].p, x = Math.min(Math.max(t, 0) * this.R.hz, p.length - 1), a = x | 0; return p[a] + ((p[a + 1] ?? p[a]) - p[a]) * (x - a) }
  step(t, emit) {      // emit(event, values, forDriver)
    const { R } = this, P = R.cars.map((c, i) => Math.min(this.pos(i, t), R.laps * R.lap)), num = i => R.cars[i].num, fin = R.cars.map(c => c.p.length / R.hz)
    if (this.done) return P; const ord = P.map((_, i) => i).sort((a, b) => P[b] - P[a] || fin[a] - fin[b])
    const say = (k, every) => (this.seen[k] ?? -99) < t - every && (this.seen[k] = t, true)
    if (!this.order) { this.order = ord; emit('start', {}) }
    if (t <= 4) this.order = ord
    else for (let i = 1; i < this.order.length; i++) { const o = this.order, a = o[i], b = o[i - 1], end = P[a] >= R.laps * R.lap; if (end ? P[b] >= R.laps * R.lap && fin[a] < fin[b] || P[b] < P[a] : P[a] - P[b] > 90) { o[i] = b; o[i - 1] = a; if (!end && i > 1 && i < 6 && say('pass' + a, 6)) emit('pass', { n: num(a), m: num(b) }) } }      // a pass counts when a whole car length is gained
    const L0 = this.order[0]; if (t > 4) { if (this.head !== L0) { this.head = L0; this.since = t } if (this.said !== L0 && t - this.since > .8 && P[L0] < R.laps * R.lap) { this.said = L0; emit('lead', { n: num(L0) }) } }
    const r = this.order.indexOf(0) + 1; if (t > 4 && this.me && r !== this.me) { r < this.me && emit('p_up', { n: r }, true); this.me = r } else this.me ||= t > 4 ? r : null
    if (t > 8 && say('gap', 14)) for (let i = 1; i < 4; i++) { const g = (P[this.order[i - 1]] - P[this.order[i]]) / (R.lap / 34); if (g > .05 && g < .5) { emit('gap', { n: num(this.order[i]), m: num(this.order[i - 1]) }); break } }
    R.cars.forEach((c, i) => { const L = this.laps[i], k = Math.floor(P[i] / R.lap + 1e-6); if (k > L.k) { const T = t - L.t; L.k = k; L.t = t; if (k >= R.laps) { if (!this.won) { this.won = true; emit('win', { n: num(i) }) } if (i === 0) emit('finish', { n: this.order.indexOf(0) + 1 }, true) } else { if (T < this.best - .02) { const f = this.best < Infinity; this.best = T; f && k > 1 && emit('fastest', { n: num(i) }) } if (i === 0) { k > 1 && T < this.own && emit('best', {}, true); this.own = Math.min(this.own, T); k === R.laps - 1 && emit('last_lap', {}, true) } if (k === R.laps - 1 && !this.ll) { this.ll = true; emit('last_lap', { n: num(i) }) } } }
      const stop = t > 3 && P[i] < R.laps * R.lap - 100 && P[i] - this.pos(i, t - .5) < 60; if (stop && say('off' + i, 8)) emit('off', { n: num(i) }) })
    if (P.every(p => p >= R.laps * R.lap)) this.done = true; return P
  }
}
