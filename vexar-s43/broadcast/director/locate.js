// Where is every car now? The hangar has no tracker: a car reports only the moment it passes a light line (hangar/TIMING.md).
// Between lines the place is calculated from the car's own pace. More lines on the track = a smaller error (numbers: README, eval.mjs).
// prof: share of the lap time at every 1/N of the lap (from recorded laps). lines: places of the lines as shares of the lap, the first is 0.
export class Locator {
  constructor({ L, prof, lap = 31, lines = [0] }) { Object.assign(this, { L, prof, lap, lines, cars: {} }) }
  #tau(u) { const n = this.prof.length - 1, x = Math.min(Math.max(u, 0), 1) * n, i = Math.min(n - 1, x | 0); return this.prof[i] + (this.prof[i + 1] - this.prof[i]) * (x - i) }
  #pos(tau) { const P = this.prof; let a = 0, b = P.length - 1; while (b - a > 1) { const m = a + b >> 1; P[m] <= tau ? a = m : b = m } return (a + (tau - P[a]) / Math.max(1e-9, P[b] - P[a])) / (P.length - 1) }
  start(i, t) { this.cars[i] = { n: 0, k: 0, t, pace: 1, std: .9, stop: 0, at: null } }
  cross(i, t) { const c = this.cars[i], m = this.lines.length, k = (c.k + 1) % m, a = this.#tau(this.lines[c.k]), b = k ? this.#tau(this.lines[k]) : 1, want = (b - a) * this.lap, r = (t - c.t) / want; if (c.n || c.k) { if (r < 1.2) c.pace += (r - c.pace) * .5 } else c.std = 0; c.k = k; if (!k) c.n++; c.t = t; c.stop = 0; c.at = null }
  halt(i, t, on) { const c = this.cars[i]; if (on && c.at == null) c.at = t; if (!on && c.at != null) { c.stop += t - c.at; c.at = null } }      // race control or a throttle at zero: the car is standing
  #u(i, t) { const c = this.cars[i], m = this.lines.length, next = c.k + 1 < m ? this.#tau(this.lines[c.k + 1]) : 1, e = (c.at ?? t) - c.t - c.stop - (c.std || 0); return Math.min(this.#tau(this.lines[c.k]) + Math.max(0, e) / (this.lap * c.pace), next - .002) }      // never past a line it has not crossed
  d(i, t) { return (this.cars[i].n + this.#pos(this.#u(i, t))) * this.L }
  v(i, t) { return Math.max(0, (this.d(i, t) - this.d(i, t - .25)) * 4) }
  late(i, t) { const c = this.cars[i], m = this.lines.length, next = c.k + 1 < m ? this.#tau(this.lines[c.k + 1]) : 1; return t - c.t - c.stop - (next - this.#tau(this.lines[c.k])) * this.lap * c.pace }
}
