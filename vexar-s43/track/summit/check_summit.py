"""Checks of the Summit track with the league's own tools.  python check_summit.py sim [seeds] | lanes | ramps      LEAGUE=1: the same simulation on the locked league track, to compare"""
import json, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..") if os.environ.get("LEAGUE") else HERE)
import track_plan as T, numpy as np                                      # first: drive_sim then finds this one, not ../track_plan.py
sys.path.insert(1, os.path.join(HERE, "..", "..", "firmware", "tools")); import drive_sim as D
assert D.T is T; D.use(D.FW_V07)
if os.environ.get("LEAGUE"): import rally as RY; D.set_surface(np.where(RY.MASK, RY.MU, RY.MU_TARMAC), RY.height(T.s))
else: D.set_surface(np.where(T.RALLY, .80, .90), np.zeros(len(T.C)))          # same assumed grip as ../rally.py
CELLS = [("ROOKIE", "rookie"), ("ROOKIE", "average"), ("PRO", "average"), ("PRO", "pro"), ("RACE", "pro")]
TUNE = [(.35, 1.2, 1.0), (.25, 1.0, 1.0), (.45, 1.2, 1.0), (.25, .6, .8), (.35, .8, .8)]


def job(a):
    c, d, pp, seed = a; D.PP.update(look=pp[0], dly=pp[1], cap=pp[2]); r = D.simulate(c, d, 2, seed, t_max=120)[0]
    return a[:3], r["lap_s"] or np.nan, r["offs"] / max(1, r["laps"]), r["top_speed_mms"], [o[0] for o in r["off_at"]], r["spins"]


def sim(seeds=4, cells=CELLS, pool=4):
    """Best of the driver tunings per cell, chosen on the first half of the seeds and reported on the other half (as in SPEED.md)."""
    from multiprocessing import Pool
    J = [(c, d, pp, q) for c, d in cells for pp in TUNE for q in range(seeds)]
    if pool > 1:
        with Pool(pool) as p: R = p.map(job, J, chunksize=1)
    else: R = list(map(job, J))
    out = []
    for c, d in cells:
        g = {pp: [r for r in R if r[0] == (c, d, pp)] for pp in TUNE}; h = seeds // 2; best = min(TUNE, key=lambda pp: np.mean([r[2] for r in g[pp][:h]])); q = g[best][h:]
        out.append(dict(cls=c, driver=d, lap_s=round(float(np.nanmean([r[1] for r in q])), 1), offs_per_lap=round(float(np.mean([r[2] for r in q])), 2), top_mms=max(r[3] for r in q), spins=sum(r[5] for r in q), off_at_m=sorted(round(x / 1000, 1) for r in q for x in r[4])[:40]))
    return out


def lane_job(a):
    """One car alone, from its place in the row to 5 m past the line: time (s). The road is wide there, so the edge test is switched off."""
    j, seed = a; D.PP.update(look=.35, dly=1.2, cap=1.0); D.TW = 900; c = D.C.copy(); D.C = c; c0 = c[0].copy(); c[0] = [T.LINE_X, T.ROW[j]]
    try: _, log = D.simulate("PRO", "average", 1, seed, t_max=9, log_every=.01)
    finally: c[0] = c0
    s0 = np.array([D.S[q["i"]] for q in log]); t = np.array([q["t"] for q in log]); return j, float(t[np.where((s0 > 5000) & (s0 < 9000))[0][0]])


def lanes(seeds=16):
    from multiprocessing import Pool
    with Pool(4) as p: R = p.map(lane_job, [(j, q) for j in range(8) for q in range(seeds)])
    A = np.array([[r[1] for r in R if r[0] == j] for j in range(8)]); base = A.mean()
    # path length if everybody keeps his side: from the row, through the funnel, round corner 1, side by side in 5 files (+-110 mm)
    n = int(np.searchsorted(T.s, 5000)); u = np.clip(T.s[:n] / T.FUNNEL_END, 0, 1); b = u * u * (3 - 2 * u); tn = np.gradient(T.C[:n], axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True); nr = np.c_[-tn[:, 1], tn[:, 0]]; out = []
    for j in range(8):
        e0 = T.ROW[j] - T.START_Y; e = e0 + (e0 / 266 * 110 - e0) * b; L = np.linalg.norm(np.diff(T.C[:n] + e[:, None] * nr, axis=0), axis=1).sum(); e1 = e0 * (1 - b); L1 = np.linalg.norm(np.diff(T.C[:n] + e1[:, None] * nr, axis=0), axis=1).sum()
        out.append(dict(lane=j + 1, offset_mm=round(e0), alone_ms=round(1000 * float(A[j].mean() - base)), alone_se_ms=round(1000 * float(A[j].std() / seeds ** .5)), path_to_middle_mm=round(float(L1 - T.s[n - 1])), path_keeping_side_mm=round(float(L - T.s[n - 1]))))
    return out


def ramps():
    """cad/ramp_check.py on the three ramps: smallest gap under the car, inside / centre / outside line."""
    sys.path.insert(1, os.path.join(HERE, "..", "..", "cad")); import ramp_check as RC
    from multiprocessing import Pool
    J = []; m = np.arange(len(T.s))
    for q, (a, b, z0, z1, g) in enumerate(T.RAMPS):
        x = np.arange(a - 300, b + 300, .2); z = np.interp(x, T.s, T.Z); kap = np.interp(x, T.s, T.k)
        h, _ = T._climb(x - a, b - a, abs(z1 - z0)); z = z0 + np.sign(z1 - z0) * h
        for line, e in (("inside", 137), ("centre", 0), ("outside", -137)):
            f = 1 - np.sign(kap) * e * kap; W = np.r_[0, np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(x))]
            J += [(sh, "ramp %d" % (q + 1), line, bump, W, z, float(np.abs(np.gradient(z, W)).max())) for sh in (False, True) for bump in (-.3, 0., .75)]
    with Pool(4) as p: R = p.map(RC.job, J, chunksize=1)
    w = {k: min(r["gap_mm"] for r in R if r["part"] == k) for k in ("chassis", "with shell")}
    return dict(smallest_gap_mm=w, steepest_pct=max(r["grade_pct"] for r in R), chassis_pass=w["chassis"] > .15, worst=min(R, key=lambda r: r["gap_mm"]))


if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "sim"
    if m == "sim":
        for r in sim(int(sys.argv[2]) if len(sys.argv) > 2 else 4): print(json.dumps(r), flush=True)
    elif m == "lanes":
        for r in lanes(): print(json.dumps(r))
    else: print(json.dumps(ramps()))
