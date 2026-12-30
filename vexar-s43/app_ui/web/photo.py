"""Photographs of the league track, for the app, the deck and the track folder: open the scene of ../../track/summit2/scene2.py, give it the surfaces, the light and the lens of a real shoot, and render.
    HDR=<folder of CC0 HDRIs> python photo.py <summit.blend> <out dir> <shots> <samples> [scale]        writes <shot>.exr; photo_grade.py turns them into pictures
ADART=own (our marks on the 13 advertising panels: app) | ads (the sponsors of broadcast/ads.json, as viewers see it: deck) | plain (grey, as in the hangar; the default).
Geometry of track and car is not touched: only surface detail (stone grain, rubber, dust, paint film), lamps, camera places, cars on the lap and their movement."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector as V
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "..", "track", "summit2")); import track_plan as T
BL, OUT, SHOTS, SPP = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3].split(","), int(sys.argv[4]); SC = float(sys.argv[5]) if len(sys.argv) > 5 else 1; HDR = os.environ["HDR"]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene; M = bpy.data.materials; CARS = {int(n[4:6]): bpy.data.collections[n] for n in json.loads(sc["cars"])}
K = max(v.co.x for v in CARS[2].objects["shell"].data.vertices) / 3.33 if "shell" in CARS[2].objects else None
K = K or .0244
lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 3294.6 for i in (1, 3, 5))
rng = np.random.default_rng(5)


# ---------------------------------------------------------------- small node language
class G:
    def __init__(s, m): s.nt = m.node_tree; s.b = next(n for n in s.nt.nodes if n.type == "BSDF_PRINCIPLED"); s.tc = s.n("TexCoord").outputs["Object"]
    def n(s, t): return s.nt.nodes.new("ShaderNode" + t)
    def put(s, k, v):
        if isinstance(v, (int, float)): k.default_value = v
        elif isinstance(v, tuple): k.default_value = (*v, 1)[:len(k.default_value)]
        else: s.nt.links.new(v, k)
    def old(s, k): k = s.b.inputs[k]; return k.links[0].from_socket if k.is_linked else (tuple(k.default_value)[:3] if hasattr(k.default_value, "__len__") else k.default_value)
    def m(s, op, a, b=0., c=None):
        q = s.n("Math"); q.operation = op
        for i, v in enumerate((a, b) if c is None else (a, b, c)): s.put(q.inputs[i], v)
        return q.outputs[0]
    def noise(s, scale, det=4, rough=.55, vec=None): q = s.n("TexNoise"); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = det; q.inputs["Roughness"].default_value = rough; s.put(q.inputs["Vector"], vec or s.tc); return q.outputs[0]
    def cell(s, scale, out="Color", vec=None): q = s.n("TexVoronoi"); q.inputs["Scale"].default_value = scale; s.put(q.inputs["Vector"], vec or s.tc); return q.outputs[out]
    def ramp(s, v, a, b, lo=0., hi=1.): q = s.n("MapRange"); q.interpolation_type = "SMOOTHSTEP"; [s.put(q.inputs[k], x) for k, x in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi))]; return q.outputs[0]
    def mix(s, k, a, b, mode="MIX"): q = s.n("Mix"); q.data_type = "RGBA"; q.blend_type = mode; s.put(q.inputs[0], k); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]
    def bump(s, h, dist, strength=1., nor=None):
        q = s.n("Bump"); q.inputs["Distance"].default_value = dist; q.inputs["Strength"].default_value = strength; s.put(q.inputs["Height"], h); nor and s.put(q.inputs["Normal"], nor); return q.outputs[0]
    def sep(s, v): q = s.n("SeparateXYZ"); s.put(q.inputs[0], v); return q.outputs
    def vec(s, x, y, z=0.): q = s.n("CombineXYZ"); [s.put(q.inputs[i], v) for i, v in enumerate((x, y, z))]; return q.outputs[0]
    def set(s, **k): [s.put(s.b.inputs[a.replace("_", " ")], v) for a, v in k.items()]


# ---------------------------------------------------------------- surfaces
TN = np.roll(T.C, -1, 0) - np.roll(T.C, 1, 0); TN /= np.linalg.norm(TN, axis=1, keepdims=True); NR = np.c_[-TN[:, 1], TN[:, 0]]; N = len(T.C); STEP = T.LAP / N
ang = np.unwrap(np.arctan2(TN[:, 1], TN[:, 0])); KU = np.diff(np.r_[ang, ang[0] + round((ang[-1] - ang[0]) / 2 / math.pi) * 2 * math.pi]) / STEP
sm = lambda a, w: np.convolve(np.r_[a[-w:], a, a[:w]], np.ones(2 * w + 1) / (2 * w + 1), "valid")
LINE = np.clip(sm(sm(KU, 40), 60) / 1.5e-3, -1, 1) * 70                          # where the cars really run: towards the inside of a bend
C3 = np.c_[T.C, T.Z]


def road_uv():
    """(metres along the lap, metres beside the driven line) on every tarmac piece, for rubber marks that follow the road."""
    from scipy.spatial import cKDTree
    tr = cKDTree(C3)
    for o in sc.objects:
        if o.type != "MESH" or not o.data.materials or o.data.materials[0] is None or o.data.materials[0].name != "asphalt": continue
        me = o.data; v = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) * 1000; L = len(v) // 2; mid = (v[:L] + v[L:]) / 2; i = tr.query(mid)[1]; ss = T.s[i].astype(float)
        jump = np.where(np.diff(ss) < -T.LAP / 2)[0]
        for j in jump: ss[j + 1:] += T.LAP
        e = ((v[:, :2] - T.C[np.r_[i, i]]) * NR[np.r_[i, i]]).sum(1); li = np.empty(len(me.loops), "i"); me.loops.foreach_get("vertex_index", li)
        for nm, q in (("lap", np.c_[np.r_[ss, ss], e - LINE[np.r_[i, i]]]), ("edge", np.c_[np.r_[ss, ss], e / T.HW[np.r_[i, i]]])):
            u = me.uv_layers.new(name=nm); u.data.foreach_set("uv", (q[li] / (1000 if nm == "lap" else np.array([1000, 1]))).astype("f").ravel())


def tarmac():
    g = G(M["asphalt"]); u = g.n("UVMap"); u.uv_map = "lap"; s_, e_, _ = g.sep(u.outputs[0]); w = g.n("UVMap"); w.uv_map = "edge"; rim = g.m("ABSOLUTE", g.sep(w.outputs[0])[1])
    stones = g.sep(g.cell(2100))[0]; big = g.noise(5, 5); mid = g.noise(60, 5, .6)
    c = g.mix(g.ramp(stones, .0, 1.), lin("#232528"), lin("#5b5e62")); c = g.mix(g.m("GREATER_THAN", stones, .93), c, lin("#8d8f90")); c = g.mix(g.ramp(big, .35, .68, 0, .45), c, lin("#2b2c2f")); c = g.mix(g.ramp(mid, .5, .75, 0, .3), c, lin("#6d6b66"))
    streak = g.noise(1, 6, .7, g.vec(g.m("MULTIPLY", s_, 1.7), g.m("MULTIPLY", e_, 170))); band = g.ramp(g.m("ABSOLUTE", e_), .018, .085, 1., 0.); rub = g.m("MULTIPLY", g.m("MULTIPLY", band, g.ramp(streak, .36, .66)), .80)
    c = g.mix(rub, c, lin("#121214")); dust = g.m("MULTIPLY", g.ramp(rim, .72, 1.0), g.ramp(g.noise(24, 6, .65), .36, .68)); c = g.mix(g.m("MULTIPLY", dust, .55), c, lin("#8a7f70"))
    h = g.m("ADD", g.m("MULTIPLY", g.cell(2100, "Distance"), -1.), g.m("MULTIPLY", g.noise(420, 3), .7))
    g.set(Base_Color=c, Roughness=g.m("SUBTRACT", g.ramp(big, .3, .7, .66, .84), g.m("MULTIPLY", rub, .28)), Normal=g.bump(h, .00016, .85), Specular_IOR_Level=.42)


def worn_lines():
    for n in ("line_white", "line_black"):
        if n not in M: continue
        g = G(M[n]); worn = g.m("MULTIPLY", g.ramp(g.noise(170, 8, .72), .56, .66), .75); g.set(Base_Color=g.mix(worn, g.mix(g.noise(40, 4), lin("#d9d8d2"), lin("#b9b6ad")) if "white" in n else lin("#17181a"), lin("#4a4b4d")), Roughness=.55, Normal=g.bump(g.cell(2100, "Distance"), .0001, .6))


def rough_ground():
    """Sand, stone and paving: grain down to a fifth of a millimetre, as cast and flocked model scenery has."""
    for m in M:
        if not m.use_nodes or not any(n.type == "BSDF_PRINCIPLED" for n in m.node_tree.nodes): continue
        if m.name.split(".")[0] in ("mount_rock", "terrain", "ground") or "rock" in m.name and not m.name.startswith("wr"):
            g = G(m); c = g.old("Base Color"); sp = g.sep(g.cell(1500))[0]; road = m.name.startswith("rally"); c = g.mix(1., c, g.mix(g.ramp(sp, 0, 1), (.70, .68, .66), (1.30, 1.27, 1.22)), "MULTIPLY"); c = g.mix(g.ramp(g.noise(38, 7, .7), .52, .74, 0, .38), c, lin("#a08a6c")); h = g.m("ADD", g.m("MULTIPLY", g.noise(130, 9, .72), 4. if not road else 1.4), g.m("MULTIPLY", g.cell(1500, "Distance"), -.6)); old = g.old("Normal")
            g.set(Base_Color=c, Roughness=.92, Normal=g.bump(h, .0007 if not road else .0003, .8, old if not isinstance(old, tuple) else None), Specular_IOR_Level=.25)
        elif m.name.startswith("paving"):
            g = G(m); c = g.mix(g.ramp(g.noise(30, 7, .7), .45, .72, 0, .5), g.old("Base Color"), lin("#39393a")); old = g.old("Normal"); g.set(Base_Color=c, Roughness=g.ramp(g.noise(18, 5), .3, .7, .5, .85), Normal=g.bump(g.noise(700, 3), .0001, .6, None if isinstance(old, tuple) else old))
        elif m.name.split(".")[0] in ("conc", "conc_w", "concrete", "ply", "sp_dark", "under_white", "bridge"):
            g = G(m); c = g.old("Base Color"); g.set(Base_Color=g.mix(g.ramp(g.noise(22, 7, .68), .4, .75, 0, .35), c, tuple(q * .45 for q in c) if isinstance(c, tuple) else lin("#3a3a3a")), Roughness=g.ramp(g.noise(60, 5), .3, .7, .45, .8), Normal=g.bump(g.noise(900, 3), .00006, .5))


def sandstone():
    """Red Negev sandstone: beds of colour that follow the height, wavy as laid down; sand on the flats, dark varnish and grain on the faces."""
    def beds(g, amp): z = g.m("ADD", g.m("ADD", g.sep(g.tc)[2], g.m("MULTIPLY", g.noise(7, 3), .030)), g.m("MULTIPLY", g.noise(45, 5, .6), amp)); return z
    for n in ("sandstone", "rally_road"):
        if n not in M: continue
        g = G(M[n]); road = n == "rally_road"; ge = g.n("NewGeometry"); nz = g.sep(ge.outputs["True Normal"])[2]; z = beds(g, .012); big = g.noise(1, 5, .72, g.vec(0., 0., g.m("MULTIPLY", z, 38))); fine = g.noise(1, 4, .7, g.vec(g.m("MULTIPLY", g.sep(g.tc)[0], 6), g.m("MULTIPLY", g.sep(g.tc)[1], 6), g.m("MULTIPLY", z, 260))); r = g.n("ValToRGB"); g.put(r.inputs[0], big); cr = r.color_ramp
        for p, h in ((.30, "#6a4030"), (.40, "#94573c"), (.46, "#85492f"), (.52, "#a97150"), (.57, "#8d5439"), (.63, "#b88f69"), (.72, "#754430")):
            e = cr.elements.new(p); e.color = (*lin(h), 1)
        x_, y_, z_ = g.sep(g.tc); var = g.noise(1, 5, .65, g.vec(g.m("MULTIPLY", x_, 70), g.m("MULTIPLY", y_, 70), g.m("MULTIPLY", z_, 7))); rock = g.mix(g.ramp(g.noise(5, 4), .35, .65, .15, .75), r.outputs[0], lin("#8f5c45")); rock = g.mix(g.ramp(fine, .35, .65, .34, 0), rock, lin("#54301f")); rock = g.mix(g.ramp(var, .52, .72, 0, .6), rock, lin("#3d2922")); rock = g.mix(g.ramp(g.noise(14, 6, .7), .55, .8, 0, .55), rock, lin("#3f2219")); grain = g.sep(g.cell(1300))[0]
        sand = g.mix(g.noise(26, 7, .7), lin("#94704f"), lin("#bb9b78")); sand = g.mix(g.ramp(g.noise(9, 5), .4, .7), sand, lin("#8a593c")); k = g.ramp(g.m("ADD", nz, g.m("MULTIPLY", g.m("SUBTRACT", g.noise(80, 5), .5), .35)), .74, .93); c = g.mix(k, rock, sand)
        if road: uvn = g.n("UVMap"); rutv = g.sep(uvn.outputs[0])[0]; vline = g.noise(60, 5, .7); c = g.mix(g.ramp(vline, .35, .7), lin("#8a674c"), lin("#6b4e3a")); c = g.mix(g.ramp(g.noise(12, 5), .45, .75, 0, .5), c, lin("#a98360")); c = g.mix(g.ramp(rutv, .1, 1., 0, .62), c, lin("#5a3a28"))
        c = g.mix(1., c, g.mix(g.ramp(grain, 0, 1), (.62, .60, .58), (1.36, 1.33, 1.28)), "MULTIPLY"); peb = g.cell(420, "Distance"); h = g.m("ADD", g.m("ADD", g.m("MULTIPLY", g.noise(110, 9, .75), 3.), g.m("MULTIPLY", fine, 0. if road else 1.6)), g.m("MULTIPLY", g.cell(1300, "Distance"), -.7))
        g.set(Base_Color=c, Roughness=.93, Specular_IOR_Level=.22, Normal=g.bump(h, .0009 if not road else .0004, .9))


def set_dressing():
    for n, b in (("brick_a", ("#7a3f2d", "#934e37", "#a89a8a")), ("brick_b", ("#9c8a70", "#ab9a80", "#cbbfae")), ("brick_c", ("#4f3f3a", "#5f4b44", "#8c8078"))):
        if n not in M: continue
        g = G(M[n]); x, y, z = g.sep(g.tc); br = g.n("TexBrick"); g.put(br.inputs["Vector"], g.vec(g.m("ADD", x, y), z)); [setattr(br.inputs[k], "default_value", v) for k, v in (("Scale", 1.), ("Brick Width", .0052), ("Row Height", .0018), ("Mortar Size", .00016))]; [setattr(br.inputs[k], "default_value", (*lin(v), 1)) for k, v in zip(("Color1", "Color2", "Mortar"), b)]
        c = g.mix(g.ramp(g.noise(26, 7, .7), .45, .78, 0, .55), br.outputs[0], lin("#2f2824")); g.set(Base_Color=c, Roughness=.88, Normal=g.bump(g.m("ADD", g.m("MULTIPLY", br.outputs["Fac"], -1.), g.m("MULTIPLY", g.noise(900, 3), .5)), .00022, .8))
    for n, hi in (("concrete", .5), ("conc_dark", .45), ("white_m", .25), ("roof_m", .5), ("dark", .15), ("red_steel", .2), ("table_black", .15), ("kerb_red", .55), ("tyre_stack", .4), ("steel", .3)):
        if n not in M: continue
        g = G(M[n]); c = g.old("Base Color"); dk = tuple(q * .42 for q in c); u = 1. if n == "hall_floor" else 1; f = .12 if n == "hall_floor" else 1; g.set(Base_Color=g.mix(g.ramp(g.noise(24 * f, 8, .72), .42, .76, 0, hi), c, dk if n not in ("dark", "table_black", "tyre_stack", "red_steel") else lin("#6b5f55")), Roughness=g.ramp(g.noise(60 * f, 6, .7), .3, .72, max(.12, g.b.inputs["Roughness"].default_value - .16), min(.95, g.b.inputs["Roughness"].default_value + .14)), Normal=g.bump(g.noise(900 * f, 3), .00006 / f, .5))
    if "hall_floor" in M: g = G(M["hall_floor"]); g.set(Base_Color=g.mix(g.ramp(g.noise(1.1, 9, .72), .3, .72), lin("#4e4945"), lin("#2c2926")), Roughness=.72, Specular_IOR_Level=.22)
    for n in ("water", "foam"):
        if n in M: g = G(M[n]); x, y, z = g.sep(g.tc); st = g.noise(1, 5, .7, g.vec(g.m("MULTIPLY", x, 620), g.m("MULTIPLY", y, 90), g.m("MULTIPLY", z, 26))); g.set(Alpha=g.ramp(st, .44, .62, .04, .8 if n == "water" else .95), Base_Color=lin("#dbe8ea"), Roughness=.25, Normal=g.bump(st, .002, .8))
    if "pool" in M: g = G(M["pool"]); g.set(Normal=g.bump(g.noise(120, 5, .6), .0016, .8), Base_Color=lin("#1a6a6c"), Roughness=.04)
    for m in M:
        if m.name.startswith("frond") or not m.use_nodes: continue


def car_paint():
    for m in M:
        n = m.name
        if not m.use_nodes: continue
        if n.startswith("paint") and n.split(".")[0] == "paint":
            g = G(m); z = g.m("DIVIDE", g.sep(g.tc)[2], K); c = g.old("Base Color"); d = g.m("MULTIPLY", g.ramp(z, .62, .16), g.ramp(g.noise(420, 7, .7), .30, .72)); film = g.m("MULTIPLY", g.ramp(g.noise(160, 8, .75), .52, .8), .10); d = g.m("ADD", g.m("MULTIPLY", d, DIRT), film)
            g.set(Base_Color=g.mix(d, c, lin("#8b7c68")), Roughness=g.m("ADD", .30, g.m("MULTIPLY", d, .45)), Metallic=.0, Coat_Weight=g.m("SUBTRACT", 1., g.m("MULTIPLY", d, .9)), Coat_Roughness=g.ramp(g.noise(300, 6, .7), .35, .8, .03, .16), Coat_IOR=1.5, Normal=g.bump(g.noise(1500, 2), .00003, .25)); g.set(Coat_Normal=g.bump(g.noise(900, 2), .00003, .35))
        elif n == "wr_tyre":
            g = G(m); z = g.sep(g.tc)[2]; r = g.ramp(g.noise(700, 6, .7), .4, .75); g.set(Base_Color=g.mix(g.m("MULTIPLY", r, .55), lin("#17171a"), lin("#55504a")), Roughness=.82, Normal=g.bump(g.noise(2600, 3), .00005, .7), Specular_IOR_Level=.3)
        elif n == "wr_letters": G(m).set(Base_Color=lin("#a9abad"), Roughness=.8)
        elif n == "wr_glass": g = G(m); g.set(Base_Color=lin("#0a0c0e"), Roughness=g.ramp(g.noise(260, 6, .7), .45, .85, .02, .16), Coat_Weight=1.)
        elif n.endswith("_rim"): g = G(m); g.set(Base_Color=g.mix(g.ramp(g.noise(500, 6, .7), .45, .8, 0, .35), g.old("Base Color"), lin("#6f675c")), Roughness=.36, Normal=g.bump(g.noise(3000, 2), .00002, .4))
        elif n.startswith("wr_#"): g = G(m); g.set(Roughness=g.ramp(g.noise(800, 4), .3, .7, .38, .62), Normal=g.bump(g.noise(3500, 2), .00002, .5))
        elif n == "wr_led_f": G(m).set(Emission_Strength=LAMP, Emission_Color=lin("#fff4e2"))
        elif n == "wr_led_r": G(m).set(Emission_Strength=5.)
    if "clear_rail" in M: g = G(M["clear_rail"]); g.set(Roughness=g.ramp(g.noise(70, 7, .7), .45, .8, .05, .35), Alpha=g.ramp(g.noise(55, 8, .75), .45, .8, .09, .22))


DIRT, LAMP = float(os.environ.get("DIRT", ".55")), float(os.environ.get("LAMP", "14")); road_uv(); tarmac(); worn_lines(); sandstone(); set_dressing(); rough_ground(); car_paint()


def ad_panels(kind):
    if kind == "plain": return
    sys.path.insert(0, os.path.join(H, "..", "..", "broadcast")); import vads
    cfg = vads.load(); own = [dict(name=n, ink=[245, 247, 250], accent=a) for n, a in (("VEXAR", [228, 255, 0]), ("SUMMIT", [0, 136, 255]))]
    for i, a in enumerate(T.ADS):
        sp = own[i % 4 == 2] if kind == "own" else cfg["sponsors"][next(q["sponsor"] for q in cfg["slots"] if q["id"] == a["id"])]; im = np.flipud(vads.panel(sp, *a["size"])).astype("f") / 255; h, w = im.shape[:2]
        o = bpy.data.images.new("ad", w, h); o.pixels.foreach_set(np.concatenate([im, np.ones((h, w, 1), "f")], -1).ravel()); o.pack(); m = M["ad_" + a["id"]]; g = G(m); t = g.n("TexImage"); t.image = o; g.set(Base_Color=t.outputs[0], Emission_Color=t.outputs[0], Emission_Strength=.9, Roughness=.4)
ad_panels(os.environ.get("ADART", "plain"))


# ---------------------------------------------------------------- places on the lap and cars
at = lambda s: int(np.argmin(np.abs(T.s - s % T.LAP)))
def rel(s, a, e, z): i = at(s); return V((*(T.C[i] + a * TN[i] + e * NR[i]), T.Z[i] + z)) / 1000
def pose(s, e, yaw=0., dz=0.):
    f, r = (lambda q: V((*(T.C[q] + e * NR[q]), T.Z[q])))(at(s)), (lambda q: V((*(T.C[q] + e * NR[q]), T.Z[q])))(at(s - 61.5)); d = (f - r).normalized(); l = V((0, 0, 1)).cross(d).normalized(); u = d.cross(l); R = Matrix((-d, -l, u)).transposed()
    if yaw: mid = (f + r) / 2; Q = Matrix.Rotation(math.radians(yaw), 3, u); f = mid + Q @ (f - mid); R = Q @ R
    q = R.to_4x4(); q.translation = f / 1000 + V((0, 0, .0012 + dz)); return q
LIVE = []
def key(o, m0, m1):
    for f, m in ((0, m0), (2, m1)): o.matrix_basis = m; o.rotation_mode = "QUATERNION"; o.matrix_basis = m; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    for c in o.animation_data.action.fcurves: [setattr(k, "interpolation", "LINEAR") for k in c.keyframe_points]
def new(n, par=None): o = bpy.data.objects.new(n, None); sc.collection.objects.link(o); o.parent = par; LIVE.append(o); return o
def put_car(liv, s, e, yaw=0., steer=0., v=0., bare=False):
    """One car. v = millimetres it moves while the shutter is open; steer in degrees, positive to the left. bare = without the shell (chassis picture)."""
    root = new("root")
    if v: key(root, pose(s - v / 2, e, yaw), pose(s + v / 2, e, yaw))
    else: root.matrix_basis = pose(s, e, yaw)
    hub = {}
    for ax, x, w in (("front", 0., .76), ("rear", 2.52, .785)):
        for sd, sg in (("L", 1), ("R", -1)):
            k = new("knuckle", root); t = next((o for o in CARS[liv].objects if o.name.startswith("tyre_%s_%s" % (ax, sd))), None); k.location = sum((V(c) for c in t.bound_box), V()) / 8 if t else V((x, sg * w, .307)) * K; k.rotation_euler = (0, 0, math.radians(steer) if ax == "front" else 0); h = new("hub", k); hub[ax + "_" + sd] = (h, k.location.copy())
            a0 = rng.uniform(0, 6.28); turn = v / 8.
            key(h, Matrix.Rotation(a0, 4, "Y"), Matrix.Rotation(a0 - turn, 4, "Y")) if v else setattr(h, "rotation_euler", (0, a0, 0))
    for o in CARS[liv].objects:
        if bare and o.name.split(".")[0] in ("shell", "leds_x"): continue
        q = bpy.data.objects.new(o.name, o.data); sc.collection.objects.link(q); LIVE.append(q); w = next((k for k in hub if o.name.split(".")[0].endswith(k) and o.name.startswith(("rim", "tyre", "cap", "letters", "spokepaint"))), None)
        if w:      # the wheel mesh is centred on its axle: Cycles blurs the origin in a straight line, so an origin at the front axle smears the rear wheels
            c = hub[w][1]; mk = o.data.name + "@axle"; me = bpy.data.meshes.get(mk)
            if me is None: me = o.data.copy(); me.name = mk; me.transform(Matrix.Translation(-c))
            q.data = me; q.parent = hub[w][0]
        else: q.parent = root
    return root


# ---------------------------------------------------------------- light
for o in sc.objects:
    if o.type == "LIGHT": o["e0"] = o.data.energy
w = sc.world; nt = w.node_tree; env = nt.nodes.new("ShaderNodeTexEnvironment"); mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); bg = nt.nodes["Background"]; nt.links.new(env.outputs[0], bg.inputs[0])
def lamp(at_, to, size, watt, col, shape="DISK", sy=None):
    q = bpy.data.lights.new("key", "AREA"); q.shape = shape; q.size = size; q.energy = watt; q.color = col
    if sy: q.size_y = sy
    o = bpy.data.objects.new("key", q); sc.collection.objects.link(o); o.location = at_; o.rotation_euler = (V(to) - V(at_)).to_track_quat("-Z", "Y").to_euler(); LIVE.append(o); return o
def sun(to, az, el, d, size, watt, col): az, el = math.radians(az), math.radians(el); lamp(V(to) + d * V((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))), to, size, watt, col)
WARM, COOL, NEUT = (1, .72, .45), (.62, .78, 1), (1, .95, .88)


cam = sc.camera; cd = cam.data; r = sc.render; c_ = sc.cycles; cd.sensor_width = 36; cd.clip_start = .002; cd.shift_x = cd.shift_y = 0; r.use_motion_blur = True; r.motion_blur_shutter = 1.; c_.motion_blur_position = "CENTER" if hasattr(c_, "motion_blur_position") else None
c_.samples = SPP; c_.use_denoising = True; c_.use_adaptive_sampling = True; c_.adaptive_threshold = .02; c_.max_bounces = 7; c_.sample_clamp_indirect = 8; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "16"; r.film_transparent = False; r.use_persistent_data = False
def shoot(p, t, f, fs, focus, roll=0., move=None):
    """p camera, t aim, f focal length on full frame, fs aperture, focus point; move = (vector) the camera travels while the shutter is open (panning along with the car)."""
    d = V(t) - V(p); m = d.to_track_quat("-Z", "Y").to_matrix(); m = m @ Matrix.Rotation(math.radians(roll), 3, "Z"); m = m.to_4x4(); m.translation = p; cd.lens = f; cd.dof.use_dof = True; cd.dof.aperture_fstop = fs; cd.dof.aperture_blades = 9; cd.dof.focus_object = None; cd.dof.focus_distance = max(.01, (V(focus) - V(p)).dot(d.normalized())); cam.animation_data_clear()
    if move: a, b = m.copy(), m.copy(); a.translation = V(p) - move / 2; b.translation = V(p) + move / 2; key(cam, a, b)
    else: cam.rotation_mode = "QUATERNION"; cam.matrix_world = m
def go(s, v): return (pose(s + v / 2, 0).translation - pose(s - v / 2, 0).translation)

exec(open(os.path.join(H, os.environ.get("SHOTFILE", "photo_shots.py"))).read())
for s in SHOTS:
    q = SHOT[s]; q = {**dict(res=(1600, 900), amb=.3, hdr="moonless_golf_1k", hs=.5, hr=0, vis=()), **q}
    for o in LIVE: bpy.data.objects.remove(o)
    LIVE.clear(); q["do"]()
    for o in sc.objects:
        if o.type == "LIGHT" and "e0" in o: o.data.energy = o["e0"] * q["amb"]
        if o.name.startswith("cam_"): o.hide_render = True
    env.image = bpy.data.images.load(os.path.join(HDR, q["hdr"] + ".hdr"), check_existing=True); bg.inputs[1].default_value = q["hs"]; mp.inputs["Rotation"].default_value = (0, 0, math.radians(q["hr"]))
    r.resolution_x, r.resolution_y = (int(k * SC) for k in q["res"]); sc.frame_set(1); r.filepath = os.path.join(OUT, s + ".exr"); bpy.ops.render.render(write_still=True); print("@done", s, flush=True)
