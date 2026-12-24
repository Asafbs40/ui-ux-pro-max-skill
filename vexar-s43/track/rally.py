"""The rally half of VEXAR Circuit: the left side of the table is desert, the right side is a city (owner, 2026-12-24: "half rally, half road,
think street race, not Formula"). Every lane on the desert side is a cast gravel-look road: one compound, nothing loose.

Why cast and not dirt: the S-43 has 2.3 mm under the belly, open gears and a camera 25 mm above the road. Loose grit would jam the
gears, dust the lens and change the grip from heat to heat (AEQUITAS). So the look and the feel come from a fixed surface:
  relief   0.3 mm peak to valley, cast stones (never higher than the nominal road height)
  rollers  two pairs of long crests on the flat parts, 6 mm high over 600 mm each. Vertical radius >= 2000 mm, the same limit as the ramps
  grip     lower than the tarmac, one value over the whole desert side, checked with the tilt board before every event
The start grid and the pit boxes are on tarmac, so every car starts on the same surface. The pit entry branches off the rally road.

Run: python rally.py check   chassis rolled over the rollers (inside, centre and outside line)
     python rally.py sim [seeds]   drive_sim.py with and without the rally half, same drivers and seeds"""
import json, os, sys
import numpy as np
import track_plan as T

HERE = os.path.dirname(os.path.abspath(__file__))
SPLIT_X, GRID_X = 3000.0, 2250.0             # mm: city | desert; on the start straight the change comes before the last grid box
MASK = (T.C[:, 0] < SPLIT_X) & ~((T.C[:, 0] > GRID_X) & (T.Z < 1) & (T.C[:, 1] < 400))
_c = np.where(np.diff(MASK.astype(int)))[0]; SEG = [(int(a) + 1, int(b)) for a, b in zip(_c[::2], _c[1::2])]; assert not MASK[0] and len(SEG) == 2
ROLLS, ROLL_L, ROLL_N, ROLL_H = (13900.0, 24700.0), 600.0, 2, 6.0      # mm after the start line: the upper diagonal, the back straight
RELIEF = 0.3                                 # mm, below the nominal surface
MU_TARMAC, MU, MU_MIN = 0.90, 0.80, 0.70                   # tyre on tarmac: SPEED.md assumption. Rally: target and lowest accepted; tilt board slip angle atan(mu) = 39 / 35 deg (tarmac 42). At 0.6 the RACE class spins (sim)
ROLL_R = (ROLL_L / (2 * np.pi)) ** 2 / (ROLL_H / 2); assert ROLL_R >= T.RAMP_R
for _r in ROLLS:
    _m = (T.s > _r - 50) & (T.s < _r + ROLL_N * ROLL_L + 50); assert MASK[_m].all() and set(T.TAG[_m]) <= {"upper", "ground"} and len(set(T.TAG[_m])) == 1, _r


def height(s):
    """Height of the rollers above the road, s in mm after the start line."""
    h = np.zeros_like(np.asarray(s, float))
    for r in ROLLS: q = np.asarray(s, float) - r; h = h + np.where((q > 0) & (q < ROLL_N * ROLL_L), ROLL_H / 2 * (1 - np.cos(2 * np.pi * q / ROLL_L)), 0.0)
    return h


def _roll(a):
    sys.path.insert(0, os.path.join(HERE, "..", "cad")); import ramp_check as R
    part, line, e, bump, r0 = a; ux, uz = R.underside(part != "chassis")
    s = np.arange(r0 - 200, r0 + ROLL_N * ROLL_L + 200, 0.2); kap = np.interp(s, T.s, T.k); f = 1 - e * kap; W = np.r_[0, np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(s))]; h = height(s)
    # worst case for the stones: wheels sunk to the bottom of the relief, belly over a full-height stone
    gap, x, _ = R.run(None, bump, ux, uz, W, h, step=4.0)
    return dict(part=part, line=line, bump=bump, gap_mm=round(gap - RELIEF, 2), at_x=round(x))


def check():
    from multiprocessing import Pool
    e = T.TW / 2 - 23; J = [(p, l, e_, b, r0) for r0 in ROLLS for p in ("chassis", "with shell") for l, e_ in (("left", e), ("centre", 0.0), ("right", -e)) for b in (0.0, 0.75)]
    with Pool(4) as p: rows = p.map(_roll, J)
    worst = {p: {b: min(r["gap_mm"] for r in rows if r["part"] == p and r["bump"] == b) for b in (0.0, .75)} for p in ("chassis", "with shell")}
    v = 1.5; out = dict(length_m=round(float(MASK.mean()) * T.LAP / 1000, 2), share_of_lap=round(float(MASK.mean()), 3), roller_radius_mm=round(ROLL_R), crest_unload_pct_at_1500=round(100 * v * v / (ROLL_R / 1000) / 9.81, 1), worst_gap_mm=worst, chassis_pass=min(worst["chassis"].values()) > .15)
    print(json.dumps(out)); return out


def _sim(a):
    sys.path.insert(0, os.path.join(HERE, "..", "firmware", "tools")); import drive_sim as D
    cls, drv, seed, mu = a; D.use(D.FW_V07); D.set_surface(None if mu is None else np.where(MASK, mu, MU_TARMAC), None if mu is None else height(T.s))
    r = D.simulate(cls, drv, 3, seed)[0]; on = [o for o in r["off_at"] if MASK[int(o[0] / T.LAP * len(MASK)) % len(MASK)]]
    return cls, drv, mu, r["lap_s"], r["offs"] / max(1, r["laps"]), len(on) / max(1, r["laps"]), r["slide_pct"], r["spins"]


def sim(seeds=4, mus=(None, .8, .7, .6)):
    from multiprocessing import Pool
    J = [(c, d, s, m) for c in ("ROOKIE", "PRO", "RACE") for d in ("rookie", "average", "pro") for m in mus for s in range(seeds)]
    with Pool(4) as p: R = p.map(_sim, J, chunksize=1)
    out = []
    for c in ("ROOKIE", "PRO", "RACE"):
        for d in ("rookie", "average", "pro"):
            row = dict(cls=c, driver=d)
            for m in mus:
                q = [r for r in R if r[:3] == (c, d, m)]; row[str(m or "tarmac")] = dict(lap_s=round(float(np.mean([r[3] or np.nan for r in q])), 1), offs=round(float(np.mean([r[4] for r in q])), 2), offs_on_stage=round(float(np.mean([r[5] for r in q])), 2), slide_pct=round(float(np.mean([r[6] for r in q])), 1), spins=sum(r[7] for r in q))
            print(json.dumps(row), flush=True); out.append(row)
    return out


if __name__ == "__main__":
    if "sim" in sys.argv: r = dict(sim=sim(int(sys.argv[2]) if len(sys.argv) > 2 else 4))
    else: r = dict(check=check())
    p = os.path.join(HERE, "rally_report.json"); old = json.load(open(p)) if os.path.exists(p) else {}; old.update(r); json.dump(old, open(p, "w"), indent=1)
