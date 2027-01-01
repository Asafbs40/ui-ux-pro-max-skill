"""Photoreal Cycles finals of the S-43 chassis (Blender 4.5 as a Python module, bpy).

    RES=1800x1125 EXP=-2.6 python render/blender_photo.py -- <outdir> hero,detail,low,top,rear 64

Imports out_v2/VEXAR_S43_v2.glb, assigns PBR materials by part name, curved cyclorama + 4 area lights,
Khronos PBR Neutral. Brand v2 colours: volt #E4FF00, signal blue #0088FF, silver #D1D5DB.
"""
import bpy, sys, math, mathutils, logging, os
logging.disable(logging.INFO)
GLB = os.environ.get("VEXAR_GLB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "out_v2", "VEXAR_S43_v2.glb")
OUT = sys.argv[sys.argv.index("--") + 1]; SHOTS = sys.argv[sys.argv.index("--") + 2].split(","); SPP = int(sys.argv[sys.argv.index("--") + 3])
RES = tuple(int(x) for x in os.environ.get("RES","1800x1125").split("x"))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB, loglevel=50)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type == "MESH" and (o.name.startswith("body_") or o.name.startswith("cu_in")):
        bpy.data.objects.remove(o, do_unlink=True)
root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
for o in sc.objects:
    if o.parent is None and o is not root: o.parent = root
root.scale = (0.001, 0.001, 0.001)
for o in sc.objects:
    if o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = False
        o.data.shade_auto_smooth(angle=math.radians(35)) if hasattr(o.data, "shade_auto_smooth") else None

def mat(name, base, metal=0.0, rough=0.5, coat=0.0, aniso=0.0, emit=None, estr=0.0, trans=0.0, ior=1.45, spec_tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Anisotropic"].default_value = aniso
    if trans: b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = ior
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m
def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)
M = dict(
    anod=mat("anodised_black", srgb("#141518"), 1.0, 0.38, aniso=0.4),
    alu=mat("brushed_alu", srgb("#c9ccd1"), 1.0, 0.22, aniso=0.7),
    alu_bright=mat("engraved_alu", srgb("#d9dce0"), 1.0, 0.3),
    ti=mat("ti_steel", srgb("#b4b7bb"), 1.0, 0.18),
    oxide=mat("black_oxide", srgb("#1a1b1d"), 1.0, 0.42),
    brass=mat("brass", srgb("#c9a44f"), 1.0, 0.25),
    gold=mat("enig_gold", srgb("#d6ab4a"), 1.0, 0.2),
    pa12=mat("pa12_black", srgb("#1c1d20"), 0.0, 0.62),
    pa12_satin=mat("pa12_satin", srgb("#17181a"), 0.0, 0.42, coat=0.15),
    mask=mat("solder_mask", srgb("#0d0e10"), 0.0, 0.35, coat=0.6),
    mask_blue=mat("xiao_pcb", srgb("#1c2a52"), 0.0, 0.35, coat=0.6),
    rubber=mat("tyre_rubber", srgb("#111112"), 0.0, 0.78),
    rim=mat("rim_white", srgb("#f1f2f2"), 0.0, 0.35, coat=0.4),            # owner 2026-12-28: white rally rims (painted aluminium)
    nylon=mat("servo_nylon", srgb("#e9eae8"), 0.0, 0.45),
    servo_pcb=mat("servo_pcb", srgb("#2d2c5e"), 0.0, 0.35, coat=0.6),
    pvc=mat("pvc_shrink", srgb("#141416"), 0.0, 0.48, coat=0.2),
    label=mat("silver_foil", srgb("#a9adb3"), 1.0, 0.3),
    volt=mat("volt_enamel", srgb("#E4FF00"), 0.0, 0.3, coat=0.5),
    blue_enamel=mat("blue_enamel", srgb("#0088FF"), 0.0, 0.3, coat=0.5),
    silver_enamel=mat("silver_enamel", srgb("#D1D5DB"), 0.6, 0.3, coat=0.5),
    blue_anod=mat("ti_blue_anod", srgb("#0a63c2"), 1.0, 0.28),
    accent=mat("blue_hard_anodise", srgb("#0077e6"), 1.0, 0.33),        # v4.0: the ONE accent on the chassis
    ceramic=mat("zirconia_black", srgb("#0c0c0d"), 0.0, 0.12, coat=1.0),
    chip=mat("ic_epoxy", srgb("#111214"), 0.0, 0.5),
    cap=mat("mlcc", srgb("#8a6d3b"), 0.0, 0.45),
    servo=mat("servo_case", srgb("#1d1f23"), 0.0, 0.5),
    motor=mat("motor_can", srgb("#9aa0a8"), 1.0, 0.3),
    silicone=mat("silicone", srgb("#3a3c40"), 0.0, 0.7),
    film=mat("polyimide", srgb("#a8651c"), 0.0, 0.3, coat=0.4),
    lens=mat("lens_glass", srgb("#0b0f18"), 0.0, 0.02, coat=1.0),
    led_w=mat("led_white", srgb("#ffffff"), 0.0, 0.2, emit=(1, 0.97, 0.92), estr=40),
    led_r=mat("led_red", srgb("#ff2020"), 0.0, 0.2, emit=(1, 0.05, 0.03), estr=40),
    shield=mat("rf_shield", srgb("#b0b5bc"), 1.0, 0.28),
    pom=mat("pom_white", srgb("#ece9e1"), 0.0, 0.4),
    oring=mat("nbr", srgb("#0b0b0c"), 0.0, 0.7),
    letters=mat("tyre_letters", srgb("#E4FF00"), 0.0, 0.55),
    copper=mat("copper", srgb("#c9773d"), 1.0, 0.3),
)
def pick(n):
    if n == "chassis_plate_al": return M["anod"]
    if n.startswith("plate_engrave"): return M["alu_bright"]
    if n == "cell_guard": return M["mask"]
    if n in ("xiao_pads", "motor_tabs"): return M["gold"]
    if n == "motor_driver": return M["mask"]         # wrapped in black kapton: one accent colour on the car
    if n in ("front_bridge", "motor_cage"): return M["accent"]
    if n in ("front_bridge_mark", "motor_cage_mark", "deck_badge_mark"): return M["silver_enamel"]
    if n == "deck_badge": return M["anod"]
    if n == "thermal_pad": return M["silicone"]
    if n in ("screws_ti", "kingpins", "stub_axle_L", "stub_axle_R", "rear_axle", "tie_rods", "thrust_ball", "springs_front", "flush_screws", "cage_screws", "pod_screws", "bridge_nuts"): return M["ti"]
    if n in ("magnets_front", "magnets_rear"): return M["ti"]
    if n in ("kingpin_bushes", "bridge_bushes", "worm"): return M["brass"]
    if n.startswith(("bearings", "hub_nuts")): return M["ti"]
    if n.startswith("tyre"): return M["rubber"]
    if n.startswith("letters"): return M["letters"]
    if n.startswith("rim"): return M["rim"]
    if n.startswith("cap_"): return M["blue_enamel"]      # owner 2026-12-28: signal blue wheel nuts
    if n == "cockpit_cover": return M["pa12_satin"]
    if n == "cockpit_cover_fill": return M["volt"]
    if n == "cockpit_cover_fill_blue": return M["blue_enamel"]
    if n == "cockpit_cover_fill_v": return M["silver_enamel"]
    if n == "connectors": return M["pvc"]            # plugs wrapped in black tape
    if n in ("battery",): return M["pvc"]
    if n == "battery_label": return M["label"]
    if n in ("tail_badge",): return M["ceramic"]
    if n == "tail_badge_mark": return M["alu_bright"]
    if n in ("xiao_parts", "battery_pcm", "camera"): return M["chip"]
    if n == "driver_cap": return M["cap"]
    if n == "xiao_stack": return M["mask_blue"]
    if n in ("xiao_shield", "xiao_usb"): return M["shield"]
    if n == "camera_lens": return M["lens"]
    if n == "leds_front": return M["led_w"]
    if n == "leds_rear": return M["led_r"]
    if n in ("servo", "servo_slider", "servo_gears"): return M["nylon"]
    if n == "servo_board": return M["servo_pcb"]
    if n in ("servo_metal", "driver_legs", "driver_pads"): return M["shield"]
    if n in ("servo_chips", "driver_parts"): return M["chip"]
    if n == "servo_pads": return M["silicone"]
    if n.startswith("spokepaint"): return M["pa12"]
    if n == "motor_8520": return M["motor"]
    if n == "motor_endbell": return M["chip"]
    if n == "pod_grommets": return M["silicone"]
    if n == "bump_orings": return M["oring"]
    if n == "worm_wheel": return M["pom"]
    if n == "antenna": return M["copper"]
    if n == "wire_camera_flex": return M["film"]
    if n.startswith("wire_"): return mat("w_" + n, srgb("#151515"), 0, 0.45)
    return M["pa12"]
for o in sc.objects:
    if o.type == "MESH":
        m = pick(o.name); o.data.materials.clear(); o.data.materials.append(m)

# studio: cyclorama + soft boxes
bpy.ops.mesh.primitive_plane_add(size=4, location=(0.03, 0, 0)); fl = bpy.context.object
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.subdivide(number_cuts=40); bpy.ops.object.mode_set(mode="OBJECT")
for v in fl.data.vertices:
    x = v.co.x
    if x > 0.35: v.co.z = (x - 0.35) ** 2 * 1.2
    if x < -0.25: v.co.z = (-0.25 - x) ** 2 * 1.2
    if abs(v.co.y) > 0.4: v.co.z += (abs(v.co.y) - 0.4) ** 2 * 1.2
fl.data.shade_smooth() if hasattr(fl.data, "shade_smooth") else None
for p in fl.data.polygons: p.use_smooth = True
fm = mat("floor", srgb("#2a2c30"), 0.0, 0.55, coat=0.25); fl.data.materials.append(fm)
def area(name, loc, size, energy, col=(1, 1, 1), shape="RECTANGLE", sy=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = col; l.shape = shape; l.size = size
    if sy: l.size_y = sy
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = mathutils.Vector((0.03, 0, 0.012)) - mathutils.Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
area("key", (-0.12, 0.18, 0.26), 0.25, 55, (1, 0.97, 0.93), sy=0.12)
area("fill", (-0.05, -0.30, 0.12), 0.35, 1.2, (0.9, 0.95, 1.0))
area("rim", (0.30, 0.05, 0.22), 0.22, 4, (0.85, 0.95, 1.0), sy=0.06)
area("top", (0.03, 0.0, 0.45), 0.4, 1.5)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.013, 0.015, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.sensor_width = 36; cam_d.dof.use_dof = True
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.film_transparent = False
try: sc.view_settings.view_transform = "Khronos PBR Neutral"
except Exception: sc.view_settings.view_transform = "AgX"
sc.view_settings.exposure = float(os.environ.get("EXP","-2.6"))
sc.render.image_settings.file_format = "PNG"
# chassis frame: x rear, y left, z up (mm). GLB->Blender: check by bounds: x -21..82, y +-22, z 0..34
SH = {  # name: (cam pos m, target m, focal, fstop)
    "hero":  ((-0.120, 0.135, 0.085), (0.032, 0.0, 0.012), 70, 16),
    "rear":  ((0.205, -0.120, 0.090), (0.035, 0.0, 0.012), 70, 16),
    "top":   ((0.031, 0.0, 0.330), (0.031, 0.0, 0.0), 85, 22),
    "low":   ((0.032, 0.190, 0.022), (0.030, 0.0, 0.013), 85, 16),
    "detail":((-0.045, 0.095, 0.080), (0.036, 0.003, 0.017), 100, 11),
}
SH.update({
    "front": ((-0.150, 0.075, 0.075), (0.016, 0.0, 0.010), 85, 16),
    "motor": ((0.135, -0.125, 0.100), (0.050, -0.006, 0.013), 85, 16),
    "side":  ((0.010, 0.190, 0.050), (0.034, 0.004, 0.011), 90, 16),
    "belly": ((0.031, 0.0, 0.330), (0.031, 0.0, 0.0), 85, 22),
})
for s in SHOTS:
    p, t, f, fs = SH[s]
    root.rotation_euler = (math.pi if s == "belly" else 0, 0, 0)      # belly: the car on its back
    root.location = (0, 0, 0.032 if s == "belly" else 0)
    cam.location = p; d = mathutils.Vector(t) - mathutils.Vector(p)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = f; cam_d.dof.aperture_fstop = fs * float(os.environ.get("FSTOP_X", "1")); cam_d.dof.focus_distance = d.length
    sc.view_settings.exposure = float(os.environ.get("EXP", "-2.6")) + dict(motor=-1.3, rear=-1.2).get(s, 0)       # the cage faces the key light
    sc.render.filepath = os.path.join(OUT, f"s43_photo_{s}.png")
    bpy.ops.render.render(write_still=True); print("@done", s, flush=True)
