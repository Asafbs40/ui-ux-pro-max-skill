#!/usr/bin/env python3
"""v3.8 harness router: finds every wire bundle's path through the free space of the S-43 model.

There is no wiring PCB any more (owner 2026-12-23). The harness is stock wire, so each bundle needs a real
path that clears every part and stays inside the shell. Method:
  1. Build the model without the harness and voxelise every part (0.25 mm). The shell (GX-1) is a ceiling:
     everything above its inner surface is blocked.
  2. For each bundle, keep only voxels at least (bundle radius + 0.15) from any obstacle (distance transform).
  3. Least-cost path (skimage MCP, 26-connected) from its start to its end. Cost favours staying low and
     near surfaces (a harness is tied down, it does not fly through the cabin).
  4. Simplify (Ramer-Douglas-Peucker 0.3 mm) and re-check the simplified polyline against the clearance map.
  5. Each routed bundle becomes an obstacle for the next one, so bundles run side by side, never through each other.
Writes harness_routes.json, read by s43v2.wiring().
Run: python harness_route.py   (needs cadquery, trimesh, scikit-image, scipy)
"""
import glob, json, os, pickle, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["VEXAR_NO_HARNESS"] = "1"
import s43v2 as m           # noqa: E402
import trimesh              # noqa: E402
from scipy import ndimage   # noqa: E402
from skimage.graph import MCP_Geometric   # noqa: E402

P = 0.25
X0, X1, Y0, Y1, Z0, Z1 = -13.0, 79.0, -18.5, 18.5, m.PCB_Z1, 27.0
xs = np.arange(X0, X1, P) + P / 2
ys = np.arange(Y0, Y1, P) + P / 2
zs = np.arange(Z0, Z1, P) + P / 2

# (name, wire count, OD of the bundle, start, end). Ends sit just outside the part they solder/plug into.
XI = m.XIAO
D = m.DRV
# XIAO drops (fixed, the proven v3.3-v3.7 geometry): single 30 AWG wires from the XIAO's left-row pads and back
# pads out through the cover's wiring window and straight down the left sill to the plate. The bundles below
# start where the drops reach the plate. D5 (cell voltage) needs no drop: its 100k/100k divider is soldered
# at the XIAO's own pads.
ZW = m.DECK_Z + m.DECK_T + 1.0 + 2.4 + 0.5
# Only the wires that run along the plate to the front (servo, front lamps) drop down the sill. The driver and
# rear-pod wires go up and over the cell from the XIAO's own pads (see PAD), so nothing climbs back up the slot.
DROP_X = {"GND": 33.0, "BAT": 34.27, "D1": 35.54, "D0": 36.81}   # same order as the pads: no crossing
DROP_SRC = {"GND": (34.3, 13.6), "BAT": (35.0, 13.6)}
# v4.7: D0 is the pad next to the USB socket, and the socket faces the rear. Until now the left row was drawn the other way round.
DROP_SRC.update({f"D{k}": (XI["x0"] + 2.89 + (6 - k) * 2.54, XI["yc"] + XI["w"] / 2) for k in range(5)})
ZDROP = m.PCB_Z1 + 1.2


def PAD(net):
    """A wire soldered straight on a XIAO pad: leaves outboard (left row) or down (BAT/GND back pads)."""
    x, y = DROP_SRC[net]
    if net.startswith("D"):
        return (x, y + 0.6, ZW)
    return (x, y, m.DECK_Z + m.DECK_T + 3.0)


def drops():
    out = []
    for net, xp in DROP_X.items():
        xs_, ys_ = DROP_SRC[net]
        # the sill slot is ~1 mm wide at z 13-16 (cockpit deck edge to the shell sill), centred on y 16.0;
        # below the deck it widens round y 15.6. One wire per x station, so each drop has its own slot length.
        z0 = ZW if net.startswith("D") else m.DECK_Z + m.DECK_T + 3.0
        out.append(dict(name=f"drop_{net}", wires=1, d=0.66 if net in ("GND", "BAT") else 0.5,
                        pts=[[xs_, ys_, z0], [xs_, 16.0, z0], [xp, 16.0, 12.6], [xp, 15.6, 11.4], [xp, 15.6, ZDROP]]))
    return out


def foot(*nets):
    """Where a bundle of these drops leaves the sill: their mean x, inboard of the drops, at plate level."""
    return (sum(DROP_X[n] for n in nets) / len(nets), 14.7, ZDROP)


# One entry per WIRE (the free channels are ~1 mm: a round bundle does not pass, single wires do).
# Signal: 30 AWG Kynar wire-wrap, OD 0.50. Power: 28 AWG PTFE (MIL-W-16878 ET), OD 0.66, ~2.5 A over 60 mm.
# LED leads: the LEDs' own pre-wired litz pair, OD ~0.5 as a twisted pair.
SIG, PWR, LITZ = 0.50, 0.66, 0.50
# v4.5 DRV8833 module, rows as printed on the real board (s43v2.drv_pad). VCC and GND are in the INPUT row; the 3V3 wire goes to EEP (nSLEEP).
# On the module: IN1+IN3, IN2+IN4, OUT1+OUT3, OUT2+OUT4 are joined by short jumpers.
ROW = lambda k, rear: (m.drv_pad(k, rear)[0], D["yb"] - 0.6, m.drv_pad(k, rear)[2])
DRV_IN1, DRV_IN2, DRV_VIN, DRV_GND = ROW(5, 1), ROW(4, 1), ROW(3, 1), ROW(2, 1)
DRV_VCC, DRV_O1, DRV_O2 = ROW(0, 0), ROW(1, 0), ROW(2, 0)
XBAT_P = (34.7, XI["yc"] + XI["w"] / 2 + 0.6, m.DECK_Z + m.DECK_T + 3.0)
X3V3 = (XI["x0"] + 2.89 + 4 * 2.54, XI["yc"] - XI["w"] / 2 - 0.6, m.DECK_Z + m.DECK_T + 3.9)   # right row, pin 12 (3V3)
XR = lambda k: (XI["x0"] + 2.89 + k * 2.54, XI["yc"] - XI["w"] / 2 - 0.6, m.DECK_Z + m.DECK_T + 3.9)            # right row from the front: D7 D8 D9 D10 3V3 GND 5V
TIMW = lambda k: (22.6, 2.4 + k * 1.27, m.TIM["z0"] - m.TIM["wall"] - 0.5)                                           # v4.7 timing sensor, under the slot in the lid
# one row at the PicoBlade 1.25 pitch on the plug centreline (y -13.6); the old diagonal put contact 4 outside the plug, 0.04 from the shell
PODF = lambda k: (21.8, -13.6, m.PCB_Z1 + 7.0 + k * 1.25)        # pod plug, chassis-side contacts 1..4
PODR = lambda k: (33.0, -13.6, m.PCB_Z1 + 7.0 + k * 1.25)        # pod plug, pod-side contacts
FRONT_C = lambda k: (-0.9 + k * 1.25, 5.6, m.PCB_Z1 + 1.6)                 # front plug, chassis side
FRONT_L = lambda k: (-0.9 + k * 1.25, -5.6, m.PCB_Z1 + 1.6)                # front plug, lamp side
SERVO_C = lambda k: (19.05 + k * 1.25, 9.1, m.PCB_Z1 + 8.2)           # servo plug lies across the servo's motor, contacts to the left
BUNDLES = [
    # D1, BAT, GND -> servo plug
    ("servo_sig", 1, SIG, foot("D1"), SERVO_C(0)),
    ("servo_bat", 1, SIG, foot("BAT"), SERVO_C(1)),
    ("servo_gnd", 1, SIG, foot("GND"), SERVO_C(2)),
    # D0 + GND -> front plug (3p, pin 2 blank)
    ("front_sig", 1, SIG, foot("D0"), FRONT_C(0)),
    ("front_gnd", 1, SIG, foot("GND"), FRONT_C(2)),
    # cell plug -> XIAO BAT+/- pads (the XIAO charges the cell over USB-C)
    ("bat_p", 1, PWR, (57.9, 4.6, 11.1), XBAT_P),
    ("bat_n", 1, PWR, (57.9, 3.4, 11.1), (XBAT_P[0] - 0.8, XBAT_P[1], XBAT_P[2])),
    # XIAO BAT/GND drops -> driver VIN/GND: motor current, the longest power run
    ("drv_vin", 1, PWR, PAD("BAT"), DRV_VIN),
    ("drv_gnd", 1, PWR, PAD("GND"), DRV_GND),
    # D2, D3 -> IN1, IN2
    ("drv_in1", 1, SIG, PAD("D2"), DRV_IN1),
    ("drv_in2", 1, SIG, PAD("D3"), DRV_IN2),
    # XIAO 3V3 (right row) -> driver VCC (logic); SLEEP bridged to VCC on the carrier. Pinout: verify on the part.
    ("drv_vcc", 1, SIG, X3V3, DRV_VCC),
    # v4.7 timing sensor: D8, 3V3, GND on the right row -> through the slot in the lid
    ("tim_out", 1, SIG, XR(1), TIMW(0)),
    ("tim_vs", 1, SIG, XR(4), TIMW(1)),
    ("tim_gnd", 1, SIG, XR(5), TIMW(2)),
    # driver OUT1/OUT2 -> pod plug contacts 1, 2
    ("pod_m1", 1, PWR, DRV_O1, PODF(0)),
    ("pod_m2", 1, PWR, DRV_O2, PODF(1)),
    # D4 + GND -> pod plug contacts 3, 4 (rear lamps)
    ("pod_lamp", 1, SIG, PAD("D4"), PODF(2)),
    ("pod_gnd", 1, SIG, PAD("GND"), PODF(3)),
    # front LEDs (litz pairs) -> front plug lamp side
    ("front_led_L", 2, LITZ, (m.LED_X + 1.1, 10.5, 9.6), FRONT_L(0)),
    ("front_led_R", 2, LITZ, (m.LED_X + 1.1, -10.5, 9.6), FRONT_L(2)),
    # pod side: motor terminals -> pod plug contacts 1, 2
    ("motor_p", 1, PWR, (m.MOTOR_X0 - 0.6, m.MOTOR_Y - 1.6, m.MOTOR_Z + 2.6), PODR(0)),
    ("motor_n", 1, PWR, (m.MOTOR_X0 - 0.6, m.MOTOR_Y + 1.6, m.MOTOR_Z + 2.6), PODR(1)),
    # pod side: rear LEDs (litz pairs, through 0.6 holes in the carrier) -> pod plug contacts 3, 4
    ("rear_led_L", 2, LITZ, (m.REAR_LED_X - 0.5, 11.6, m.REAR_LED_Z), PODR(2)),
    ("rear_led_R", 2, LITZ, (m.REAR_LED_X - 0.5, -11.6, m.REAR_LED_Z), PODR(3)),
]
SKIP = ("servo_pads", "wire_bat", "wire_ctl", "wire_servo", "wire_front", "wire_pod", "wire_motor", "wire_rear")


# parts that move with the steering: the others are voxelised once (steer 0), the union is the same
MOVING = ("servo_slider", "servo_pins", "rack_bar", "tie_rods", "knuckle_", "stub_axle_", "bearings_front", "hub_nuts_front", "rim_front", "tyre_front", "cap_front", "letters_front", "spokepaint_front")
_STATIC = []


def voxelise(meshes, shell):
    occ = np.zeros((len(xs), len(ys), len(zs)), bool)
    for name, mesh in meshes.items():
        lo, hi = mesh.bounds
        ix = np.where((xs > lo[0] - P) & (xs < hi[0] + P))[0]
        iy = np.where((ys > lo[1] - P) & (ys < hi[1] + P))[0]
        iz = np.where((zs > lo[2] - P) & (zs < hi[2] + P))[0]
        if not len(ix) or not len(iy) or not len(iz):
            continue
        g = np.stack(np.meshgrid(xs[ix], ys[iy], zs[iz], indexing="ij"), -1).reshape(-1, 3)
        try:
            inside = mesh.contains(g)
        except Exception:
            inside = np.zeros(len(g), bool)
        # thin parts (< 2 voxels) are missed by point sampling: add the surface samples too
        sp = mesh.sample(max(2000, int(mesh.area / (P * P) * 2)))
        occ[ix[0]:ix[-1] + 1, iy[0]:iy[-1] + 1, iz[0]:iz[-1] + 1] |= inside.reshape(len(ix), len(iy), len(iz))
        idx = np.floor((sp - [X0, Y0, Z0]) / P).astype(int)
        ok = (idx >= 0).all(1) & (idx < occ.shape).all(1)
        occ[tuple(idx[ok].T)] = True
    if _STATIC:                                        # shell and plan limits do not change with the steering
        return occ | _STATIC[0]
    parts_occ = occ.copy()
    # shell ceiling: everything above the shell's first inner surface over each column is blocked
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    o = np.c_[X.ravel(), Y.ravel(), np.full(X.size, Z0 + 0.05)]
    # shell walls by ray parity: along +z, a down-facing face enters the wall, an up-facing face leaves it.
    # Wall material is blocked, and so is everything above the last exit (outside the car, over the roof).
    # A first hit that faces up means the ray started inside a skirt (sills and tail reach below the plate).
    loc, ri, ti = shell.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=True)
    nz = shell.face_normals[ti, 2]
    order = np.lexsort((loc[:, 2], ri))
    hits = {}
    for k in order:
        hits.setdefault(ri[k], []).append((loc[k, 2], nz[k] > 0))
    sh = np.zeros_like(occ)
    for r_, hs in hits.items():
        i, j = np.unravel_index(r_, X.shape)
        inside, z_in = False, Z0
        if hs[0][1]:                       # first face up: started inside a wall
            inside = True
        for z_, up in hs:
            if not up and not inside:
                inside, z_in = True, z_
            elif up and inside:
                sh[i, j, (zs > z_in - 0.2) & (zs < z_ + 0.2)] = True
                inside = False
        if inside:
            sh[i, j, zs > z_in - 0.2] = True
        sh[i, j, zs > hs[-1][0]] = True
    # the gate (shell_check.py) wants >= 0.3 from every part to the shell: one voxel (0.25) of shell keep-out
    # on top of the 0.12 every wire keeps gives 0.37
    occ |= ndimage.binary_dilation(sh, iterations=1)
    # outside the plate outline in plan view is blocked below the shell sill (no wire hangs over the edge)
    from shapely.geometry import Point, box as sbox
    bp = m.board_poly().buffer(0.45).union(sbox(36.0, -16.6, 79.0, 16.6))     # the rear pod overhangs the plate
    inplan = np.array([[bp.contains(Point(x, y)) for y in ys] for x in xs])
    occ |= ~inplan[:, :, None]
    _STATIC.append(occ & ~parts_occ)
    return occ


def ijk(p):
    return tuple(int(round((v - a) / P - 0.5)) for v, a in zip(p, (X0, Y0, Z0)))


def xyz(i):
    return (xs[i[0]], ys[i[1]], zs[i[2]])


def rdp(pts, eps):
    pts = np.asarray(pts)
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a
    n = np.linalg.norm(ab) or 1e-9
    d = np.linalg.norm(np.cross(pts - a, ab), axis=1) / n
    k = int(np.argmax(d))
    if d[k] > eps:
        return np.vstack([rdp(pts[:k + 1], eps)[:-1], rdp(pts[k:], eps)])
    return np.vstack([a, b])


def nearest_free(free, p):
    i = np.array(ijk(p))
    best, bd = None, 1e9
    r = 8
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            for dz in range(-r, r + 1):
                j = i + (dx, dy, dz)
                if (j < 0).any() or (j >= free.shape).any():
                    continue
                if free[tuple(j)] and dx * dx + dy * dy + dz * dz < bd:
                    best, bd = tuple(j), dx * dx + dy * dy + dz * dz
    return best, (bd ** 0.5) * P if best else None


def _resample(p, step):
    p = np.asarray(p, float)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    L = np.r_[0, np.cumsum(seg)]
    n = max(3, int(L[-1] / step) + 1)
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, p[:, k]) for k in range(3)], 1)


def relax(routes, occ, iters=400, fixed=()):
    """Wires are flexible: push overlapping wires apart and out of parts, keep each end fixed, smooth a little.
    Part distance from the voxel field (trilinear), target r + 0.2 to absorb the 0.25 voxel error; wire to wire,
    target r_a + r_b + 0.03."""
    from scipy.ndimage import map_coordinates
    from scipy.spatial import cKDTree
    dist = ndimage.distance_transform_edt(~occ) * P
    gx, gy, gz = np.gradient(dist, P)

    def sample(f, q):
        c = ((q - [X0, Y0, Z0]) / P - 0.5).T
        return map_coordinates(f, c, order=1, mode="nearest")
    W = [_resample(r["pts"], 0.2) for r in routes]
    rad = [r["d"] / 2 for r in routes]
    for it in range(iters):
        allp = np.vstack(W)
        owner = np.concatenate([[k] * len(w) for k, w in enumerate(W)])
        idx = np.concatenate([np.arange(len(w)) for w in W])
        tree = cKDTree(allp)
        moved = 0.0
        for k, w in enumerate(W):
            if routes[k]["name"] in fixed:
                continue
            f = np.zeros_like(w)
            # parts
            d = sample(dist, w)
            need = rad[k] + 0.2
            g = np.stack([sample(gx, w), sample(gy, w), sample(gz, w)], 1)
            gn = np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
            f += np.clip(need - d, 0, 0.3)[:, None] * g / gn
            # other wires (skip samples near any shared end: junctions are real)
            for i, q in enumerate(w):
                for j in tree.query_ball_point(q, rad[k] + 0.66 / 2 + 0.05):
                    o = owner[j]
                    if o == k:
                        continue
                    lo = min(idx[j], len(W[o]) - 1 - idx[j]) * 0.2
                    li = min(i, len(w) - 1 - i) * 0.2
                    if lo < 1.5 or li < 1.5:
                        continue
                    v = q - allp[j]
                    dd = np.linalg.norm(v) + 1e-9
                    gap = rad[k] + rad[o] + 0.03 - dd
                    if gap > 0:
                        f[i] += 0.5 * gap * v / dd
            # smoothing
            f[1:-1] += 0.15 * (0.5 * (w[:-2] + w[2:]) - w[1:-1])
            f[0] = f[-1] = 0
            for e in (1, 2):                      # the first and last 0.4 mm leave the pad straight
                f[e] *= 0.3
                f[-1 - e] *= 0.3
            W[k] = w + np.clip(f, -0.08, 0.08)
            moved = max(moved, float(np.abs(f).max()))
        if moved < 0.004:
            break
    print(f"relax: {it + 1} iterations, last move {moved:.3f} mm")
    out = []
    for r, w in zip(routes, W):
        pts = rdp(w, 0.04)
        out.append(dict(r, pts=[[round(float(c), 3) for c in q] for q in pts]))
    return out


POD_SIDE = ("motor_", "rear_led_")
SHELL_GAP = 0.33                                   # the gate wants >= 0.3 from every part to the shell


def shell_push(routes, shell, iters=60):
    """Exact pass against the shell mesh (the voxel shell can miss near-vertical walls by a voxel):
    every wire sample nearer than r + SHELL_GAP to the shell moves straight away from it; ends stay put."""
    out = []
    for r in routes:
        w = _resample(r["pts"], 0.2)
        need = r["d"] / 2 + SHELL_GAP
        for _ in range(iters):
            cp, dist, _ = trimesh.proximity.closest_point(shell, w[1:-1])
            bad = dist < need
            if not bad.any():
                break
            v = w[1:-1] - cp
            v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
            # a sample inside the shell material would be pushed the wrong way; the router never puts one there
            f = np.where(bad[:, None], (need - dist + 0.01)[:, None] * v, 0.0)
            w[1:-1] += np.clip(f, -0.1, 0.1)
            w[1:-1] += 0.1 * (0.5 * (w[:-2] + w[2:]) - w[1:-1]) * (~bad)[:, None]
        dmin = float(trimesh.proximity.closest_point(shell, w[1:-1])[1].min() - r["d"] / 2) if len(w) > 2 else 9
        out.append(dict(r, pts=[[round(float(c), 3) for c in q] for q in rdp(w, 0.02)], shell_gap_mm=round(dmin, 3)))
    return out


def shell_push_files():
    shell = m.body_mesh()
    for fn in sorted(glob.glob(os.path.join(HERE, "harness_routes*.json"))):
        d = json.load(open(fn))
        d["routes"] = shell_push(d["routes"], shell)
        json.dump(d, open(fn, "w"), indent=1)
        worst = min(d["routes"], key=lambda r: r["shell_gap_mm"])
        print(f"{os.path.basename(fn)}: worst wire-to-shell {worst['shell_gap_mm']:.2f} ({worst['name']})")
STEERS = (0.0, 12.0, -12.0, 25.0, -25.0)      # 25 = the steering stop (shell_check STEER_MAX)


def _pose(steer):
    out = {}
    for name, wp, _, _ in m.build(with_body=False, steer=steer):
        if name.startswith(SKIP) or (steer != 0 and not name.startswith(MOVING)):
            continue
        v, t = wp.val().tessellate(0.05, 0.3) if len(wp.vals()) == 1 else m.cq.Compound.makeCompound(wp.vals()).tessellate(0.05, 0.3)
        out[name] = ([(q.x, q.y, q.z) for q in v], t)
    return steer, out


def main():
    t0 = time.time()
    shell = m.body_mesh()
    # the steering sweeps the rack, tie rods, knuckles and front wheels: the free space is what stays free over
    # the whole lock-to-lock travel, so the occupancy is the union of the model at these steer angles
    occ = None
    from multiprocessing import get_context
    pool = get_context("fork").Pool(int(os.environ.get("HARNESS_JOBS", "3")))
    for steer, meshes in pool.imap(_pose, STEERS):             # in order: steer 0 first
        meshes = {n: trimesh.Trimesh(v, f, process=True) for n, (v, f) in meshes.items()}
        o = voxelise(meshes, shell)
        occ = o if occ is None else (occ | o)
        print(f"steer {steer:+.0f}: {len(meshes)} parts, {time.time() - t0:.0f}s")
    if os.environ.get("HARNESS_DUMP"):
        np.save(os.environ["HARNESS_DUMP"], occ)
    print(f"voxels {occ.shape} blocked {occ.mean():.2f}, {time.time() - t0:.0f}s")
    out, report = drops(), []

    # A routed wire blocks a core of radius r - 0.12; the next wire keeps its own r + 0.12 from any obstacle,
    # so two wires may lie TOUCHING (centre distance = sum of radii), as in a laced loom, never through each other.
    # The last 1.5 mm at each end stays open: several wires land on one pad or one plug.
    wire_occ = np.zeros_like(occ)

    def block(poly, od):
        poly = np.asarray(poly, float)
        ends = [np.asarray(poly[0]), np.asarray(poly[-1])]
        rr = max(0.0, od / 2 - 0.12)
        g = np.arange(-2, 3)
        for p0, p1 in zip(poly[:-1], poly[1:]):
            for s in np.linspace(0, 1, max(2, int(np.linalg.norm(p1 - p0) / 0.1))):
                q = p0 + s * (p1 - p0)
                if min(np.linalg.norm(q - e) for e in ends) < 1.5:
                    continue
                c = np.array(ijk(q))
                for dx in g:
                    for dy in g:
                        for dz in g:
                            j = c + (dx, dy, dz)
                            if (j >= 0).all() and (j < occ.shape).all() and np.linalg.norm(np.array(xyz(j)) - q) <= rr:
                                wire_occ[tuple(j)] = True
    # Pod-side wires span the chassis and the pod, which moves with the wheelbase. At a non-nominal WB the
    # chassis wires are taken from the nominal route (they do not move) and only the pod-side wires are re-routed.
    nominal = abs(m.WB - m.WB_NOM) < 1e-6
    bundles = BUNDLES
    if not nominal:
        nom = json.load(open(os.path.join(HERE, "harness_routes.json")))["routes"]
        out = [r for r in nom if not r["name"].startswith(POD_SIDE)]
        bundles = [b for b in BUNDLES if b[0].startswith(POD_SIDE)]
    for dr in out:
        block(dr["pts"], dr["d"])
    for name, n, od, a, b in bundles:
        dist = ndimage.distance_transform_edt(~(occ | wire_occ)) * P
        need = od / 2 + 0.12                              # 0.12 clear of every part (tied down, not touching)
        free = dist >= need
        free[tuple(slice(max(0, c - 1), c + 2) for c in ijk(a))] |= dist[tuple(slice(max(0, c - 1), c + 2) for c in ijk(a))] >= od / 2 - 0.05
        ia, ea = nearest_free(free, a)
        ib, eb = nearest_free(free, b)
        if ia is None or ib is None:
            report.append(dict(name=name, ok=False, why="end not reachable", a_off=ea, b_off=eb))
            print(name, "END BLOCKED", ea, eb)
            continue
        # cost: 1 per mm, + height above the plate, + flying in open space (> 1.5 mm from any surface)
        zc = (zs[None, None, :] - Z0) / 20.0
        cost = 1.0 + 0.6 * zc + 0.8 * np.clip(dist - need - 0.6, 0, 3) / 3
        cost[~free] = np.inf
        mcp = MCP_Geometric(cost, fully_connected=True)
        cum, _ = mcp.find_costs([ia], [ib])
        if not np.isfinite(cum[ib]):
            report.append(dict(name=name, ok=False, why="no path"))
            print(name, "NO PATH")
            continue
        path = [xyz(i) for i in mcp.traceback(ib)]
        poly = rdp(np.array([a] + path + [b]), 0.12)
        # verify the simplified polyline against the clearance map (sample every 0.1 mm)
        worst = 9.0
        for p0, p1 in zip(poly[1:-2], poly[2:-1]):
            for s in np.linspace(0, 1, max(2, int(np.linalg.norm(p1 - p0) / 0.1))):
                q = p0 + s * (p1 - p0)
                worst = min(worst, dist[ijk(q)] - od / 2)
        length = float(sum(np.linalg.norm(p1 - p0) for p0, p1 in zip(poly[:-1], poly[1:])))
        out.append(dict(name=name, wires=n, d=od, pts=[[round(float(c), 2) for c in q] for q in poly]))
        report.append(dict(name=name, ok=True, length_mm=round(length, 1), clearance_min_mm=round(float(worst), 2),
                           end_offsets_mm=[round(ea, 2), round(eb, 2)], points=len(poly)))
        print(f"{name}: {length:.0f} mm, {len(poly)} pts, clearance {worst:.2f}, ends off {ea:.2f}/{eb:.2f}")
        block(poly, od)                                  # this bundle is now an obstacle for the next
    if nominal:
        out = relax(out, occ)
        out = shell_push(out, shell)
        fn = "harness_routes.json"
    else:
        out = relax(out, occ, fixed={r["name"] for r in out if not r["name"].startswith(POD_SIDE)})
        out = shell_push([r for r in out if r["name"].startswith(POD_SIDE)], shell)
        fn = f"harness_routes_wb{m.WB:g}.json"
    json.dump(dict(note=f"v3.8 harness bundle centre-lines at WB {m.WB:g}, from harness_route.py", wb=m.WB,
                   routes=out, report=report), open(os.path.join(HERE, fn), "w"), indent=1)
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    if "--shell-push" in sys.argv:
        shell_push_files()
    else:
        main()
