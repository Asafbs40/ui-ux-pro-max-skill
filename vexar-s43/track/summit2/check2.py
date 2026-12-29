"""The league's own checks on Summit 2.   python check2.py plan | sim [seeds] | ramps | deck          (ramps needs trimesh)"""
import json, os, sys
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import track_plan as T, numpy as np
sys.path.insert(1, os.path.join(H_, "..", "summit"))


def supports():
    import deck as D; D.TUN = np.array([[-9e4, -9e4]]); return D


def girders():
    """spans over 620 mm get two steel square tubes 20 x 20 x 1.5 under the edges; hand calculation, simply supported, 100 N in the middle plus own weight"""
    D = supports(); U = D.supports(); EI = 2 * 200e3 * (20 ** 4 - 17 ** 4) / 12 + D.E_PLY * D.DECK_W * T.DECK_T ** 3 / 12; q = (D.RHO * D.DECK_W * T.DECK_T + 2 * 7850 * (20 ** 2 - 17 ** 2)) * 1e-9 * 9.81; out = []
    for a, b in zip(U, U[1:]):
        L = b["s"] - a["s"]
        if L > D.SPAN_MAX: out.append(dict(s0=a["s"], s1=b["s"], span_mm=L, sag_mm=round(D.HAND_N * L ** 3 / (48 * EI) + 5 * q * L ** 4 / (384 * EI), 2)))
    L = max([b["s"] - a["s"] for a, b in zip(U, U[1:]) if b["s"] - a["s"] <= D.SPAN_MAX]); I = D.E_PLY * D.DECK_W * T.DECK_T ** 3 / 12; q = D.RHO * D.DECK_W * T.DECK_T * 1e-9 * 9.81
    return out, dict(longest_plain_span_mm=L, sag_mm=round(D.HAND_N * L ** 3 / (48 * I) + 5 * q * L ** 4 / (384 * I), 2))


if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if m == "plan": print(json.dumps(T.checks(), indent=1))
    elif m == "deck": D = supports(); r = D.report(); print({k: v for k, v in r.items() if k != "support_list"}); print("with steel tubes:", *girders())
    else:
        import check_summit as Q
        if m == "sim":
            for r in Q.sim(int(sys.argv[2]) if len(sys.argv) > 2 else 4): print(json.dumps(r), flush=True)
        elif m == "ramps": print(json.dumps(Q.ramps()))
