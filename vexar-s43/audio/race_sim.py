"""Race data for the audio demo: 8 cars of the league's own drive simulation on VEXAR Summit, 3 laps each.
Every car runs alone (the simulation has no contact), so passes in the demo are differences in pace. python race_sim.py out.json"""
import json, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "track", "summit")]
import track_plan as T, numpy as np
sys.path.insert(1, os.path.join(H, "..", "firmware", "tools")); import drive_sim as D
D.use(D.FW_V07); D.set_surface(np.where(T.RALLY, .80, .90), np.zeros(len(T.C)))
CARS = [(7, "average", .35), (3, "average", .45), (12, "average", .35), (9, "average", .25), (4, "average", .35), (21, "average", .40), (5, "average", .30), (8, "average", .45)]
HZ, LAPS = 10, 3


def one(k):
    num, drv, look = CARS[k]; D.PP.update(look=look, dly=1.2 if look >= .35 else 1.0, cap=[1, .985, .9, .97, .99, .975, .98, .965][k]); r, L = D.simulate("PRO", drv, LAPS, 40 + k, t_max=150, log_every=1 / HZ)
    s = np.array([D.S[q["i"]] for q in L]); lap = np.cumsum(np.r_[0, np.diff(s) < -T.LAP / 2]) - np.cumsum(np.r_[0, np.diff(s) > T.LAP / 2]); p = np.maximum.accumulate(s + lap * T.LAP); p = p[:int(np.argmax(p >= LAPS * T.LAP - 400)) + 1 or None]; p[-1] = LAPS * round(T.LAP)
    return dict(num=num, lap_s=r["lap_s"], offs=r["offs"], p=[int(q) for q in p], **(dict(v=[int(q["v"]) for q in L[:len(p)]], thr=[round(q["duty"], 2) for q in L[:len(p)]], st=[round(q["steerFrac"], 2) for q in L[:len(p)]]) if k == 0 else {}))


if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(4) as pool: R = pool.map(one, range(len(CARS)), chunksize=1)
    n = 260; q = np.linspace(0, T.LAP, n, endpoint=False); XY = np.c_[np.interp(q, T.s, T.C[:, 0]), np.interp(q, T.s, T.C[:, 1]), np.interp(q, T.s, T.Z)].round().astype(int).tolist()
    step = 200; m = int(T.LAP // step); R0 = np.interp(np.arange(m) * step, T.s, np.minimum(np.abs(D.RAD), 9999)); json.dump(dict(hz=HZ, laps=LAPS, lap=round(T.LAP), xy=XY, straight=[int(r > 1500) for r in R0], cars=R), open(sys.argv[1], "w"), separators=(",", ":"))
    print([(r["num"], r["lap_s"], r["offs"], len(r["p"])) for r in R], "straight share", round(float(np.mean(R0 > 1500)), 2))
