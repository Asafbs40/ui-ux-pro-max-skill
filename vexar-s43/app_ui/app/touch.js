// What the thumbs feel. One small motor in the phone, on or off, no strength control: so a pulse says what it is by its length and by its rhythm.
// The rhythm is locked to the road, not to a clock: kerb blocks come as fast as the car drives over them, and slow down with it.
// Nothing here touches the command: it is worked out after the command has left. Tuned with firmware/tools/feel_sim.mjs touch.
export const KERB_MM = 68.3; // one red and one white block, measured in the track model (public/sim/summit.bin)
// Where the red and white blocks lie, mm along the lap. Key: side of the road, 1 = left.
export const KERBS = {
  1: [
    [3893, 6898],
    [15106, 16481],
    [17078, 19142],
    [20694, 20840],
    [25850, 27901],
    [33393, 34240],
  ],
  "-1": [
    [0, 713],
    [4912, 7080],
    [14489, 15060],
    [16595, 19869],
    [24076, 24374],
    [26823, 28587],
    [34028, 34240],
  ],
};
/**
 * How heavy a real steering wheel is at a share x of the front tyres' grip (brush tyre model: force times pneumatic trail).
 * It grows early, is heaviest at 58 % of the grip, and goes light before the grip ends. 1 = the heaviest it gets.
 */
export const weight = (x) => {
  const q = 1 - Math.cbrt(1 - Math.min(1, Math.abs(x)));
  return (q * (1 - q) ** 3) / 0.10546875;
};
/** Share of the grip where the steering starts to go light: from here on the tyres scrub. */
export const LIGHT = 0.58;
// ms: length of a pulse. Shorter than 10 ms many motors do not move. rank: a stronger message interrupts a weaker one, never the other way.
export const PULSE = {
  stone: { ms: 10, rank: 1 }, // the cast gravel of the rally half
  notch: { ms: 10, rank: 2 }, // the stick turns against a load
  scrub: { ms: 12, rank: 3 }, // the front tyres slide over the road
  brake: { ms: 14, rank: 3 }, // hard on the brake
  centre: { ms: 12, rank: 4 }, // the stick is straight, or the thumb goes from throttle to brake
  join: { ms: 20, rank: 4 }, // tarmac to gravel and back
  kerb: { ms: 18, rank: 5 },
  scrape: { ms: 16, rank: 6 }, // along the wall
  stop: { ms: 16, rank: 6 }, // the end of the travel
  hit: { ms: 30, rank: 8 }, // 30..90 by how hard
};
const REST = 14; // ms the motor needs to fall still, or two pulses become one hum
const hash = (i) => {
  const x = Math.sin(i * 127.1) * 43758.5453;
  return x - Math.floor(x);
}; // the stones lie in the same place on every lap
export class Touch {
  /** play(ms, kind): called for every pulse that is really given. */
  constructor(play) {
    this.play = play;
    this.gain = 1; // longer pulses for a phone with a weak motor
    this.reset();
  }
  reset() {
    this.until = -1e9;
    this.rank = 0;
    this.at = { steer: 0, thr: 0 };
    this.side = { steer: 0, thr: 0 };
    this.cell = {};
    this.gravel = null;
  }
  pulse(kind, now, ms = PULSE[kind].ms) {
    const r = PULSE[kind].rank;
    if (now < this.until + REST && r <= this.rank) return false;
    ms = Math.round(ms * this.gain);
    this.until = now + ms;
    this.rank = r;
    this.play(ms, kind);
    return true;
  }
  /** Race control, the lights, a lost link: nothing else may speak for so long. */
  quiet(ms, now) {
    this.until = now + ms * this.gain;
    this.rank = 9;
  }
  /** The thumb left the glass: nothing to feel there. */
  free(axis) {
    this.side[axis] = this.at[axis] = 0;
    this.at[axis + "End"] = false;
  }
  /** A knock: f = how hard, 0..1 of full speed into the wall. */
  hit(f, now) {
    return this.pulse("hit", now, Math.round(30 + 60 * Math.min(1, f * 1.6)));
  }
  /**
   * A thumb moved a stick. raw: where it is, value: the command. load 0..1: how heavy the steering is now.
   * Turning against a load runs over notches; the heavier, the closer they are. Holding still is silent.
   */
  stick(axis, value, raw, load, now) {
    const side = Math.sign(value),
      was = this.side[axis];
    if (side !== was) {
      this.side[axis] = side;
      this.at[axis] = raw;
      if (was) this.pulse("centre", now);
      return;
    }
    const end = Math.abs(value) >= 1;
    if (end !== (this.at[axis + "End"] ?? false) && (end || Math.abs(value) < 0.9)) {
      this.at[axis + "End"] = end;
      if (end) this.pulse("stop", now);
      return;
    }
    const step = axis === "steer" ? 0.36 - 0.2 * load : value < 0 ? 0.2 : 0.34;
    if (end || Math.abs(raw - this.at[axis]) < step) return;
    this.at[axis] = raw;
    if (axis === "thr" || load > 0.15) this.pulse("notch", now);
  }
  /** Every frame. dist, e, v of the car (mm), half: half the road's width, slip: share of the front grip, brake 0..1, gravel: on the rally half. */
  road({ dist, e, v, half, lap, slip, brake, gravel }, now) {
    const s = ((dist % lap) + lap) % lap,
      side = Math.sign(e),
      a = Math.abs(e),
      speed = Math.abs(v);
    if (this.gravel !== null && this.gravel !== gravel) this.pulse("join", now);
    this.gravel = gravel;
    if (speed < 120) return;
    // the outer wheel is 22 mm from the middle of the car; the blocks are the last 9.5 mm of the road, the wall stops the car 25 mm from its edge
    if (a > half - 25.3) return this.every("scrape", dist, 30, now);
    if (a > half - 31.5 && KERBS[side]?.some(([p, q]) => s > p && s < q))
      return this.every("kerb", s, KERB_MM, now);
    if (brake > 0.45 && speed > 250) return this.every("brake", dist, 110 - 40 * brake, now);
    if (slip > LIGHT)
      return this.every("scrub", dist, 90 - 52 * Math.min(1, (slip - LIGHT) / (1 - LIGHT)), now);
    if (gravel) {
      const i = Math.floor(dist / 120);
      if (i !== this.cell.stone) {
        this.cell.stone = i;
        if (hash(i % Math.round(lap / 120)) < 0.36) this.pulse("stone", now);
      }
    }
  }
  every(kind, dist, mm, now) {
    const last = this.cell[kind];
    // a moving car meets the next one after mm of road; coming back after a while it starts at once
    if (last !== undefined && Math.abs(dist - last) < mm) return;
    if (this.pulse(kind, now))
      this.cell[kind] =
        last !== undefined && Math.abs(dist - last) < 2 * mm
          ? last + Math.sign(dist - last) * mm
          : dist;
  }
}
