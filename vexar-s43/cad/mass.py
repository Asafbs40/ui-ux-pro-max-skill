"""Mass + centre-of-gravity estimate for VEXAR S-43 at a given wheelbase.

Densities in g/cm3 from CAD volumes; bought-in parts use typical catalogue masses
placed at the centre of their envelope - verify against the real parts.
Run: python mass.py [wheelbase]
"""
import json
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.dirname(__file__))
import vexar_s43 as v  # noqa: E402

AL, CF, TI, STEEL, POM, RUBBER, PCB, PC = 2.81, 1.55, 4.43, 7.85, 1.41, 1.15, 1.85, 1.20
DENSITY = {
    "main_plate": AL, "pod_plate": AL, "wb_clamp": CF, "battery_tray": CF, "upper_deck": CF,
    "standoffs": AL, "front_bulkhead": AL, "shock_tower": CF, "lower_arm_L": AL, "lower_arm_R": AL,
    "upper_arm_L": AL, "upper_arm_R": AL, "knuckle_L": AL, "knuckle_R": AL, "kingpins": TI,
    "hinge_pins": TI, "shock_bodies": AL, "shock_springs": STEEL, "steering_rack": AL, "tie_rods": TI,
    "front_bumper": POM, "mounts_front": AL, "mounts_rear": AL, "magnets_front": 7.5, "magnets_rear": 7.5, "led_front_pcb": PCB, "led_front": 2.0,
    "gear_case": AL, "side_plates": AL, "rear_bridge": CF, "build_plaque": TI, "driver_board": PCB,
    "led_rear_pcb": PCB, "led_rear": 2.0, "rear_axle": STEEL, "gears": POM, "pinion_8T": 8.5,
    "rear_hubs": AL, "screw_heads": TI, "pod_screws": TI, "camera_mast": CF, "camera_housing": AL,
    "camera_lens": AL, "camera_glass": 2.5, "antenna_mast": POM, "antenna_fpc": PCB,
    "rim_front_L": 2.70, "rim_front_R": 2.70, "rim_rear_L": 2.70, "rim_rear_R": 2.70,
    "tyre_front_L": RUBBER, "tyre_front_R": RUBBER, "tyre_rear_L": RUBBER, "tyre_rear_R": RUBBER,
    "roll_hoop": CF,
    "body_shell": PC, "body_glass": PC, "body_wing": PC, "body_mirrors": PC, "body_splitter": PC,
    "body_diffuser": PC, "body_dash": PC, "body_mag_pads": STEEL, "scoop_mesh": PC, "livery_blade": PC, "livery_mark_blue": PC,
    "livery_mark_gm": PC, "livery_type": PC, "livery_white": PC, "headlamps": PC, "taillamps": PC,
}
for _p in ("front", "rear"):
    for _s in ("L", "R"):
        DENSITY[f"cap_{_p}_{_s}"] = TI
        DENSITY[f"letters_{_p}_{_s}"] = RUBBER
ENGRAVINGS = {"clamp_engraving", "deck_engraving", "tower_mark", "side_engraving",
              "plaque_engraving", "camera_mark"}          # cut volume, not material
CATALOGUE_G = {"servo": 1.8, "battery": 6.0, "motor_8520": 5.0, "bearings": 0.5,
               "controller_pcb": 2.6, "controller_shield": 0.6, "usb_c": 0.3}


BODY_PREFIX = ("body_", "livery_", "scoop_mesh", "headlamps", "taillamps")


def main(wb, with_body=False):
    v.set_wheelbase(wb)
    rows, total, mx, mz = [], 0.0, 0.0, 0.0
    for name, wp, *_ in v.build(with_body=with_body):
        if name in ENGRAVINGS:
            continue
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        c = cq.Shape.centerOfMass(shape)
        m = CATALOGUE_G[name] if name in CATALOGUE_G else shape.Volume() / 1000 * DENSITY[name]
        rows.append(dict(part=name, grams=round(m, 2), source="catalogue" if name in CATALOGUE_G else "CAD volume"))
        total += m
        mx += m * c.x
        mz += m * c.z
    cog_x = mx / total
    front = (wb - cog_x) / wb
    return dict(wheelbase=wb, body=with_body, total_g=round(total, 1), cog_x_mm=round(cog_x, 1), cog_z_mm=round(mz / total, 1),
                front_pct=round(front * 100), rear_pct=round((1 - front) * 100), parts=rows)


if __name__ == "__main__":
    wbs = [float(sys.argv[1])] if len(sys.argv) > 1 else [58.0, 62.0, 66.0]
    res = [main(wb) for wb in wbs]
    if v.BODY_WB in wbs:
        res.append(main(v.BODY_WB, with_body=True))
    with open(os.path.join(os.path.dirname(__file__), "..", "out", "mass.json"), "w") as f:
        json.dump(res, f, indent=2)
    for r in res:
        print({k: r[k] for k in r if k != "parts"})
