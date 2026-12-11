"""Mass + centre-of-gravity estimate for the VEXAR 1:43 car.

Densities in g/cm3. Bought-in parts use typical catalogue masses (grams)
placed at the centre of their envelope - check them against the parts you buy.
"""
import json
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.dirname(__file__))
import vexar_143 as v  # noqa: E402

DENSITY = {
    "chassis_plate": 2.81,  # 7075-T6
    "rear_towers": 2.70, "front_bulkhead": 2.70,  # 6061-T6
    "knuckle_L": 1.15, "knuckle_R": 1.15,  # tough resin (standard kit)
    "tie_rod": 7.85, "rear_axle": 7.85,
    "spur_40T": 1.41, "pinion_8T": 8.5,
    "body_posts": 1.15, "body_shell": 1.15, "halo": 1.15, "helmet": 1.15,
    "rim_front_L": 1.01, "rim_front_R": 1.01, "rim_rear_L": 1.01, "rim_rear_R": 1.01,  # PA12 MJF
    "tyre_front_L": 1.10, "tyre_front_R": 1.10, "tyre_rear_L": 1.10, "tyre_rear_R": 1.10,
}
CATALOGUE_G = {  # typical published masses - verify
    "servo": 1.7, "battery": 5.5, "esc": 0.5, "mcu": 3.0,
    "motor_8520": 5.0, "bearings": 0.4,
}


def main():
    rows, total, mx, my = [], 0.0, 0.0, 0.0
    for name, wp, *_ in v.build():
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        c = cq.Shape.centerOfMass(shape)
        if name in CATALOGUE_G:
            m, src = CATALOGUE_G[name], "catalogue"
        else:
            m, src = shape.Volume() / 1000 * DENSITY[name], "CAD volume"
        rows.append(dict(part=name, grams=round(m, 2), source=src))
        total += m
        mx += m * c.x
        my += m * c.z
    cog_x = mx / total
    front = (v.WB - cog_x) / v.WB
    out = dict(total_g=round(total, 1), cog_x_mm=round(cog_x, 1), cog_z_mm=round(my / total, 1),
               front_pct=round(front * 100), rear_pct=round((1 - front) * 100), parts=rows)
    path = os.path.join(os.path.dirname(__file__), "..", "out", "mass.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print({k: out[k] for k in out if k != "parts"})


if __name__ == "__main__":
    main()
