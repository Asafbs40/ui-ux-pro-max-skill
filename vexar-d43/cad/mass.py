"""Mass + centre-of-gravity estimate for VEXAR D-43.

Densities in g/cm3 from CAD volumes; bought-in parts use typical catalogue
masses placed at the centre of their envelope - verify against real parts.
"""
import json
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.dirname(__file__))
import vexar_d43 as v  # noqa: E402

AL, CF, TI, STEEL, POM = 2.81, 1.55, 4.43, 7.85, 1.41
DENSITY = {
    "lower_plate": AL, "upper_deck": CF, "standoffs": AL, "front_bulkhead": AL,
    "shock_tower": CF, "lower_arm_L": AL, "lower_arm_R": AL, "upper_arm_L": AL,
    "upper_arm_R": AL, "knuckle_L": AL, "knuckle_R": AL, "kingpins": TI,
    "hinge_pins": TI, "shock_bodies": AL, "shock_springs": STEEL, "steering_rack": AL,
    "tie_rods": TI, "front_bumper": POM, "led_front_pcb": 1.85, "led_front": 2.0,
    "gear_case": AL, "side_plates": AL, "rear_bridge": CF, "led_rear_pcb": 1.85,
    "led_rear": 2.0, "rear_axle": STEEL, "gears": POM, "pinion_8T": 8.5,
    "rear_hubs": AL, "screw_heads": TI, "mainboard_chips": 2.0, "usb_c": STEEL,
    "rim_front_L": 2.70, "rim_front_R": 2.70, "rim_rear_L": 2.70, "rim_rear_R": 2.70,
    "tyre_front_L": POM, "tyre_front_R": POM, "tyre_rear_L": POM, "tyre_rear_R": POM,
}
CATALOGUE_G = {"servo": 1.8, "battery": 4.8, "motor_8520": 5.0, "bearings": 0.5,
               "usb_c": 0.3, "mainboard_chips": 0.8,
               "mainboard_pcb": 1.6}


def main():
    rows, total, mx, mz = [], 0.0, 0.0, 0.0
    for name, wp, *_ in v.build():
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        c = cq.Shape.centerOfMass(shape)
        m = CATALOGUE_G[name] if name in CATALOGUE_G else shape.Volume() / 1000 * DENSITY[name]
        rows.append(dict(part=name, grams=round(m, 2),
                         source="catalogue" if name in CATALOGUE_G else "CAD volume"))
        total += m
        mx += m * c.x
        mz += m * c.z
    cog_x = mx / total
    front = (v.WB - cog_x) / v.WB
    out = dict(total_g=round(total, 1), cog_x_mm=round(cog_x, 1), cog_z_mm=round(mz / total, 1),
               front_pct=round(front * 100), rear_pct=round((1 - front) * 100), parts=rows)
    with open(os.path.join(os.path.dirname(__file__), "..", "out", "mass.json"), "w") as f:
        json.dump(out, f, indent=2)
    print({k: out[k] for k in out if k != "parts"})


if __name__ == "__main__":
    main()
