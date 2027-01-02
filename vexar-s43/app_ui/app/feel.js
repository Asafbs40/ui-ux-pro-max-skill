// How a thumb on glass becomes a command. The same numbers for every driver, in CSS px (about 0.16 mm each), never scaled by the screen.
// The command leaves with the same touch event: nothing in here waits, smooths over time, or depends on the phone.
// Found in simulation: firmware/tools/feel_sim.mjs. The car's phone page (firmware/vexar_car/web.h) holds the same numbers.
export const FEEL = {
  steer: { travel: [72, 72], dead: 3, curve: [0.25, 0.25], slack: 12 },
  thr: { travel: [34, 64], dead: 3, curve: [0.2, -0.1], slack: 40 },
};
// travel [minus, plus]: px to full. dead: px around the centre that do nothing; the rest is rescaled, so there is no step at its edge.
// curve 0 = straight line, above 0 = finer near the centre, below 0 = quicker near the centre.
// slack: px past full before the centre follows the thumb, so turning back answers soon.
// grip (simulation only): px of friction. Tried and dropped: it costs more than it steadies.
export class Stick {
  constructor(c) {
    this.c = c;
    this.up();
  }
  up() {
    this.o = this.d = this.raw = 0;
    return (this.value = 0);
  }
  down(at, origin = at) {
    this.o = origin;
    this.d = 0;
    return this.move(at);
  }
  move(at) {
    const { travel, dead, curve, grip = 0, slack } = this.c;
    let d = at - this.o;
    const end = travel[d > 0 ? 1 : 0] + slack;
    if (Math.abs(d) > end) {
      this.o += d - Math.sign(d) * end;
      d = Math.sign(d) * end;
    }
    this.d = Math.max(d - grip, Math.min(d + grip, this.d));
    const i = this.d > 0 ? 1 : 0,
      a = Math.abs(this.d),
      u = a <= dead ? 0 : Math.min(1, (a - dead) / (travel[i] - dead));
    this.raw = this.d / travel[i]; // where the thumb is, 1 = the end of the travel. For the drawing only
    return (this.value = Math.sign(this.d) * ((1 - curve[i]) * u + curve[i] * u ** 3) || 0);
  }
}
/** Where the knob is drawn: with the thumb at first, heavier towards the end, never past the rim. load 0..1 makes it heavier still. */
export const knobAt = (raw, load = 0) => {
  const a = Math.abs(raw) * (1 - 0.22 * load),
    b = a < 0.7 ? a : 0.7 + 0.38 * (1 - Math.exp(-(a - 0.7) / 0.38));
  return Math.sign(raw) * b;
};
