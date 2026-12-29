"""Summit track: posts and beams. The inner posts of the ring road stand inside the mountain. No post on a lane of any lower floor, no beam low over a lane.  Run: python deck.py -> deck_report.json
Hand calculation on a drawing (method and materials of ../deck.py), not a tested structure."""
import json, math, os
import numpy as np
import track_plan as T
DECK_W, SPAN_MAX, POST_D, BEAM_H, BEAM_W, E_PLY, RHO, HAND_N = T.TW + 40, 620.0, 16.0, 30.0, 25.0, 6000.0, 680.0, 100.0


TUN = np.concatenate([T.C[(T.s > t["s0"] - 20) & (T.s < t["s1"] + 20)][::4] for t in T.TUNNELS])


def supports(reach=760):
    raised = np.where(T.Z > 45)[0]; cand = []; off = np.arange(-reach, reach + 1, 10.0)
    tn = np.roll(T.C, -1, 0) - np.roll(T.C, 1, 0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    for i in raised[::3]:
        n = np.array([-tn[i][1], tn[i][0]]); pts = T.C[i] + off[:, None] * n; ds = np.abs(T.s - T.s[i]); near = np.minimum(ds, T.LAP - ds) < 600
        m = (T.Z < T.Z[i] + 1) & ~near; m2 = (T.Z >= T.Z[i] + 1) & (T.Z < T.Z[i] + 45); m2[::2] = False; m[::2] = False; A, W = T.C[m], T.HW[m]; ok = (np.linalg.norm(pts[:, None] - A[None], axis=2) > W + 12 + POST_D / 2).all(1)
        ok &= not m2.any() or (np.linalg.norm(pts[:, None] - T.C[m2][None], axis=2) > T.HW[m2] + 12 + POST_D / 2).all(1); own = near & (ds > 40); ok &= (np.linalg.norm(pts[:, None] - T.C[own][::3][None], axis=2) > T.TW / 2 + 12 + POST_D / 2).all(1) | (np.abs(off) < DECK_W / 2 + 12); ok &= (np.minimum(pts, [T.BX, T.BY] - pts).min(1) > 14) & (np.linalg.norm(pts[:, None] - TUN[None], axis=2).min(1) > T.TW / 2 + 30); L, Rr = off[ok & (off <= -DECK_W / 2 + 60)], off[ok & (off >= DECK_W / 2 - 60)]
        if not len(L) or not len(Rr): continue
        a, b = L.max(), Rr.min(); q = T.C[i] + np.arange(a - 20, b + 21, 20)[:, None] * n; zz = T.Z[m]; hit = (np.linalg.norm(A[:, None] - q[None], axis=2) < W[:, None] + 24).any(1) & (zz < T.Z[i] - 45)
        if (hit.any() and T.Z[i] - T.DECK_T - BEAM_H - zz[hit].max() < T.RAIL_H + 21): continue
        # the beam sticks out past its own deck: no lane at about the same height may be there
        side = np.abs(zz - T.Z[i]) <= 45; out = q[np.abs(np.arange(a - 20, b + 21, 20)) > DECK_W / 2]
        if side.any() and len(out) and (np.linalg.norm(A[side][:, None] - out[None], axis=2) < W[side][:, None]).any(): continue
        cand.append((float(T.s[i]), int(i), float(b - a), (T.C[i] + a * n).round(1).tolist(), (T.C[i] + b * n).round(1).tolist()))
    s0, s1 = float(T.s[raised[0]]), float(T.s[raised[-1]]); cur = s0; pick = []
    while cur < s1 - 100:
        w = [c for c in cand if cur < c[0] <= cur + SPAN_MAX - 1] if pick else [c for c in cand if c[0] <= s0 + 250]
        if not w: w = [next((c for c in cand if c[0] > cur), None)]
        if w[0] is None: break
        c = max(w, key=lambda c: c[0] - 0.6 * max(0, c[2] - DECK_W)); pick.append(c); cur = c[0]
    return [dict(s=round(c[0]), z=round(float(T.Z[c[1]]), 1), beam=round(c[2]), a=c[3], b=c[4]) for c in pick]


def report():
    U = supports(); ss = [u["s"] for u in U]; gaps = np.diff(ss); span = float(gaps.max()); beam = max(u["beam"] for u in U); I = DECK_W * T.DECK_T ** 3 / 12; Ib = BEAM_W * BEAM_H ** 3 / 12; q = RHO * DECK_W * T.DECK_T * 1e-9 * 9.81
    return dict(supports=len(U), posts=2 * len(U), longest_span_mm=round(span), spans_over_620=[round(float(g)) for g in gaps if g > 620], last_overhang_mm=round(float(T.s[np.where(T.Z > 45)[0][-1]]) - ss[-1]), sag_hand_100N_mm=round(HAND_N * span ** 3 / (48 * E_PLY * I) + 5 * q * span ** 4 / (384 * E_PLY * I), 1),
                longest_beam_mm=beam, beam_sag_100N_mm=round(HAND_N * beam ** 3 / (48 * 9000 * Ib), 1), support_list=U)


if __name__ == "__main__":
    r = report(); print({k: v for k, v in r.items() if k != "support_list"})
    if "SUMMIT_JSON" not in os.environ: json.dump(r, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck_report.json"), "w"), indent=1)
