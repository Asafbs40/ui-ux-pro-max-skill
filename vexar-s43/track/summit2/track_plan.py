"""VEXAR Summit, second design (folder summit2): the league track since 2026-12-30 (owner: "מאשר אותו"). 6.0 x 2.5 m, three floors, no tunnel, no spiral, three rally stages. Same names as ../summit/track_plan.py, so its checks and the driving simulation run on this line (check2.py).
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
    q = (s + 700) % lap - 700; hw = TW / 2 * (1 + (ROW_HALF / 160 - 1) * _sm((q + 500) / 500) * (1 - _sm((q - 500) / 1500))); ral = np.zeros(len(C), bool)
    for a, b in J["rally"]: ral |= (s >= a * f) & (s <= b * f)
    return C, k, seg, s, lap, Z, tag, R, hw, ral


_J = json.load(open(os.environ.get("SUMMIT2_JSON", os.path.join(H_, "centreline.json")))); C, k, seg, s, LAP, Z, TAG, RAMPS, HW, RALLY = plan(_J)
H_UP = float(Z.max()); S_START = 0.; R = 1 / np.maximum(np.abs(k), 1e-9); iR = int(np.argmin(R)); START_X, START_Y = LINE_X, float(C[0, 1]); FUNNEL_END = 2000.; ROW = [START_Y + (ROW_N - 1 - 2 * j) / 2 * ROW_PITCH for j in range(ROW_N)]
TUNNELS = [dict(kind="none", s0=-1e9, s1=-1e9)]; PIT = dict(path=np.array([[-9e4, -9e4], [-9e4, -8.9e4]]), w=1.0)      # no tunnel, no pit lane
_at = lambda q: int(np.argmin(np.abs(s - q % LAP)))
def _yaw(q): i = _at(q); d = C[(i + 1) % len(C)] - C[i - 1]; return round(math.degrees(math.atan2(d[1], d[0])), 2)
def _over(q, up): i = _at(q); return tuple(round(float(v), 1) for v in (*C[i], Z[i] + up))      # a place above the middle of the road
ARCH, SUSP = (23800., 1700.), (27650., 1500.)      # start and length along the lap of the two bridges, as scene2.py builds them
CAMS = [  # id, x, y, z (mm), aim point, horizontal field of view (deg), label
    ("C1", 3000, 1250, 2400, (3000, 1251, 0), 112, "SKY: truss, 2.4 m, whole table"),
    ("C2", 3900, 1250, 1250, (5250, 1250, 130), 62, "CABLE: runs along the long axis, over the arch"),
    ("C3", 2470, 20, 170, (950, 330, 25), 36, "GRID: head-on to the row of 6"),
    ("C4", 1000, 8, 95, (999, 420, 10), 80, "FINISH: at the line, high-fps"),
    ("C5", 3700, -60, 660, (2500, 1250, 170), 56, "GORGE: the climb, the arch, the rock towers"),
    ("C6", 5968, 1250, 720, (4500, 1250, 130), 74, "CITY: right end, three floors in one frame"),
    ("C7", 1780, 575, 125, (1050, 1000, 70), 54, "WATERFALL: rally cars come past the falls"),
    ("C8", 2350, 2484, 420, (3700, 2180, 265), 58, "BRIDGE: suspension bridge, cars coming"),
    ("C9", 1900, 2484, 700, (850, 1300, 60), 76, "DESERT: the long rally descent and the loop"),
    ("C10", *_over(ARCH[0] + ARCH[1] / 2, .21 * ARCH[1] + 150), (4500, 800, 130), 66, "ARCH: on the crown, turns 360 degrees"),
]
# Advertising positions. The boards are plain panels in the hangar; every logo is added in the video only (owner, 2026-12-18). c = centre, yaw = the way each face looks
ADS = [
    dict(id="AD1", name="Start gate, both faces", c=_over(90, 228), size=(520, 48), yaw=(_yaw(90), _yaw(90) + 180)),
    dict(id="AD2", name="Above the waterfall", c=(1000, 1450, 415), size=(300, 130), yaw=(-100,), stand=True),
    dict(id="AD3", name="Rock tower, audience side", c=(3060, 503, 220), size=(360, 110), yaw=(-90,), stand=True),
    dict(id="AD4", name="Red arch, both faces", c=_over(ARCH[0] + ARCH[1] / 2, .21 * ARCH[1] - 100), size=(300, 60), yaw=(_yaw(ARCH[0] + ARCH[1] / 2), _yaw(ARCH[0] + ARCH[1] / 2) + 180)),
    dict(id="AD5", name="Sector gate, middle floor", c=_over(19300, 118), size=(372, 44), yaw=(_yaw(19300), _yaw(19300) + 180), gate=19300.),
    dict(id="AD6", name="Suspension bridge, both faces", c=_over(SUSP[0], 125), size=(330, 50), yaw=(_yaw(SUSP[0]), _yaw(SUSP[0]) + 180)),
    dict(id="AD7", name="City tower, 4 faces", c=(5060, 1010, 330), size=(100, 200), yaw=(-90, 0, 90, 180), mast=True),
    dict(id="AD8", name="Desert billboard", c=(2230, 578, 200), size=(360, 110), yaw=(-90,), stand=True),
    dict(id="AD9", name="Behind the table, left", c=(700, 2560, 470), size=(760, 200), yaw=(-90,), back=True),
    dict(id="AD10", name="Behind the table, right of it", c=(1750, 2560, 470), size=(760, 200), yaw=(-90,), back=True),
    dict(id="AD11", name="Table skirt, left", c=(1060, -12, -46), size=(1840, 66), yaw=(-90,)),
    dict(id="AD12", name="Table skirt, middle", c=(3000, -12, -46), size=(1840, 66), yaw=(-90,)),
    dict(id="AD13", name="Table skirt, right", c=(4940, -12, -46), size=(1840, 66), yaw=(-90,)),
]      # plus the bonnet in the driver's own view (firmware/vexar_car/web.h)


def checks():
    for n in "C k seg s LAP Z TAG RAMPS HW R iR".split(): setattr(T1, n, globals()[n])
    d = T1._checks(); d["start_width_mm"] = 2 * ROW_HALF; d["rally_share"] = round(float(seg[RALLY].sum() / LAP), 2); return d


if __name__ == "__main__": print(json.dumps(checks(), indent=1))
