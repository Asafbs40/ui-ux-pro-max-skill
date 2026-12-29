"""VEXAR Summit 2, proposal: 6.0 x 2.5 m, two floors that meet only at short bridges, no tunnel and no spiral; two rally stages (canyon and desert loop on the ground, plateau on top). Same names as ../summit/track_plan.py, so its checks and the driving simulation run on this line (check2.py).
The line is centreline.json, written by line2.py."""
import importlib.util, json, math, os
import numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); _e = os.environ.pop("SUMMIT_JSON", None); _sp = importlib.util.spec_from_file_location("summit1_plan", os.path.join(H_, "..", "summit", "track_plan.py")); T1 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(T1)
BX, BY, TW, CAR_H, CAR_W, DECK_T, RAIL_H, RAIL_T, RAMP_R = (getattr(T1, k) for k in "BX BY TW CAR_H CAR_W DECK_T RAIL_H RAIL_T RAMP_R".split()); LINE_X, ROW_PITCH, TURN_R, _climb = (getattr(T1, k) for k in "LINE_X ROW_PITCH TURN_R _climb".split()); ROW_N, ROW_HALF = 6, 250.      # a heat is six cars, so the start row is six wide
_sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def plan(J):
    C, k = T1._smooth(np.array(J["pts"]), 60, 6000, int(round(J["lap"] / 7.65))); i0 = int(np.argmin(np.where(np.abs(C[:, 1] - J["start_y"]) < 90, np.abs(C[:, 0] - LINE_X), 1e9))); C, k = np.roll(C, -i0, 0), np.roll(k, -i0)
    seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); s = np.r_[0, np.cumsum(seg)][:-1]; lap = float(seg.sum()); Z = np.zeros(len(C)); tag = np.full(len(C), "ground", dtype="<U6"); R = []; z0 = 0.; f = lap / J["lap"]
    for a, b, z1 in J["prof"]:
        a, b = a * f, b * f; h, g = _climb(s - a, b - a, abs(z1 - z0)); Z = np.where(s >= a, z0 + math.copysign(1, z1 - z0) * h, Z); tag[(s >= a) & (s <= b)] = "ramp"; tag[s > b] = "ground" if z1 == 0 else "upper"; R.append([a, b, z0, z1, round(g, 4)]); z0 = z1
    q = (s + 300) % lap - 300; hw = TW / 2 * (1 + (ROW_HALF / 160 - 1) * _sm((q + 250) / 500) * (1 - _sm((q - 500) / 1500))); ral = np.zeros(len(C), bool)
    for a, b in J["rally"]: ral |= (s >= a * f) & (s <= b * f)
    return C, k, seg, s, lap, Z, tag, R, hw, ral


_J = json.load(open(os.environ.get("SUMMIT2_JSON", os.path.join(H_, "centreline.json")))); C, k, seg, s, LAP, Z, TAG, RAMPS, HW, RALLY = plan(_J)
H_UP = float(Z.max()); S_START = 0.; R = 1 / np.maximum(np.abs(k), 1e-9); iR = int(np.argmin(R)); START_X, START_Y = LINE_X, float(C[0, 1]); FUNNEL_END = 2000.; ROW = [START_Y + (ROW_N - 1 - 2 * j) / 2 * ROW_PITCH for j in range(ROW_N)]
TUNNELS = [dict(kind="none", s0=-1e9, s1=-1e9)]; PIT = dict(path=np.array([[-9e4, -9e4], [-9e4, -8.9e4]]), w=1.0); CAMS = []; ADS = []


def checks():
    for n in "C k seg s LAP Z TAG RAMPS HW R iR".split(): setattr(T1, n, globals()[n])
    d = T1._checks(); d["rally_share"] = round(float(seg[RALLY].sum() / LAP), 2); return d


if __name__ == "__main__": print(json.dumps(checks(), indent=1))
