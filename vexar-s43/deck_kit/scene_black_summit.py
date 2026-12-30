"""VEXAR Summit with the livery set 2026 on the cars, a different car at every place, and the sponsors' logos on the boards. track/summit/scene.py is read, never changed.
    WR1=<work dir of cad/render/studio_prep.py> python scene_black_summit.py -- <outdir> <shots> <samples>
    ADS=1 what viewers see (logos)   ADS=0 the real boards, plain matt grey      RES, EXP as in the scene      CAMRES=1920x1080 size of the C shots
    LIVERIES=<out dir of cad/render/livery_set.py>      the eight cars; without it every car is plain gloss black
    HEAT=start six cars on the start row (shots wide, gridlow, gate)   HEAT=race (default) cars out on the lap
Shot measure writes visibility.json: what share of each camera's frame each board fills (ray casting in the model, not a real broadcast)."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); V_ = os.path.dirname(H); P = os.path.join(V_, "track", "summit", "scene.py"); t = open(P).read(); src = open(os.path.join(H, "scene_black.py")).read(); sys.path.insert(0, os.path.join(V_, "broadcast"))
def swap(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:80]); t = t.replace(a, b)


# ---- the black shell: same code as for the old track
i = src.index("DRESS = r'''") + len("DRESS = r'''"); dress = src[i:src.index("\ndef place('''", i)]
import re
W = re.search(r"^WB_REAL, WB = ([\d.]+), ([\d.]+)$", open(os.path.join(V_, "cad", "shell_wr1.py")).read(), re.M)
# ---- the livery set: paint() of the studio, one collection per car, given out in turn
if os.environ.get("LIVERIES"):
    st = open(os.path.join(V_, "cad", "render", "studio_wr1.py")).read(); cutst = lambda a, b: st[st.index(a):st.index(b, st.index(a))]
    dress = "\nimport json\n_STUDIO = " + repr(cutst("lin = lambda h", "\n\ndef mat(") + "\n" + cutst("def mat(", "\n\nLIV = ") + "\n" + cutst("def paint():", "\n\nd = np.load(")) + r'''
def liveries():
    """[(collection, race number)] of the eight cars."""
    import pickle; from glob import glob
    wd, ld = os.environ["WR1"], os.environ["LIVERIES"]; K = SHELL_MM / 1000; d = np.load(os.path.join(wd, "shell.npz")); f = d["f"]; uv = np.load(os.path.join(ld, "uv.npy")).ravel(); parts = [q for q in pickle.load(open(os.path.join(wd, "chassis.pkl"), "rb")) if not q[0].startswith(("mag_", "magnet"))]; out = []
    P = {}; shared = {}; em = lambda n, c, s: mat("wr_" + n, srgb(c), 0, .4, emit=srgb(c), estr=s)
    lamp = dict(leds_front=em("led_f", "#ffffff", 9), leds_rear=em("led_r", "#ff1a22", 7)); dark, glass, sig = mat("wr_dark", srgb("#0d0e10"), 0, .55), mat("wr_glass", srgb("#0b0d0f"), 0, .04, coat=1), mat("wr_sig", srgb("#f4f6f8"), 0, .3)
    for n, vv, ff, c in parts: m = bpy.data.meshes.new(n); m.from_pydata((vv * K).tolist(), [], ff.tolist()); P[n] = m
    for js in sorted(glob(os.path.join(ld, "0*.json"))):
        nm = os.path.basename(js)[:-5]; LV = json.load(open(js)); ns = dict(bpy=bpy, os=os, math=math, np=np, LIV=js[:-5], LV=LV, LOOK=("#ffffff", .3, 0), UNIT=K); exec(_STUDIO, ns); c0 = bpy.data.collections.new("car_" + nm); pre = nm + "_"
        me = bpy.data.meshes.new("shell"); me.from_pydata((d["v"] * K).tolist(), [], f.tolist()); trim, emb, rim, nut = (mat(pre + k, srgb(LV[q]), 0, r) for k, q, r in (("trim", "trim", .28), ("em", "em", .25), ("rim", "rim", .30), ("nut", "nut", .3)))
        for m in (ns["paint"](), glass, dark, dark, dark, emb, trim, sig): me.materials.append(m)
        me.polygons.foreach_set("material_index", d["g"]); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.uv_layers.new(name="liv").data.foreach_set("uv", uv); me.normals_split_custom_set(d["n"].reshape(-1, 3).tolist()); c0.objects.link(bpy.data.objects.new("shell", me))
        for n, vv, ff, c in parts:
            own = rim if n.startswith("rim") else nut if n.startswith("cap_") else None; k = "tyre" if n.startswith("tyre") else "letters" if n.startswith("letters") else c if isinstance(c, str) and c[0] == "#" else "#444444"
            if own is None and n not in lamp and k not in shared: q, r = dict(tyre=("#0f1012", .72), letters=("#54575b", .7)).get(k, (k, .5)); shared[k] = mat("wr_" + k, srgb(q), 0, r)
            m = P[n].copy() if own else P[n]
            if own or not m.materials: m.materials.append(own or lamp.get(n) or shared[k])
            c0.objects.link(bpy.data.objects.new(n, m))
        out.append((c0, LV["n"]))
    return out
FLEET = liveries(); NEXT = [int(os.environ.get("FIRST", "0"))]
for _o in list(car.objects): car.objects.unlink(_o)
for _o in FLEET[int(os.environ.get("HERO", "0"))][0].objects: car.objects.link(_o)      # pictures of one car by itself
_place, _one = place, car
def place(*a, **k):
    global car
    car = FLEET[NEXT[0] % len(FLEET)][0]; NEXT[0] += 1; _place(*a, **k); car = _one
'''
a = "import dressing as DR, street as ST\n"; swap(a, a + "import json\n" + dress.replace("SHELL_MM", str(float(W[2]) / float(W[1]))) + "\n")
# ---- boards: the sponsor's logo in the video, plain matt grey in the hangar
swap("""dr.text((W_ / 2, H_ / 2), ad["id"][:2] + " " + ad["id"][2:], font=ST.font(fs), fill=(228, 255, 0), anchor="mm"); SIGN[ad["id"]] = ST.tex(globals(), "ad_" + ad["id"], im, im, .55)""", "SIGN[ad['id']] = sponsor(ad, w, h)")
a = "SIGN = {}\n"; swap(a, a + r'''import vads
_cfg = vads.load(os.path.join(os.path.dirname(vads.__file__), "ads_summit1.json")); _slot = {q["id"]: q for q in _cfg["slots"]}
def sponsor(ad, w, h):
    if os.environ.get("ADS", "1") != "1": return mat("board_blank", srgb("#3a3d42"), 0, .85)
    im = Image.fromarray(vads.panel(_cfg["sponsors"][_slot[ad["id"]]["sponsor"]], w, h)); return ST.tex(globals(), "ad_" + ad["id"], im, im, .55)
''')
# ---- six cars a heat (rules 0.4): the start shots show places 2-7 and nobody else on the track; every other shot is a race under way, with an empty start row
swap("for y in T.ROW: place(rowi, y - T.START_Y)\nfor x, e in (", "for y in (list(T.ROW)[1:-1] if START else []): place(rowi, y - T.START_Y)\nfor x, e in () if START else (")
swap("SIGN = {}\n", "START = os.environ.get('HEAT', 'race') == 'start'\nSIGN = {}\n")
# ---- more pictures
swap("from bpy_extras.object_utils import world_to_camera_view as w2c\n", r'''from bpy_extras.object_utils import world_to_camera_view as w2c
def by(s, a, e, z, a2, e2, z2, f, fs=None):      # camera beside the lap: a mm ahead, e mm to the left, z mm up
    return lambda: look(rel(s, a, e, z), rel(s, a2, e2, z2), f=f, fstop=fs)
def pov(s): return lambda: (look(rel(s - 26, 0, 0, 24.8), rel(s - 26, 1000, 0, 24.8 - 105), f=17), setattr(cd, "shift_y", .125))
EXTRA = dict(car=(37520, 10), low=(9550, -20), rally=(35200, 25), fly=(32000, -30), pa=(16700, None), pb=(24500, None), pc=(9700, None), pd=(36250, None))
LEAD = dict(car=0, fly=7, low=6, rally=1, pa=3, pb=0, pc=5, pd=2)      # the livery of the car in front of the camera
for s_ in SHOTS:
    if 'FLEET' in globals(): NEXT[0] = LEAD.get(s_, 0)
    if s_ in EXTRA and EXTRA[s_][1] is not None: place(at_s(EXTRA[s_][0]), EXTRA[s_][1])
    if s_ in ("pa", "pb", "pc", "pd"):
        for d_, e_ in ((300, -44), (560, 38)): place(at_s(EXTRA[s_][0] + d_), e_)
VIEW.update(wide=lambda: look((3.0, -3.75, 2.45), (3.0, 1.02, -.16), f=27), car=by(37520, 190, -70, 48, -40, 12, 24, 34, 11), low=by(9550, 200, -80, 24, -20, -18, 15, 46, 11), rally=by(35200, 230, -70, 52, -30, 22, 15, 40, 11), fly=by(32000, 125, 150, 52, -30, -22, 30, 26, 11),
            gridlow=lambda: look((1.62, .10, .13), (.95, .40, .06), f=26), pa=pov(16700), pb=pov(24500), pc=pov(9700), pd=pov(36250), gate=lambda: look((1.95, .02, .27), (1.09, .38, .13), f=34), mount=lambda: look((3.35, -.75, .80), (3.05, 1.12, .33), f=34))
def measure(nx=240, ny=135):
    for o in sc.objects:
        if o.name.startswith(("rail", "cam_", "ray", "led", "clear")): o.hide_viewport = True
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for cid, x, y, z, t_, fov, _ in T.CAMS:
        p_ = V((x, y, z)) / 1000; c1 = cid == "C1"; f_ = V((0, 0, -1)) if c1 else (V(t_) / 1000 - p_).normalized(); r_ = V((1, 0, 0)) if c1 else f_.cross(V((0, 0, 1))); r_.normalize(); u_ = V((0, 1, 0)) if c1 else r_.cross(f_); tx = math.tan(math.radians(fov / 2)); ty = tx * .5625; ys = {}
        for j in range(ny):
            for i in range(nx):
                ok, _l, _n, _i, o, _m = sc.ray_cast(dg, p_, f_ + r_ * (tx * (2 * (i + .5) / nx - 1)) + u_ * (ty * (1 - 2 * (j + .5) / ny)))
                if ok and o.name.startswith("sign_"): ys.setdefault(o.name[5:].split(".")[0], {}).setdefault(i, []).append(j)
        out[cid] = {k: dict(frame_pct=round(100 * sum(map(len, q.values())) / nx / ny, 2), px_high_1080=round(1080 / ny * float(np.percentile([len(v) for v in q.values()], 80)))) for k, q in ys.items()}; print("@", cid, out[cid], flush=True)
    json.dump(out, open(os.path.join(OUT, "visibility.json"), "w"), indent=1)
    for o in sc.objects: o.hide_viewport = False
if "measure" in SHOTS: SHOTS.remove("measure"); measure()
def dump():
    """Every object of the scene as plain triangles in mm, for the interactive 3D document (../view3d/build_track.py)."""
    import pickle
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
    def col(m):
        if m is None: return ("none", (.5, .5, .5), 0, .6)
        b = next((n for n in (m.node_tree.nodes if m.use_nodes else []) if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            e = next((n for n in m.node_tree.nodes if n.type == "EMISSION"), None); return (m.name, tuple(e.inputs[0].default_value)[:3] if e else (.5, .5, .5), float(e.inputs[1].default_value) if e else 0, .6)
        bc = b.inputs["Base Color"]; c = tuple(bc.default_value)[:3]
        if bc.is_linked: c = tuple(m.diffuse_color)[:3] + ("tex",)
        em = b.inputs["Emission Strength"]; return (m.name, c, 0 if em.is_linked else float(em.default_value), float(b.inputs["Roughness"].default_value), tuple(b.inputs["Emission Color"].default_value)[:3], float(b.inputs["Alpha"].default_value))
    for ins in dg.object_instances:
        o = ins.object
        if o.type not in ("MESH", "CURVE", "FONT") or o.hide_render: continue
        me = o.to_mesh(); me.calc_loop_triangles(); n = len(me.loop_triangles)
        if n:
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); f = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", f); mi = np.empty(n, np.int32); me.loop_triangles.foreach_get("material_index", mi)
            M = np.array(ins.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; out.append((o.name, (v * 1000).astype(np.float32), f.reshape(-1, 3), mi, [col(q.material) for q in o.material_slots]))
        o.to_mesh_clear()
    pickle.dump(out, open(os.path.join(OUT, "scene.pkl"), "wb")); print("@dump", len(out), sum(len(q[2]) for q in out), flush=True)
if "dump" in SHOTS: SHOTS.remove("dump"); dump()
''')
swap("    if s[0] == \"C\":\n", "    cd.shift_y = 0\n    if s[0] == \"C\":\n")
if "CAMRES" in os.environ: swap("(960, 540) if s[0] == \"C\"", "(%s) if s[0] == \"C\"" % os.environ["CAMRES"].replace("x", ", "))
swap("o.hide_render = s != \"map\"", "o.hide_render = True")      # no drawn camera cones: these are pictures, not plans
exec(compile(t, P, "exec"), {"__name__": "__main__", "__file__": P})
