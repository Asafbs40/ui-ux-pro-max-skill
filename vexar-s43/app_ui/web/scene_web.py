"""VEXAR Summit pictures for the public app: the league cars and VEXAR's own boards, no sponsor names (KNOWLEDGE.md).
    LIVERIES=<out dir of NEUTRAL=1 ../../cad/render/livery_set.py> WR1=<work dir> python scene_web.py -- <outdir> <shots> <samples>      same options as ../../deck_kit/scene_black_summit.py; the locked track files are read, never changed"""
import os, sys
D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "deck_kit")); P = os.path.join(D, "scene_black_summit.py"); t = open(P).read()
def swap(a, b):
    global t
    assert t.count(a) == 1, a; t = t.replace(a, b)
swap("_cfg = vads.load()", "_cfg = vads.load(); [s.update(name=n, ink=[245, 247, 250], accent=[228, 255, 0] if n == 'VEXAR' else [0, 136, 255]) or s.pop('tag', None) for s, n in zip(_cfg['sponsors'].values(), ['VEXAR', 'SUMMIT', 'VEXAR', 'VEXAR', 'SUMMIT', 'VEXAR', 'SUMMIT', 'VEXAR', 'VEXAR'])]")
exec(compile(t, P, "exec"), {"__name__": "__main__", "__file__": P})
