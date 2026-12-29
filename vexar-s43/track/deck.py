"""VEXAR Circuit v3, second floor: supports, deck stiffness, guard rails and light on the ground floor.
Run: python deck.py   -> deck_report.json   (needs numpy). Hand calculations on a drawing, not a tested structure."""
import json, math, os
import numpy as np
import track_plan as T

DECK_W, SPAN_MAX = T.TW + 40, 600.0              # deck width; longest gap between supports along the lap
E_PLY, SIG_PLY, RHO = 6000.0, 25.0, 680.0        # birch plywood (N/mm2, N/mm2, kg/m3): typical values, check the sheet bought
POST_D, BEAM_H, BEAM_W = 20.0, 30.0, 20.0        # wooden dowel posts, wooden cross-beams
HAND_N = 100.0                                   # a marshal leaning on the deck
CAR_KG, V_MAX = 0.055, 1.6                       # car; faster than the RACE cap (1.5 m/s)
E_PC, SIG_PC = 2300.0, 60.0                      # polycarbonate sheet, typical


def _tan(i): t = T.C[(i + 1) % len(T.C)] - T.C[i - 1]; return t / np.linalg.norm(t)


def supports():
    """Pairs of posts with a cross-beam under the deck. No post on a lane or in the pit, no beam low over a lane."""
    raised = np.where(T.Z > 45)[0]; out = []; last = None
    off = np.arange(-460, 461, 10.0)
    cand = []
    for i in raised[::2]:
        t = _tan(i); n = np.array([-t[1], t[0]]); pts = T.C[i] + off[:, None] * n
        low = T.C[T.Z < T.Z[i] - 45]; zl = T.Z[T.Z < T.Z[i] - 45]
        ds = np.abs(T.s - T.s[i]); near = np.minimum(ds, T.LAP - ds) < 700
        other = T.C[(T.Z < T.Z[i] + 1) & ~near]                       # every other lane that is not above this one
        ok = np.linalg.norm(pts[:, None] - other[None], axis=2).min(1) > T.TW / 2 + 15 + POST_D / 2 if len(other) else np.ones(len(off), bool)
        ok &= np.linalg.norm(pts[:, None] - T.PIT["path"][None], axis=2).min(1) > T.PIT["w"] / 2 + 15 + POST_D / 2
        ok &= (pts[:, 0] > 15) & (pts[:, 0] < T.BX - 15) & (pts[:, 1] > 15) & (pts[:, 1] < T.BY - 15)
        L = off[ok & (off <= -DECK_W / 2 + 60)]; R = off[ok & (off >= DECK_W / 2 - 60)]
        if not len(L) or not len(R): continue
        a, b = L.max(), R.min(); q = T.C[i] + np.arange(a, b + 1, 20)[:, None] * n
        hit = np.linalg.norm(low[:, None] - q[None], axis=2).min(1) < T.TW / 2 if len(low) else np.zeros(0, bool)
        head = T.Z[i] - T.DECK_T - BEAM_H - (zl[hit].max() if hit.any() else -1e9)
        if head >= T.RAIL_H + 20: cand.append((float(T.s[i]), int(i), float(b - a), (T.C[i] + a * n).round(1).tolist(), (T.C[i] + b * n).round(1).tolist()))
    s0 = float(T.s[raised[0]]); s1 = float(T.s[raised[-1]]); cur = s0; pick = []
    while cur < s1 - 100:
        w = [c for c in cand if cur < c[0] <= cur + SPAN_MAX - 1] if pick else [c for c in cand if c[0] <= s0 + 200]
        if not w: w = [next(c for c in cand if c[0] > cur)] if any(c[0] > cur for c in cand) else []
        if not w: break
        c = max(w, key=lambda c: c[0] - 0.8 * max(0, c[2] - DECK_W)); pick.append(c); cur = c[0]
    return [dict(s=round(c[0]), z=round(float(T.Z[c[1]]), 1), beam=round(c[2]), a=c[3], b=c[4]) for c in pick]


def deck(span, beam):
    I = DECK_W * T.DECK_T ** 3 / 12; W = I / (T.DECK_T / 2); q = RHO * DECK_W * T.DECK_T * 1e-9 * 9.81
    d = HAND_N * span ** 3 / (48 * E_PLY * I) + 5 * q * span ** 4 / (384 * E_PLY * I)
    m = HAND_N * span / 4 + q * span ** 2 / 8; f1 = math.pi / 2 / (span / 1000) ** 2 * math.sqrt(E_PLY * I * 1e-6 / (RHO * DECK_W * T.DECK_T * 1e-6))
    Ib = BEAM_W * BEAM_H ** 3 / 12
    return dict(longest_span_mm=round(span), sag_hand_100N_mm=round(d, 2), sag_one_car_mm=round(CAR_KG * 9.81 * span ** 3 / (48 * E_PLY * I), 3),
                bending_stress_MPa=round(m / W, 1), allowed_MPa=SIG_PLY, first_mode_Hz=round(f1), longest_beam_mm=round(beam),
                beam_sag_100N_mm=round(HAND_N * beam ** 3 / (48 * 9000 * Ib), 2))


def rail():
    """Straight, square hit at V_MAX (worst case) on a panel clamped at the deck; all energy goes into the panel."""
    E = 0.5 * CAR_KG * V_MAX ** 2 * 1000; h = 20.0; b = 46 + 2 * h; I = b * T.RAIL_T ** 3 / 12   # hit at 20 mm, load spreads at 45 deg
    k = 3 * E_PC * I / h ** 3; F = math.sqrt(2 * E * k); s = F * h / (I / (T.RAIL_T / 2))
    return dict(height_mm=T.RAIL_H, thickness_mm=T.RAIL_T, car_height_mm=T.CAR_H, impact_mJ=round(E, 1), force_N=round(F), panel_bend_mm=round(F / k, 2),
                stress_MPa=round(s, 1), yield_MPa=SIG_PC, safety=round(SIG_PC / s, 1), pull_on_screw_N=round(F * h / 8 / 2),
                screws="M3 every 60 mm into a 12 x 12 mm batten glued to the deck edge",
                length_m=round(2 * float(T.seg[T.Z > 1].sum()) / 1000 + float(T.seg[T.TAG == "ground"].sum()) / 1000, 1))


def light(Z=None, n=500, seed=0):
    """Direct light from a 6.0 x 2.5 m even ceiling panel at 2.4 m reaching the ground-floor centreline, as a share of the
    light on the same spot with no second floor. No reflections, no under-deck LEDs."""
    Z = T.Z if Z is None else Z; rng = np.random.default_rng(seed); src = np.c_[rng.uniform(0, T.BX, n), rng.uniform(0, T.BY, n)]
    up = np.where(Z > 60)[0][::4]; P = np.where(Z < 1)[0][::10]; sh = []
    for i in P:
        d = src - T.C[i]; w = 2400.0 ** 2 / ((d ** 2).sum(1) + 2400.0 ** 2) ** 2
        x = T.C[i] + (Z[up] / 2400.0)[:, None, None] * d[None]                       # the ray at the height of each deck piece
        blocked = (((x - T.C[up][:, None]) ** 2).sum(2) < (DECK_W / 2) ** 2).any(0); sh.append(float(w[~blocked].sum() / w.sum()))
    sh = np.array(sh); under = np.array([(np.linalg.norm(T.C[up] - T.C[i], axis=1) < T.TW / 2).any() for i in P])
    return dict(mean_under_deck=round(float(sh[under].mean()), 2), darkest=round(float(sh.min()), 2), share_below_25pct=round(float((sh < .25).mean()), 2))


if __name__ == "__main__":
    U = supports(); ss = [u["s"] for u in U]; span = max(np.diff(ss)); r = np.where(T.Z > 45)[0]
    out = dict(deck=deck(float(span), max(u["beam"] for u in U)), supports=len(U), posts=2 * len(U), first_last_overhang_mm=[round(ss[0] - float(T.s[r[0]])), round(float(T.s[r[-1]]) - ss[-1])],
               rail=rail(), light={"%d mm" % T.H_UP: light(), "200 mm": light(T.Z * 200 / T.H_UP), "300 mm": light(T.Z * 300 / T.H_UP)}, support_list=U)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck_report.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "support_list"}, indent=1)); print(sorted(set(np.diff(ss).round())), sorted(u["beam"] for u in U))
