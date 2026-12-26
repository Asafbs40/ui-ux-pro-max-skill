# VEXAR S-43 drivetrain and bearings

Illustrations:
- `out_v2/renders/illus_drivetrain_rear.png`
- `illus_front_corner.png`
- `illus_motor.png`
- `illus_servo.png`

## Power path

```
8520 coreless motor (3.7 V, ~53,000 rpm no-load)
  -> brass worm m0.3, single start, Ø4.0 x 4 (v4.4: the stock part), bore 1.5 + a 1.5/1.0 brass sleeve on the Ø1.0 motor shaft
  -> 20T POM (PTFE-filled) helical worm wheel, D-bore on the axle        ratio 20:1
  -> Ø2 silver-steel rear axle (spool, no differential)                  ~2,650 rpm
  -> brass hex hubs (4.0 AF), bonded on the axle
  -> Ti rims (hex bore), locked by the centre-lock Ti M2 nuts
  -> Ø15 tyres                                                           ≈2.1 m/s no-load, firmware cap 1.5 m/s
```

### Why a worm

| Property | Effect |
|---|---|
| One stage at 20:1 | Fits under the motor. A spur train needs 2–3 stages and a longer pod. |
| Lead angle 5.7° | Below the friction angle, so the gear is self-locking: the car does not roll on a slope and stops on lift-off. Firmware v0.7 shapes that deceleration. |
| Efficiency ~48 % | Acceptable because speed is capped. The lost half becomes heat in the pod; the PTFE-filled POM tolerates it. |
| Axial load on the worm | A Ø1 steel thrust ball behind the worm takes it, so the motor's sintered bushings do not. |
| Mesh | Set by the pod (one solid MJF part). There are no adjustment screws, so it cannot drift. |
| Isolation | The pod floats on 3 silicone 40A isolators, so motor and gear noise do not reach the PCB, the IMU or the camera. |
| Wheel base | The pod slides on the PCB over WB 59–66, which lets it fit other shells. |

## Bearings

| Where | Type | Size | Qty | Role |
|---|---|---|---|---|
| Rear axle, in the pod cheeks (y 14–16.5) | MR52ZZ | 2×5×2.5 | 2 | carry the axle and the wheel loads, one per side, inside the wheels |
| Front rims, inner side | 682 | 2×5×1.5 | 2 | the wheel turns on the fixed stub |
| Front rims, outer side | 682 | 2×5×1.5 | 2 | second support; the nut clamps the inner races |
| **Ball bearings total** | | | **6** | |
| Kingpins (steering pivot) | brass bush | Ø1.6 × 0.3 wall | 4 | slow oscillation, a bush is right |
| Motor | own sintered bushings | | 2 | stock |
| Worm axial | Ø1 steel ball | | 1 | thrust |

### Service

- **Replacing a rear wheel:** unscrew the nut with the 2-pin spanner and slide the rim off the hex. Nothing else moves.
- **Front bearings:** these live in the rim, so replacing the rim replaces the bearings. This is the same as with full-size centre-lock wheels.
- **Pod bearings:** replace them with the pod out (3 mounting points).

## Steering (front)

- Linear servo Spektrum SPMSA2005: 9.1 mm stroke, ±2.6 mm used for ±25°.
- The servo slider carries a rack bar (MJF PA12; it clips on, so not Ti). Two Ø0.8 steel tie rods run 1.0 above the bar and arm eyes and drop through them with a Z-bend (holes 0.9 / 1.0).
- Knuckle: SLM Ti-6Al-4V, Ø1.0 kingpin, 4° caster. A coil spring and a brass bump collar on the kingpin give the front suspension.
- There are no gears in the steering path, so there is no backlash to wear.
