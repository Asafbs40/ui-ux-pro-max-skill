"""WR-1 in a design studio, gloss pearl white, strip lights that run along the curves (Blender):
    python studio_wr1.py <work dir> <out prefix> <shots> [samples] [scale]        work dir from studio_prep.py; shots: hero side rear front top q3 intake wheel wheelr"""
import math, os, pickle, sys
import bpy, numpy as np
from mathutils import Vector as V
wd, out, shots = sys.argv[1:4]; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 32; K = float(sys.argv[5]) if len(sys.argv) > 5 else 1
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
if os.environ.get("LIVERY"): sc.view_settings.look = "None"; sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.exposure = -.25      # keeps brand colours true
lin = lambda h: [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 255 / 12.92 for i in (1, 3, 5)]


def mat(n, c, r, m=0, coat=0, emit=0):
    q = bpy.data.materials.new(n); q.use_nodes = True; b = q.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(c), 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = m
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .04
    if emit: b.inputs["Emission Color"].default_value = (*lin(c), 1); b.inputs["Emission Strength"].default_value = emit
    return q


LIV = os.environ.get("LIVERY")      # <livery_set.py out dir>/<name>: artwork instead of a plain colour
if LIV: import json; LV = json.load(open(LIV + ".json")); os.environ["LOOK"] = "black"
# body colour, roughness, metallic, rim: picked with  LOOK=blue|white|black  (pictures only: the printed part is plain)
LOOK = dict(allwhite=("#f1f2f2", .30, 0, ("#f1f2f2", .32, 0)), white=("#dddedd", .34, .30, ("#7b8087", .28, .9)), blue=("#0b5fd0", .30, .82, ("#f1f2f2", .32, 0)), black=("#0b0c0e", .20, .25, ("#f1f2f2", .32, 0)))[os.environ.get("LOOK", "blue")]
UNIT = 1      # scene units per shell unit (deck_kit/scene_black_summit.py reuses paint() on its small cars)


def paint():
    """pearl white; wing and mirrors dark, masked by position so the edge is clean"""
    q = mat("paint", *LOOK[:3], 1); n, l = q.node_tree.nodes, q.node_tree.links; p = n.new("ShaderNodeSeparateXYZ"); tc = n.new("ShaderNodeTexCoord"); sk = n.new("ShaderNodeVectorMath"); sk.operation = "SCALE"; sk.inputs["Scale"].default_value = 1 / UNIT; l.new(tc.outputs["Object"], sk.inputs[0]); l.new(sk.outputs[0], p.inputs[0])
    def m(op, a, b=0.0):
        k = n.new("ShaderNodeMath"); k.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): k.inputs[i].default_value = v
            else: l.new(v, k.inputs[i])
        return k.outputs[0]
    if LIV: b = n["Principled BSDF"]; b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = LV["fin"]
    x, y, z = p.outputs; ay = n.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"; l.new(y, ay.inputs[0]); ay = ay.outputs[0]
    r_ = m("POWER", m("MINIMUM", m("MAXIMUM", m("DIVIDE", m("SUBTRACT", x, .53), .275), .02), 1.0), .60); y_ = m("SUBTRACT", ay, .66)      # shell_wr1.mirror()
    q_ = m("ADD", m("POWER", m("ABSOLUTE", m("DIVIDE", y_, m("MULTIPLY", r_, .215))), 2.4), m("POWER", m("ABSOLUTE", m("DIVIDE", m("SUBTRACT", m("SUBTRACT", z, .945), m("MULTIPLY", y_, .06)), m("MULTIPLY", r_, .083))), 2.4))
    mir = m("MULTIPLY", m("MULTIPLY", m("LESS_THAN", q_, 1.16), m("GREATER_THAN", x, .55)), m("LESS_THAN", x, .812)); wing = m("MULTIPLY", m("GREATER_THAN", x, 2.95), m("MAXIMUM", m("GREATER_THAN", z, .965), m("MULTIPLY", m("GREATER_THAN", z, .905), m("GREATER_THAN", x, m("SUBTRACT", 3.330, m("ADD", m("MULTIPLY", .16, m("POWER", ay, 2.0)), m("MULTIPLY", .33, m("POWER", ay, 4.0))))))))      # ducktail, shell_wr1.tail()
    lip = m("MULTIPLY", m("LESS_THAN", x, -.40), m("LESS_THAN", z, .243)); k = m("MAXIMUM", m("MAXIMUM", mir, wing), lip)
    if LIV:
        def tex(f, uv, ext): i = n.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.abspath(LIV + f)); i.extension = ext; l.new(uv, i.inputs[0]); return i
        def mix(k_, a, b):
            q_ = n.new("ShaderNodeMix"); q_.data_type = "RGBA"; l.new(k_, q_.inputs["Factor"]); l.new(a, q_.inputs["A"])
            if isinstance(b, str): q_.inputs["B"].default_value = (*lin(b), 1)
            else: l.new(b, q_.inputs["B"])
            return q_.outputs["Result"]
        u = n.new("ShaderNodeUVMap"); u.uv_map = "liv"; cur = tex("_S.png", u.outputs[0], "EXTEND").outputs["Color"]
        for k_, c in ((wing, LV["wing"]), (mir, LV["mir"]), (lip, LV["lip"])): cur = mix(k_, cur, c)
        g_ = n.new("ShaderNodeNewGeometry"); e = n.new("ShaderNodeSeparateXYZ"); wo = n.new("ShaderNodeVectorTransform"); wo.vector_type, wo.convert_from, wo.convert_to = "NORMAL", "WORLD", "OBJECT"; l.new(g_.outputs["True Normal"], wo.inputs[0]); l.new(wo.outputs[0], e.inputs[0]); nx, _, nz = e.outputs
        for f_, a_, a0, aw, b_, b0, bw, k_ in (("_T.png", x, -1.1, 4.6, y, -1.0, 2.0, m("MULTIPLY", m("GREATER_THAN", z, .62), m("GREATER_THAN", nz, .3))), ("_F.png", y, -1.0, 2.0, z, 0.0, 1.4, m("MULTIPLY", m("LESS_THAN", x, -.6), m("LESS_THAN", nx, -.5))), ("_B.png", y, -1.0, 2.0, z, 0.0, 1.4, m("MULTIPLY", m("GREATER_THAN", x, 3.1), m("GREATER_THAN", nx, .5)))):
            c_ = n.new("ShaderNodeCombineXYZ"); l.new(m("DIVIDE", m("SUBTRACT", a_, a0), aw), c_.inputs[0]); l.new(m("DIVIDE", m("SUBTRACT", b_, b0), bw), c_.inputs[1]); t = tex(f_, c_.outputs[0], "CLIP"); cur = mix(m("MULTIPLY", t.outputs["Alpha"], k_), cur, t.outputs["Color"])
        l.new(cur, n["Principled BSDF"].inputs["Base Color"]); return q
    rise = m("MINIMUM", m("MAXIMUM", m("MULTIPLY", m("SUBTRACT", ay, .235), 1.6), 0.0), .245); bon = m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", x, m("ADD", rise, -.345)), m("LESS_THAN", x, .62)), m("MULTIPLY", m("LESS_THAN", ay, .672), m("MULTIPLY", m("GREATER_THAN", z, .78), m("LESS_THAN", z, .935))))      # dark rear bonnet panel with the scoop
    rv = m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", x, 1.0), m("LESS_THAN", x, 1.485)), m("MULTIPLY", m("LESS_THAN", ay, .205), m("GREATER_THAN", z, 1.20))); k = m("MAXIMUM", k, m("MAXIMUM", bon, rv))
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; l.new(k, mx.inputs["Factor"]); mx.inputs["A"].default_value = (*lin(LOOK[0]), 1); mx.inputs["B"].default_value = (*lin("#121316" if LOOK[0] == "#0b0c0e" else LOOK[0] if os.environ.get("LOOK") == "allwhite" else "#17191c"), 1); l.new(mx.outputs["Result"], n["Principled BSDF"].inputs["Base Color"]); return q


d = np.load(os.path.join(wd, "shell.npz")); me = bpy.data.meshes.new("shell"); me.from_pydata(d["v"].tolist(), [], d["f"].tolist())
for q in (paint(), mat("glass", "#0b0d0f", .04, 0, 1), mat("lens", "#3a3e43", .10, .2, 1), mat("dark", "#0d0e10", .55), mat("line", "#222427", .5), mat("emblem", LV["em"] if LIV else "#33373c", .30), mat("carbon", LV["trim"] if LIV else "#141618", .28, .1, 1), mat("sig", "#f4f6f8", .3)): me.materials.append(q)
me.polygons.foreach_set("material_index", d["g"]); me.polygons.foreach_set("use_smooth", [True] * len(d["f"])); LIV and me.uv_layers.new(name="liv").data.foreach_set("uv", np.load(os.path.join(os.path.dirname(LIV), "uv.npy")).ravel()); me.normals_split_custom_set(d["n"].reshape(-1, 3).tolist()); sc.collection.objects.link(bpy.data.objects.new("shell", me)); mats = {}
for n, vv, ff, c in pickle.load(open(os.path.join(wd, "chassis.pkl"), "rb")):
    if n.startswith(("mag_", "magnet")): continue
    key = "led_f" if n == "leds_front" else "led_r" if n == "leds_rear" else "tyre" if n.startswith("tyre") else "rim" if n.startswith("rim") else "letters" if n.startswith("letters") else "nut" if LIV and n.startswith("cap_") else c if isinstance(c, str) else "#444444"
    if key not in mats: mats[key] = mat(key, *dict(tyre=("#0f1012", .72), rim=(LV["rim"], .30, .1) if LIV else LOOK[3], nut=(LV["nut"] if LIV else "#0088FF", .3, .3), letters=("#54575b", .7), led_f=("#ffffff", .4, 0, 0, 60), led_r=("#ff1a22", .4, 0, 0, 40)).get(key, (key if key[0] == "#" else "#444444", .5)))
    m = bpy.data.meshes.new(n); m.from_pydata(vv.tolist(), [], ff.tolist()); m.materials.append(mats[key]); sc.collection.objects.link(bpy.data.objects.new(n, m))
# room: dark concrete floor, grey walls, strip lights
fl = mat("floor", "#c3c7cc" if LIV else "#6b6d70", .30); bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.5 / 24.40)); bpy.context.object.data.materials.append(fl)
nt = fl.node_tree; no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.3; no.inputs["Detail"].default_value = 9; r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = .22; r.inputs["To Max"].default_value = .50; nt.links.new(no.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes["Principled BSDF"].inputs["Roughness"])
wl = mat("wall", "#e2e5e9" if LIV else "#a9acb0", .8)
for at, rot in (((1, 11, 5), (math.pi / 2, 0, 0)), ((13, 0, 5), (0, math.pi / 2, 0)), ((-14, 0, 5), (0, math.pi / 2, 0))): bpy.ops.mesh.primitive_plane_add(size=30, location=at, rotation=rot); bpy.context.object.data.materials.append(wl)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .32, .35, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.05


def strip(at, to, sx, sy, e, spin=0):
    q = bpy.data.lights.new("s", "AREA"); q.shape = "RECTANGLE"; q.size, q.size_y = sx, sy; q.energy = e; o = bpy.data.objects.new("s", q); sc.collection.objects.link(o); o.location = at
    o.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler(); o.rotation_euler.rotate_axis("Z", spin)


strip((1.0, -.9, 5.2), (1.0, -.9, 0), 6.0, .35, 190); strip((1.0, .9, 5.2), (1.0, .9, 0), 6.0, .35, 190)            # two long strips over the car
strip((1.2, -6.5, 3.6), (1.2, 0, .6), 7.0, .5, 150); strip((-6.0, -1.5, 3.4), (-.6, 0, .6), 4.0, .5, 85); strip((7.5, -2.5, 3.2), (2.6, 0, .7), 4.0, .5, 85); strip((1.2, 6.0, 3.6), (1.2, 0, .8), 6.0, .5, 110)
for a in (-3.0, 1.0, 5.0):                    # light lines on the back wall
    bpy.ops.mesh.primitive_plane_add(size=1, location=(a, 10.9, 4.1), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.scale = (3.4, .06, 1); o.data.materials.append(mat("tube", "#ffffff", .5, emit=9))
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_width = 36
VIEW = dict(plan=((1.24, 0, 16), (1.24, .0001, 0), 24, (1700, 860)), hero=((-4.7, -4.9, 1.75), (1.10, 0, .58), 34, (1600, 900)), q3=((-3.9, -5.6, 2.3), (1.15, 0, .55), 34, (1600, 900)), side=((1.27, -12, 1.0), (1.27, 0, .66), 22, (1600, 640)), rear=((7.4, -4.6, 1.9), (1.45, 0, .58), 29, (1600, 900)),
            front=((-8.5, -.6, 1.2), (0, 0, .62), 14.5, (1200, 800)), top=((-3.6, -.9, 4.4), (.25, 0, .8), 20, (1400, 900)), wheel=((-3.3, -2.9, .95), (.35, -.8, .52), 44, (1500, 900)), wheelr=((5.4, -3.3, 1.05), (2.30, -.8, .54), 44, (1500, 900)), intake=((-.6, -4.6, 1.35), (1.95, -.8, .56), 17, (1200, 900)))
# eight-view sheet (sheet8.py): same distance and lens for the four elevations; walls and floor that stand between car and camera are hidden
VIEW.update(s_front=((-9.6, 0, 1.0), (0, 0, .60), 17.5, (1200, 800)), s_rear=((12.1, 0, 1.0), (2.5, 0, .60), 17.5, (1200, 800)), s_left=((1.24, -10.4, 1.0), (1.24, 0, .60), 26, (1200, 800)), s_right=((1.24, 10.4, 1.0), (1.24, 0, .60), 26, (1200, 800)),
            s_q=((-5.6, -5.9, 2.5), (1.15, 0, .50), 30, (1200, 800)), s_qr=((8.1, 5.9, 2.5), (1.35, 0, .50), 30, (1200, 800)), s_top=((1.24, 0, 12), (1.24, .0001, 0), 23, (1200, 800)), s_fend=((-1.6, -4.4, 2.6), (.25, -.7, .66), 17, (1200, 800)), s_nose=((-4.2, -2.6, 2.1), (-.35, 0, .62), 19, (1200, 800)), s_bon=((-2.6, -.5, 3.9), (.0, 0, .86), 17, (1200, 800)), s_under=((1.24, 0, -12), (1.24, .0001, 0), 23, (1200, 800)))
planes = {o.location.y > 10 and o.location.z == 5 and "yp" or "": o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Plane")}
if any(s.startswith("s_") for s in shots.split(",")):
    bpy.ops.mesh.primitive_plane_add(size=30, location=(1, -11, 5), rotation=(math.pi / 2, 0, 0)); yn = bpy.context.object; yn.data.materials.append(wl); flo = next(o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0] == fl)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("tube"): o.hide_render = True
    under = [(1.2, y, -5) for y in (-2.2, 2.2)]
    if "s_under" in shots:
        for q in under: strip(q, (1.2, 0, 0), 6.0, .8, 130)
for s in shots.split(","):
    if s.startswith("s_"): planes["yp"].hide_render = s in ("s_right", "s_qr"); yn.hide_render = s in ("s_left", "s_q", "s_fend", "s_nose"); flo.hide_render = s == "s_under"
    at, to, fv, rs = VIEW[s]; co.location = at; co.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(fv)
    sc.render.resolution_x, sc.render.resolution_y = (int(q * K) for q in rs); sc.render.image_settings.file_format = "PNG"; sc.render.filepath = f"{out}_{s}.png"; bpy.ops.render.render(write_still=True)
