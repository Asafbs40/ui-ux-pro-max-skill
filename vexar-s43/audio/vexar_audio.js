// VEXAR sound: everything is synthesised on the device. No files, no licences, no network. Web Audio only.
//   const A = new VexarAudio(ctx);  A.engine(v, throttle, slip)  A.beep('light'|'go')  A.flag('yellow')  A.duck(seconds)  A.music(level)
// Three mixes share it: driver, viewer, room.
export const MIX = {      // 0..1 per bus. duck: how far music and engine fall under speech or a safety sound
  driver: { cue: 1, engine: .62, voice: .95, music: 0, duck: .35 }, viewer: { cue: .5, engine: .38, voice: 1, music: .3, duck: .32 }, room: { cue: .5, engine: 0, voice: 1, music: .5, duck: .3 } }
export class VexarAudio {
  constructor(ctx, out = ctx.destination) {
    this.c = ctx; const g = v => { const n = ctx.createGain(); n.gain.value = v; return n }
    this.lim = ctx.createDynamicsCompressor(); this.lim.threshold.value = -9; this.lim.knee.value = 6; this.lim.ratio.value = 12; this.lim.attack.value = .003; this.lim.release.value = .16
    this.master = g(.8); this.lim.connect(this.master).connect(out); this.bus = {}; this.dk = g(1); this.dk.connect(this.lim); for (const k of ['cue', 'engine', 'voice', 'music']) { this.bus[k] = g(0); this.bus[k].connect(k === 'engine' || k === 'music' ? this.dk : this.lim) }
    this.nb = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate); const d = this.nb.getChannelData(0); let s = 1; for (let i = 0; i < d.length; i++) { s = s * 16807 % 2147483647; d[i] = s / 1073741823.5 - 1 }
    this.duckTo = .35; this.style = 'motor'; this.#motor(g); this.lvl = {}
  }
  mix(m, user = {}) { const M = { ...MIX[m], ...user }; for (const k in this.bus) this.bus[k].gain.setTargetAtTime(M[k], this.c.currentTime, .05); this.duckTo = M.duck; this.lvl = M }
  noise() { const n = this.c.createBufferSource(); n.buffer = this.nb; n.loop = true; return n }
  #motor(g) {      // four-stroke flavour from uneven partials, plus a body filter that opens with the throttle, plus tyre noise
    const c = this.c, w = (a) => c.createPeriodicWave(new Float32Array(a.length), new Float32Array(a)), o = this.o = [c.createOscillator(), c.createOscillator(), c.createOscillator()]
    o[0].setPeriodicWave(w([0, .9, .75, .32, .6, .2, .34, .12, .22, .1, .12])); o[1].setPeriodicWave(w([0, .5, .1, .45, .05, .3, .05, .16])); o[2].type = 'triangle'
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.Q.value = 1.1; this.lp.frequency.value = 500; const sh = c.createWaveShaper(), cv = new Float32Array(513); for (let i = 0; i < 513; i++) cv[i] = Math.tanh((i / 256 - 1) * 2.1) * .8; sh.curve = cv
    this.eg = g(0); const a = [.42, .25, .3].map(g); o.forEach((x, i) => { x.frequency.value = 60; x.connect(a[i]).connect(sh); x.start() }); sh.connect(this.lp).connect(this.eg).connect(this.bus.engine)
    this.tb = c.createBiquadFilter(); this.tb.type = 'bandpass'; this.tb.frequency.value = 1500; this.tb.Q.value = .8; this.tg = g(0); const n = this.noise(); n.connect(this.tb).connect(this.tg).connect(this.bus.engine); n.start()
  }
  // v: speed 0..1 of the class limit, thr 0..1 from the thumb (0 ms away), slip 0..1. Pitch only ever follows real speed: that is what lets a driver hear it.
  engine(v, thr, slip = 0, at = this.c.currentTime) {
    let r = v; if (this.style === 'rally') { const G = [0, .3, .5, .72, 1.01]; let k = 0; while (k < 3 && v >= G[k + 1]) k++; r = .42 + .58 * (v - G[k] * .55) / (G[k + 1] - G[k] * .55) * (k ? 1 : .95) - (k ? .1 : .38 * (1 - v / .3)) }
    const f = 46 + 118 * Math.max(0, r) + 7 * thr; this.o[0].frequency.setTargetAtTime(f, at, .025); this.o[1].frequency.setTargetAtTime(f * 1.503, at, .025); this.o[2].frequency.setTargetAtTime(f * .5, at, .025)
    this.lp.frequency.setTargetAtTime(330 + 1900 * thr + 900 * v, at, .03); this.eg.gain.setTargetAtTime(.2 + .32 * thr + .18 * v, at, .03); this.tg.gain.setTargetAtTime(.045 * v + .22 * Math.max(0, slip - .35) * v, at, .05); this.tb.frequency.setTargetAtTime(900 + 1500 * v, at, .05)
  }
  idle(at = this.c.currentTime) { this.eg.gain.setTargetAtTime(0, at, .12); this.tg.gain.setTargetAtTime(0, at, .12) }
  tone(f, t, d, v, type = 'square', bus = 'cue', lp = 3800) { const c = this.c, o = c.createOscillator(), g = c.createGain(), q = c.createBiquadFilter(); q.frequency.value = lp; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .004); g.gain.setValueAtTime(v, t + d); g.gain.linearRampToValueAtTime(0, t + d + .03); o.connect(q).connect(g).connect(this.bus[bus]); o.start(t); o.stop(t + d + .05) }
  beep(k, t = this.c.currentTime) { k === 'go' ? this.tone(1046, t, .55, .34) : this.tone(523, t, .14, .28) }
  flag(k, t = this.c.currentTime) { if (k === 'yellow') { for (const i of [0, 1, 2]) { this.tone(880, t + i * .26, .09, .36); this.tone(660, t + i * .26 + .12, .09, .36) } } else { this.tone(660, t, .1, .26, 'triangle'); this.tone(990, t + .12, .2, .26, 'triangle') } this.duck(.95, t) }
  duck(s, t = this.c.currentTime) { const g = this.dk.gain; if ((this.dEnd || 0) > t + s) return; this.dEnd = t + s; g.cancelScheduledValues(t); g.setTargetAtTime(this.duckTo, t, .03); g.setTargetAtTime(1, t + s, .18) }
  // ---- music: our own piece, written here. 104 beats a minute, D minor, 4 layers that follow the race instead of the driver
  music(on, t = this.c.currentTime) { this.mOn = on; if (on) { this.mt = t + .05; this.bar16 = 0 } }
  tick(level, ahead = .25) {      // call often. level 0..3: how much is happening
    if (!this.mOn) return; const c = this.c, S = 60 / 104 / 4, hz = n => 440 * 2 ** ((n - 69) / 12), B = 'music'; if (this.mt < c.currentTime - .5) this.mt = c.currentTime + .05
    while (this.mt < c.currentTime + ahead) {
      const i = this.bar16 % 16, bar = this.bar16 >> 4, ch = [38, 34, 41, 36][(bar >> 1) % 4], t = this.mt, up = level
      if ([0, 3, 6, 8, 11, 14].includes(i)) this.tone(hz(ch + (i === 11 ? 12 : i === 14 ? 7 : 0)), t, S * 1.3, .34, 'sawtooth', B, 260 + 160 * up)
      if (i === 0 && bar % 2 === 0) for (const n of [24, 27 + (ch === 38 ? 0 : 1), 31]) this.pad(hz(ch + n), t, S * 31)
      if (up >= 1 && i % 4 === 0) this.kick(t); if (up >= 1 && i % 4 === 2) this.hat(t, .10, .04); if (up >= 2 && (i === 4 || i === 12)) this.hat(t, .30, .13, 1700); if (up >= 2 && i % 2) this.hat(t, .05, .025)
      if (up >= 2) { const a = [24, 31, 36, 27, 34, 36, 31, 39][(this.bar16 * 3) % 8]; i % 2 === 0 && this.tone(hz(ch + a + (ch !== 38 && a % 12 === 3 ? 1 : 0)), t, S * .7, .085, 'square', B, 1500 + 500 * up) }
      if (up >= 3 && bar % 2 && [0, 6, 10].includes(i)) this.tone(hz(ch + 36 + { 0: 7, 6: 12, 10: 5 }[i]), t, S * 3, .10, 'sawtooth', B, 2600)
      this.mt += S; this.bar16++ }
  }
  pad(f, t, d) { const c = this.c, g = c.createGain(), q = c.createBiquadFilter(); q.frequency.value = 900; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.05, t + d * .3); g.gain.linearRampToValueAtTime(0, t + d); for (const x of [-5, 5]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; o.detune.value = x; o.connect(q); o.start(t); o.stop(t + d) } q.connect(g).connect(this.bus.music) }
  kick(t) { const c = this.c, o = c.createOscillator(), g = c.createGain(); o.frequency.setValueAtTime(130, t); o.frequency.exponentialRampToValueAtTime(44, t + .1); g.gain.setValueAtTime(.6, t); g.gain.exponentialRampToValueAtTime(.001, t + .24); o.connect(g).connect(this.bus.music); o.start(t); o.stop(t + .25) }
  hat(t, v, d, f = 7000) { const n = this.noise(), q = this.c.createBiquadFilter(), g = this.c.createGain(); q.type = f > 4000 ? 'highpass' : 'bandpass'; q.frequency.value = f; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.001, t + d); n.connect(q).connect(g).connect(this.bus.music); n.start(t, (t * 7.3) % 1); n.stop(t + d + .02) }
}
