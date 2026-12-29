"""The league's own checks on Summit 2.   python check2.py plan | sim [seeds] | ramps | deck          (ramps needs trimesh)"""
import json, os, sys
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import track_plan as T, numpy as np
sys.path.insert(1, os.path.join(H_, "..", "summit"))


def supports():
    import deck as D; D.TUN = np.array([[-9e4, -9e4]]); return D


if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if m == "plan": print(json.dumps(T.checks(), indent=1))
    elif m == "deck": D = supports(); r = D.report(); print({k: v for k, v in r.items() if k != "support_list"})
    else:
        import check_summit as Q
        if m == "sim":
            for r in Q.sim(int(sys.argv[2]) if len(sys.argv) > 2 else 4): print(json.dumps(r), flush=True)
        elif m == "ramps": print(json.dumps(Q.ramps()))
