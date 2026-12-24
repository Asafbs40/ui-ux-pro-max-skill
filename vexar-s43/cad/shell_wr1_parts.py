"""Chassis tessellation the WR-1 shell is hollowed around:   python shell_wr1_parts.py out.pkl <steer deg>
Order: q0.pkl 0, q1.pkl 25, q2.pkl -25, then  python shell_wr1.py .18 q0.pkl q1.pkl q2.pkl  -> ref/WR1.stl, then  python shell_check.py ref/WR1.stl"""
import pickle, sys
import numpy as np
import s43v2 as m

if __name__ == "__main__":
    out = {}
    for st in map(float, sys.argv[2].split(",")):
        for n, wp, c, d in m.build(with_body=False, steer=st):
            if not hasattr(wp.val(), "tessellate"):
                continue
            v, f = wp.val().tessellate(.05, .3); out[(n, st)] = (np.array([(q.x, q.y, q.z) for q in v]), np.array(f), c)
    pickle.dump(out, open(sys.argv[1], "wb")); print(len(out), "parts, track", m.TRACK_F, m.TRACK_R)
