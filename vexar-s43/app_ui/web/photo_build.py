"""Step 1 of the app photographs: build the locked Summit scene once with the eight neutral cars and keep it as a .blend, so that photo.py can light and shoot it.
    LIVERIES=<out dir of NEUTRAL=1 ../../cad/render/livery_set.py> WR1=<work dir of studio_prep.py> python photo_build.py <out.blend> <work dir>
The track files are read, never changed. Building also runs the scene's own test that nothing stands in the space a car needs."""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); BL, WD = map(os.path.abspath, sys.argv[1:3]); os.makedirs(WD, exist_ok=True)
import bpy
P = os.path.join(H, "scene_web.py"); t = open(P).read(); a = 'exec(compile(t, P, "exec"), '; assert t.count(a) == 1
t = t.replace(a, "t = t.replace('nx=240, ny=135', 'nx=2, ny=2'); " + a)      # shot "measure" ends the scene without a picture; its count of board pixels is not needed here
sys.argv = [P, "--", WD, "measure", "8"]; exec(compile(t, P, "exec"), {"__name__": "__main__", "__file__": P})
for o in [o for o in bpy.data.objects if o.name.startswith("car_i")]: bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.name.startswith(("ray", "cam_"))]: bpy.data.objects.remove(o)
cars = sorted(c.name for c in bpy.data.collections if c.name.startswith("car_0"))
for n in cars: bpy.data.collections[n].use_fake_user = True
assert len(cars) == 8, cars
bpy.context.scene["cars"] = json.dumps(cars); bpy.ops.wm.save_as_mainfile(filepath=BL, compress=False); print("@blend", BL, os.path.getsize(BL) >> 20, "MB", cars, flush=True)
