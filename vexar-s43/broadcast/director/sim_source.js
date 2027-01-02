// The demo's race: the app's own heat model with nobody at the wheel, seen through the plan's own cameras.
import { Track, Heat } from '../../app_ui/app/race.js'
import { Director } from './director.js'
const NAMES = { 7: ['נועה', 'NOA'], 3: ['מאיה', 'MAYA'], 9: ['איתן', 'ETHAN'], 4: ['ליאו', 'LEO'], 5: ['סם', 'SAM'], 8: ['דנה', 'DANA'] }, ZOOM = 3      // a 4K camera cropped to a third is still a 720p picture
export class SimSource {
  constructor({ lap, meta, S3, secs = 150, count = 6 }) { Object.assign(this, { k: 'sim', track: new Track(lap.lap, lap.L, lap.row, lap.lineX), meta, S3, secs, count }); this.L = this.track.L }
  start(seed) { const h = this.h = new Heat(this.track, { secs: this.secs, level: 'pro', auto: true, grid: 1 + seed % 6, seed }); h.cars.sort((a, b) => a.gp - b.gp).splice(this.count); if (h.trouble) h.trouble.i %= h.cars.length; const N = Object.keys(NAMES), col = n => this.meta.liv.find(l => +l.n === +n)?.c; h.cars.forEach((c, i) => { c.num = N[(i + seed) % N.length] }); this.cars = h.cars.map((c, i) => ({ i, num: c.num, names: NAMES[c.num], col: col(c.num) })); this.pre = 7; this.ev = []; this.foc = null; this.fastT = null }
  get t() { return this.h.t }
  get lights() { return this.pre > 0 ? Math.min(5, Math.max(0, Math.floor((6 - this.pre) + .01))) : null }
  step(dt) { this.ev.length = 0; if (this.pre > 0) { this.pre -= dt; if (this.pre <= 0) { this.h.go = true; this.ev.push({ k: 'go' }) } return } const h = this.h; for (let q = dt; q > 0; q -= .05) { h.update(Math.min(.05, q)); for (const e of h.ev) { const i = h.cars.findIndex(c => c.num == e.n), j = h.cars.findIndex(c => c.num == e.m); if (e.k === 'pass' || e.k === 'lead') this.ev.push({ k: 'pass', car: i, other: e.k === 'lead' ? h.cars.indexOf(h.order[1]) : j, lead: e.k === 'lead', t: h.t - .3 }); else if (e.k === 'off') this.ev.push({ k: 'off', car: i, t: h.t }); else if (['clear', 'yellow', 'last_lap', 'win'].includes(e.k)) this.ev.push({ k: e.k, car: i, t: h.t }); else if (e.k === 'fastest') this.ev.push({ k: 'fastest', car: i, lap: e.lap, t: h.t }) } } h.cars.forEach((c, i) => { if (c.fin != null && !c.told) { c.told = true; this.ev.push({ k: 'fin', car: i, t: h.t }) } }) }
  world() { const h = this.h, o = h.order?.length ? h.order : h.rank(); return { t: h.t, phase: this.pre > 0 ? 'grid' : 'race', flag: h.yellow ? 'yellow' : null, left: h.left(), last: !!h.lastCall || h.left() === 0, cars: o.map(c => ({ i: h.cars.indexOf(c), num: c.num, d: c.dist, v: c.v, fin: c.fin, ob: true })), down: new Set() } }
  gaps() { return Object.fromEntries(this.h.cars.map((c, i) => [i, c.fin != null ? c.fin - Math.min(...this.h.cars.map(q => q.fin ?? 1e9)) : c.dist < 400 ? null : this.h.gap(c)])) }
  get lap() { return Math.max(1, Math.max(...this.h.cars.map(c => c.n)) + 1) }
  thr(i) { return this.h.cars[i].thr }
  get done() { return this.h.cars.every(c => c.fin != null) }
  result() { const o = this.h.rank(), b = Math.min(...o.map(c => c.best)); return o.map((c, k) => ({ i: this.h.cars.indexOf(c), gap: k ? '+' + (c.fin - o[0].fin).toFixed(2) : c.fin.toFixed(2), best: c.best < 1e9 ? c.best.toFixed(2) : '', fast: c.best === b })) }
  #state(t) { const h = this.h, n = h.cars.length; if (t == null || t >= h.t - .06) return h.cars.map(c => [c.dist, c.e, c.rel + (c.yaw || 0), c.thr < -.1 || c.spin > 0]); const u = Math.max(0, Math.min(h.rec.length - 1.01, t * 20)), i = u | 0, f = u - i, a = h.rec[i], b = h.rec[i + 1]; return Array.from({ length: n }, (_, k) => [0, 1, 2].map(j => a[k * 3 + j] + (b[k * 3 + j] - a[k * 3 + j]) * f)) }
  // draws the shot into a 2D picture. at: a moment in the past (replay)
  picture(x, shot, w, h, dt, at = null) {
    const S = this.S3, P = this.#state(at), A = P[shot.cars[0] ?? 0], B = P[shot.cars[1]] || A; S.tint(this.h.cars); S.place(P)
    if (S.w !== w || S.h !== h) S.size(w, h)
    if (shot.cam === 'on') { const c = P[shot.car]; S.fpv(c[0], c[1], c[2], 0, shot.car) }
    else { let f = shot.k === 'grid' || shot.k === 'finish' ? [shot.k === 'grid' ? -89 : 0, 0, 2.3] : Math.abs(A[0] - B[0]) < 1400 ? [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2, Math.max(1.25, (Math.abs(A[0] - B[0]) + 330) / 470)] : [A[0], A[1], 1.25]; if (shot !== this.fs) { this.fs = shot; this.foc = f } else { const k = 1 - Math.exp(-dt * 7), q = this.foc; this.foc = [f[0] + (q[0] - f[0]) * (1 - k) + 0, q[1] + (f[1] - q[1]) * k, q[2] + (f[2] - q[2]) * k * .4] } S.tv(shot.cam, ...this.foc)
      if (shot.cam !== 'C1') { const c = this.meta.cams.find(c => c.id === shot.cam), v = 2 * Math.atan(Math.tan(c.fov * Math.PI / 360) / ZOOM * 9 / 16) * 180 / Math.PI; if (S.cam.fov < v) { S.cam.fov = v; S.cam.updateProjectionMatrix() } } }
    S.render(); x.drawImage(S.r.domElement, 0, 0, w, h)
  }
}
export { Director }
