"""VEXAR Summit pictures that may appear in a public app: our neutral car (neutral_car.py) and VEXAR's own boards, no shell under the legal hold, no sponsor names.
    CAR=<car.pkl> WR1=x python scene_web.py -- <outdir> <shots> <samples>      same options as ../../deck_kit/scene_black_summit.py; the locked track files are read, never changed"""
import os, sys
D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "deck_kit")); P = os.path.join(D, "scene_black_summit.py"); t = open(P).read()
def swap(a, b):
    global t
    assert t.count(a) == 1, a; t = t.replace(a, b)
swap('import re\n', "dress = NEUTRAL\nimport re\n"); swap("_cfg = vads.load()", "_cfg = vads.load(); [s.update(name=n, ink=[245, 247, 250], accent=[228, 255, 0] if n == 'VEXAR' else [0, 136, 255]) or s.pop('tag', None) for s, n in zip(_cfg['sponsors'].values(), ['VEXAR', 'SUMMIT', 'VEXAR', 'VEXAR', 'SUMMIT', 'VEXAR', 'SUMMIT', 'VEXAR', 'VEXAR'])]")
NEUTRAL = r'''
def dress():
    import pickle
    for o in list(car.objects): car.objects.unlink(o)
    q = lambda n, c, r, m=0, coat=0, e=None, s=0: mat("nc_" + n, srgb(c), m, r, coat=coat, emit=srgb(e) if e else None, estr=s)
    M = dict(paint=q("paint", "#0b0c0e", .18, .25, 1), glass=q("glass", "#030405", .04, 0, 1), dark=q("dark", "#0c0d0f", .5), tyre=q("tyre", "#0f1012", .72), rim=q("rim", "#cfd3d8", .28, .5), accent=q("accent", "#E4FF00", .35), head=q("head", "#e9eef5", .2, 0, 1, "#eaf2ff", 3.2), tail=q("tail", "#6a0202", .2, 0, 1, "#ff0600", 2.2))
    for k, v, f, n in pickle.load(open(os.environ["CAR"], "rb")):
        me = bpy.data.meshes.new(k); me.from_pydata((v / 1000).tolist(), [], f.tolist()); me.materials.append(M[k]); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.normals_split_custom_set_from_vertices(n.tolist()); car.objects.link(bpy.data.objects.new(k, me))


dress()
'''
exec(compile(t, P, "exec"), {"__name__": "__main__", "__file__": P, "NEUTRAL": NEUTRAL})
