"""Production files for car no. 1: one STL (prints) or STEP (metal) per part, the DXFs of the flat parts, and a check of every file.
Run from cad/: <venv python> export_car1.py <out dir>   (the shell STL is copied as it is: it is built by shell_wr1.py only)"""
import json, os, shutil, sys, tempfile
import cadquery as cq, trimesh, ezdxf
import s43v2 as m
OUT = sys.argv[1]; [os.makedirs(f"{OUT}/{d}", exist_ok=True) for d in ("print_PA12", "print_resin", "print_TPU", "cnc_6061", "flat")]
B = {n: w for n, w, _, _ in m.build(with_body=False)}; rows = []; bad = []

def stl(name, d, wp, q, up=None):
    p = f"{OUT}/{d}/{name}__x{q}.stl"
    if up: wp = wp.rotate((0, 0, 0), *up)
    f = tempfile.mktemp(".stl"); cq.exporters.export(wp, f, tolerance=0.01, angularTolerance=0.12)
    g = trimesh.load(f); g.merge_vertices(digits_vertex=4); g.update_faces(g.nondegenerate_faces()); g.remove_unreferenced_vertices()
    g.apply_translation(-g.bounds[0]); g.export(p); g = trimesh.load(p); os.remove(f)
    n = len(g.split(only_watertight=False)); ok = bool(g.is_watertight and n == 1); rows.append(dict(file=os.path.relpath(p, OUT), qty=q, mm=[round(float(x), 2) for x in g.extents], cm3=round(float(g.volume) / 1000, 3), one_closed_body=ok))
    if not ok: bad.append((name, g.is_watertight, n))
    print("ok  " if ok else "FAIL", rows[-1])

def step(name, wp, q):
    p = f"{OUT}/cnc_6061/{name}__x{q}.step"; cq.exporters.export(wp, p); r = cq.importers.importStep(p); bb = r.val().BoundingBox()
    ok = r.solids().size() == 1 and all(s.isValid() for s in r.solids().vals()); rows.append(dict(file=os.path.relpath(p, OUT), qty=q, mm=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)], cm3=round(sum(s.Volume() for s in r.solids().vals()) / 1000, 3), one_closed_body=ok))
    if not ok: bad.append((name, r.solids().size()))
    print("ok  " if ok else "FAIL", rows[-1])

def dxf(name, wp, z, q):
    p = f"{OUT}/flat/{name}__x{q}.dxf"; s = wp.section(z) if False else cq.Workplane("XY", origin=(0, 0, z)).add(wp.val()).section()
    cq.exporters.exportDXF(s, p); d = ezdxf.readfile(p); d.header["$INSUNITS"] = 4; d.saveas(p); rows.append(dict(file=os.path.relpath(p, OUT), qty=q, entities=len(d.modelspace()))); print("ok  ", rows[-1])

for n in ("cockpit_module", "pod_housing", "crash_box", "servo_clamp", "harness_lid", "cockpit_cover", "rack_bar"): stl(n, "print_PA12", B[n], 1)
stl("skid_button", "print_PA12", cq.Workplane(obj=B["skid_buttons"].solids().vals()[0]), 6)
for n in ("knuckle_L", "knuckle_R"): stl(n, "print_PA12", B[n], 1)
for n in ("front_bridge", "motor_cage"): stl(n + "_FITCHECK", "print_PA12", B[n], 1)
for n in ("rim_front_L", "rim_front_R", "rim_rear_L", "rim_rear_R"): stl(n, "print_resin", B[n], 1)
for n in ("tyre_front_L", "tyre_front_R", "tyre_rear_L", "tyre_rear_R"): stl(n, "print_TPU", B[n], 1)
# plate: the two kingpin holes as they are made, Ø0.98 at the 4 deg caster (the car model shows the vertical envelope)
pl = B["chassis_plate_al"]
for s in (1, -1):
    pl = pl.union(m.cyl_z(1.5, m.PCB_Z0, m.PCB_Z1, 0.0, s * m.KP_Y)).cut(m.caster(m.cyl_z(0.98, m.PCB_Z0 - 2, m.PCB_Z1 + 2, 0.0, s * m.KP_Y), s))
step("chassis_plate", pl, 1); step("front_bridge", B["front_bridge"], 1); step("motor_cage", B["motor_cage"], 1)
dxf("chassis_plate", pl, m.PCB_Z1 - 0.3, 1); dxf("cell_guard_G10_0.25", B["cell_guard"], m.PCB_Z1 + 0.12, 1)
g = trimesh.load("ref/WR1.stl"); shutil.copy("ref/WR1.stl", f"{OUT}/print_PA12/shell_WR1__x1.stl")
rows.append(dict(file="print_PA12/shell_WR1__x1.stl", qty=1, mm=[round(float(x), 2) for x in g.extents], cm3=round(float(g.volume) / 1000, 3), one_closed_body=bool(g.is_watertight))); print(rows[-1])
json.dump(rows, open(f"{OUT}/files.json", "w"), indent=1); print("FAILED:" if bad else "all files pass", bad); sys.exit(bool(bad))
