"""WR-1 on the real chassis, rendered in Blender (bpy):   python paint_wr1.py <work dir> <white|team|blue|signature> <shots> [samples] [scale]
Work dir: o.stl (outer frame, real metres), o.stl.npy (shell_wr1.classify groups), chassis.pkl, art/ (wr1_art.py). Built by wr1_prep.py.
Shots q3 and side use the two cameras solved from the owner's photo (ref/wr1_photo_cams.json)."""
import json, math, os, pickle, sys
import bpy, numpy as np
from mathutils import Matrix, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); wd, name, shots = sys.argv[1:4]; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 24; K = float(sys.argv[5]) if len(sys.argv) > 5 else 1
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.color_mode = "RGBA"
lin = lambda h: [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 255 / 12.92 for i in (1, 3, 5)]


def mat(n, c, r, m=0, coat=0):
    q = bpy.data.materials.new(n); q.use_nodes = True; b = q.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*(lin(c) if isinstance(c, str) else c), 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = m; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .08; return q


# body, roughness, metallic, coat, engraved lines, front/rear emblem, rim, wing-free accents
LOOK = dict(white=("#E9E9E7", .42, 0, 0, "#70747a", "#E9E9E7", "#c9ccd1"), team=("#08090B", .30, 0, .25, "#050607", "#E4FF00", "#8b9198"),
            blue=("#0088FF", .35, .10, .8, "#04345f", "#F2F4F6", "#F2F4F6"), signature=("#D1D5DB", .32, .55, .7, "#0C0E11", "#E4FF00", "#24272c"))[name]


def paint():
    q = mat("paint", *LOOK[:4])
    if name == "white": return q
    n, l = q.node_tree.nodes, q.node_tree.links; tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sp.inputs[0]); nr = n.new("ShaderNodeNewGeometry"); sn = n.new("ShaderNodeSeparateXYZ"); l.new(nr.outputs["True Normal"], sn.inputs[0])
    def m(op, a, b=0.0, c=None):
        k = n.new("ShaderNodeMath"); k.operation = op
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(v, (int, float)): k.inputs[i].default_value = v
            else: l.new(v, k.inputs[i])
        return k.outputs[0]
    P, N = sp.outputs, sn.outputs; col = n.new("ShaderNodeRGB"); col.outputs[0].default_value = (*lin(LOOK[0]), 1); cur = col.outputs[0]
    scoop = m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", P[0], -.36), m("LESS_THAN", P[0], .12)), m("MULTIPLY", m("LESS_THAN", m("ABSOLUTE", P[1]), .30), m("GREATER_THAN", P[2], .78))); scoop = m("MULTIPLY", scoop, 3.0)      # the whole bonnet scoop counts as "top"
    top = m("MULTIPLY", m("GREATER_THAN", m("ADD", N[2], scoop), .55), m("GREATER_THAN", P[2], .40)); side = m("MULTIPLY", m("GREATER_THAN", m("ABSOLUTE", N[1]), .42), m("SUBTRACT", 1.0, top)); rest = m("SUBTRACT", m("SUBTRACT", 1.0, top), side)
    cab = m("SUBTRACT", 1.0, m("MULTIPLY", m("GREATER_THAN", P[2], .885), m("GREATER_THAN", m("ABSOLUTE", P[1]), .715))); side, top = m("MULTIPLY", side, cab), m("MULTIPLY", top, cab)      # mirrors stay body colour
    if name == "signature":      # one clean cabin colour by position, so its edge never follows the surface normals
        z_ = m("MULTIPLY", m("GREATER_THAN", P[2], .885), m("MULTIPLY", m("GREATER_THAN", P[0], .20), m("LESS_THAN", P[0], 2.86)))
        k_ = n.new("ShaderNodeMix"); k_.data_type = "RGBA"; l.new(m("MULTIPLY", z_, cab), k_.inputs["Factor"]); l.new(cur, k_.inputs["A"]); cc = n.new("ShaderNodeRGB"); cc.outputs[0].default_value = (*lin("#0C0E11"), 1); l.new(cc.outputs[0], k_.inputs["B"]); cur = k_.outputs["Result"]
    masks = dict(R=m("MULTIPLY", side, m("LESS_THAN", P[1], 0.0)), L=m("MULTIPLY", side, m("GREATER_THAN", P[1], 0.0)), T=m("MULTIPLY", top, m("GREATER_THAN", P[2], .60)), F=m("MULTIPLY", rest, m("LESS_THAN", P[0], -.5)), B=m("MULTIPLY", rest, m("GREATER_THAN", P[0], 2.6)))
    for tag, (a, u0, u1, b, v0, v1) in dict(R=(0, -1.1, 3.5, 2, .1, 1.5), L=(0, -1.1, 3.5, 2, .1, 1.5), T=(0, -1.1, 3.5, 1, -1, 1), F=(1, 1, -1, 2, .1, 1.5), B=(1, -1, 1, 2, .1, 1.5)).items():
        cb = n.new("ShaderNodeCombineXYZ"); l.new(m("DIVIDE", m("SUBTRACT", P[a], u0), u1 - u0), cb.inputs[0]); l.new(m("DIVIDE", m("SUBTRACT", P[b], v0), v1 - v0), cb.inputs[1])
        im = n.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(wd, "art", f"{name}_{tag}.png")); im.extension = "CLIP"; l.new(cb.outputs[0], im.inputs[0])
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; l.new(m("MULTIPLY", masks[tag], im.outputs["Alpha"]), mx.inputs["Factor"]); l.new(cur, mx.inputs["A"]); l.new(im.outputs["Color"], mx.inputs["B"]); cur = mx.outputs["Result"]
    l.new(cur, n["Principled BSDF"].inputs["Base Color"]); return q


bpy.ops.wm.stl_import(filepath=os.path.join(wd, "o.stl")); o = bpy.context.selected_objects[0]; me = o.data; idx = np.load(os.path.join(wd, "o.stl.npy"))
for q in (paint(), mat("glass", "#17191c", .10, 0, .5), mat("lamp", "#b6b9bd", .22, 0, .6), mat("dark", "#2f3033", .6), mat("line", LOOK[4], .6), mat("emblem", LOOK[5], .35, 0, .4)): me.materials.append(q)
me.polygons.foreach_set("material_index", idx); me.polygons.foreach_set("use_smooth", [False] * len(idx)); mats = {}
for n, vv, ff, c in pickle.load(open(os.path.join(wd, "chassis.pkl"), "rb")):
    c = "#101113" if n.startswith("tyre") else LOOK[6] if n.startswith("rim") else c if isinstance(c, str) else "#444444"
    if n.startswith("letters"): c = "#E4FF00" if name == "team" else "#6d7075"
    if c not in mats: soft = n.startswith(("tyre", "letters", "cockpit")); mats[c] = mat(c, c, .65 if soft else .35, 0 if soft else .3)
    m = bpy.data.meshes.new(n); m.from_pydata(vv.tolist(), [], ff.tolist()); m.materials.append(mats[c]); sc.collection.objects.link(bpy.data.objects.new(n, m))
studio = any(s in ("hero", "tail") for s in shots.split(",")); sc.render.film_transparent = studio
bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.is_shadow_catcher = studio; bpy.context.object.data.materials.append(mat("floor", "#a5a7aa" if name in ("white", "blue") else "#9a9da2", .7))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.60, .62, .65, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .62


def area(at, to, s, e):
    d = bpy.data.lights.new("a", "AREA"); d.size = s; d.energy = e; q = bpy.data.objects.new("a", d); sc.collection.objects.link(q); q.location = at; q.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()


area((-3, -4, 4.5), (1, 0, .5), 2.2, 165); area((5, -4, 3), (1.5, 0, .6), 2, 80); area((1, 5, 4), (1, 0, .5), 3, 60); area((7, 2.5, 4), (2.8, 0, .7), 1.6, 80); area((1.2, -1, 6), (1.2, 0, 0), 4, 90)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 300; cam.sensor_width = 36
C = json.load(open(os.path.join(HERE, "..", "ref", "wr1_photo_cams.json")))
VIEW = dict(hero=((-5.6, -5.0, 1.75), (1.12, 0, .56), 31, (1600, 900)), tail=((8.2, -4.6, 2.2), (1.40, 0, .56), 27, (1600, 900)), front=((-9, 0, .75), (0, 0, .68), 13, (1000, 760)), back=((12, 0, .95), (0, 0, .68), 11, (1000, 760)),
            top=((1.27, -.001, 12), (1.27, 0, 0), 24, (1200, 600)), profile=((1.27, -14, .8), (1.27, 0, .68), 20, (1400, 520)), nose=((-6, -1.6, 1.5), (-.9, 0, .50), 11, (1200, 760)), boot=((8, -1.8, 3.2), (3.2, 0, .82), 11, (1200, 760)), wheel=((-1.2, -6, .9), (.02, -.8, .32), 8.5, (900, 760)))
for s in shots.split(","):
    cam.shift_x = cam.shift_y = 0
    if s in ("q3", "side"):
        p = np.array(C[s]["p"]); (W0, H0), k = dict(q3=((876, 374), 2), side=((353, 135), 4))[s]; cx, cy = C[s]["c"]; yaw, pit, rol = p[3:6]
        f = np.array([np.cos(yaw) * np.cos(pit), np.sin(yaw) * np.cos(pit), np.sin(pit)]); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); r, u = np.cos(rol) * r + np.sin(rol) * u, -np.sin(rol) * r + np.cos(rol) * u
        co.matrix_world = Matrix([[r[i], u[i], -f[i], p[i]] for i in range(3)] + [[0, 0, 0, 1]]); cam.lens = 36 * p[6] / W0; cam.shift_x = (W0 / 2 - cx) / W0; cam.shift_y = (cy - H0 / 2) / W0; rs = (W0 * k, H0 * k)
    else:
        at, to, fv, rs = VIEW[s]; co.location = at; co.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler() if s != "top" else (0, 0, 0); cam.angle = math.radians(fv)
    sc.render.resolution_x, sc.render.resolution_y = (int(q * K) for q in rs); sc.render.filepath = os.path.join(wd, f"{name}_{s}.png"); bpy.ops.render.render(write_still=True)
    if studio:      # shadow catcher over a plain studio gradient, no horizon line
        from PIL import Image
        a = Image.open(sc.render.filepath).convert("RGBA"); w, h = a.size; g = np.linspace(0, 1, h)[:, None, None]; c0, c1, c2 = (np.array(c, float) for c in ((176, 180, 186), (222, 225, 229), (188, 191, 196)))
        bg = np.where(g < .5, c0 + (c1 - c0) * g * 2, c1 + (c2 - c1) * (g - .5) * 2) * np.ones((1, w, 1)); bg = Image.fromarray(bg.astype("uint8")).convert("RGBA"); bg.alpha_composite(a); bg.convert("RGB").save(sc.render.filepath)
