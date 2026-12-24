"""v4.0 chassis: the numbers behind the restyle, all CALCULATED from the CAD (nothing measured on hardware).
Run: python v4_numbers.py   ->  out_v2/v4_numbers.json"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s43v2 as m
cq = m.cq
AL, PA, TI, SI, ST = 2.70, 1.01, 4.43, 2.5, 7.9            # g/cm3
V = lambda w: sum(s.Volume() for s in w.solids().vals()) / 1000
bb = lambda w: cq.Compound.makeCompound(w.vals()).BoundingBox()
r = {}
new = dict(front_bridge=(m.front_bridge(), AL), motor_cage=(m.motor_cage(), AL), thermal_pad=(m.thermal_pad(), SI), cage_screws=(m.cage_screws(), ST),
           servo_clamp=(m.servo_clamp(), PA), harness_lid=(m.harness_lid(), PA), side_boxes=(m.side_box(), PA))
r["mass_g"] = {k: round(V(w) * d, 2) for k, (w, d) in new.items()}
# v3.9 parts these replace, from its own CAD: Ti legs, 1.0 bridge plate, 0.8 worm cover (out_v2/report.json of v3.9)
old = dict(front_bulkhead=TI, bridge_plate=AL, worm_cover=AL)
rep = {p["part"]: p["volume_mm3"] / 1000 for p in json.load(open(os.environ.get("V39_REPORT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "v39_replaced.json"))))["parts"]}
r["replaced_g"] = {k: round(rep[k] * d, 2) for k, d in old.items()}
r["mass_change_g"] = round(sum(r["mass_g"].values()) - sum(r["replaced_g"].values()), 2)
# arm of the front bridge: section through the CAD at y = 11 (between the leg and the kingpin), bending about the car's long axis
def second_moment(shape, y):
    s = shape.intersect(m.box(-10, 5, y, y + 0.02, 9, 14))
    A = zc = I = 0.0
    for z in [10.8 + 0.02 * k for k in range(120)]:
        q = s.intersect(m.box(-10, 5, y - 1, y + 1, z, z + 0.02))
        a = sum(x.Volume() for x in q.solids().vals()) / 0.02 if q.solids().size() else 0
        A += a; zc += a * (z + 0.01); I += a * (z + 0.01) ** 2
    zc /= A
    return A, I - A * zc ** 2
A1, I1 = second_moment(m.front_bridge(), 11.0)
flat = m.front_bridge().intersect(m.box(-10, 5, -20, 20, 0, m.KP_TOP))
A0, I0 = second_moment(flat, 11.0)
r["bridge_arm"] = dict(section_mm2=round(A1, 2), I_mm4=round(I1, 3), I_same_arm_without_rib_mm4=round(I0, 3), stiffer_x=round(I1 / I0, 1))
# cooling: outside area of the can that saw air in v3.9 (top slot minus the tongue) against the cage's top side
f = m.motor_cage()
top = sum(q.Area() for q in f.faces().vals() if q.Center().z > m.CAGE_Z + 0.95)
r["cooling"] = dict(cage_air_side_mm2=round(top), can_slot_area_v39_mm2=round((m.MOTOR_X1 - m.MOTOR_X0 - 1.6 - 6.0) * 6.0),
                    note="area only; the temperature drop is NOT known until it is measured on a motor")
el = m.antenna(); el = el.val() if len(el.vals()) == 1 else cq.Compound.makeCompound(el.vals())
r["antenna_distance_mm"] = {k: round(el.distance(cq.Compound.makeCompound(w.vals())), 1) for k, w in
                            (("motor_cage", f), ("cage_screws", m.cage_screws()), ("front_bridge", m.front_bridge()), ("motor_can", m.motor()[0]))}
print(json.dumps(r, indent=1))
json.dump(r, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out_v2", "v4_numbers.json"), "w"), indent=1)
