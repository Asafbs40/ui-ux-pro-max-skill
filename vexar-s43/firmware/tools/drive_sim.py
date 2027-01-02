"""VEXAR S-43 driving simulation: the car on the VEXAR Circuit, driven by a human model who
only sees the delayed video, through the firmware's own speed control.

What is modelled
- Track: centreline and width from track/track_plan.py (v3 two storeys, 30.06 m, 320 mm wide; ramp grade and crests are modelled).
- Firmware driveUpdate() (v0.5; FW_V04 reproduces v0.4), line for line, at 5 ms: class cap -> duty (cap / cal / VBAT_ASSUME),
  throttle slew (ROOKIE), the v_est speed model and the steering assist steerLimit().
  Commands reach it 5 ms after the driver moves (measured ping/2), on every finger move.
- Car: 54.9 g with the GT-R shell, WB 61.5, front half-track 16.5, CG 11.6 mm. Motor speed is
  first order (tau 0.30 up / 0.15 brake, as v_est assumes) and limited by rear-wheel traction
  (60 % of the weight on the rear axle). Path curvature tan(delta)/WB, capped where the tyres
  saturate (mu * g): the car then runs wide. Servo slew 250 deg/s (estimate).
  Rollover when lateral acceleration passes 1.25 g (static 1.42 g less tyre compliance).
- Video: frames at 27 fps; each is shown after a latency drawn from a lognormal fitted to the
  measured p50 113 ms / p95 ~155 ms (firmware/LATENCY_LOG.md).
- Driver: acts on the newest frame shown, after a visuomotor delay (0.12-0.20 s, continuous
  tracking); steers by pure pursuit on the centreline, looking further ahead the more delay
  they cannot predict away; picks a corner speed from a target lateral g and brakes for it; steering
  noise as a slow random process. Better drivers react faster and partly predict the latency away.
- An off is the body edge more than 10 mm past the track edge: a marshal puts the car back
  on the centreline at a standstill, and the lap loses 2 s.

Run: python drive_sim.py [laps] [seeds]   (numpy; track_plan needs Pillow)"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "track"))
import track_plan as T  # noqa: E402

G = 9.81
# ---------------------------------------------------------------- firmware (vexar_car.ino v0.5)
CLASSES = {"ROOKIE": (750, 75, 250), "PRO": (1250, 85, 0), "RACE": (1500, 95, 0), "OPEN": (0, 0, 0)}
CAL_DEFAULT, REVERSE_SHARE, VBAT_ASSUME = 448.0, 0.6, 4.2
WB_M, LOCK_DEG = 0.0615, 25.0
VEST_TAU_UP, VEST_TAU_DN = 0.30, 0.15
FW_DT = 0.005
CLAMP = True                                                  # v0.5 (see FW_V04 / FW_V05 below)
EXPO = {"ROOKIE": 0.7, "PRO": 0.5, "RACE": 0.5, "OPEN": 0.0}   # steering expo per class (0 = linear)
# v0.7: lift-off / brake limit. The stock single-start worm (lead 5.7 deg, brass on POM) is self-locking: the
# wheels cannot back-drive the motor, so the rear wheels slow as fast as the motor does. The firmware keeps the
# requested deceleration inside the rear axle's friction circle so the rear tyres keep rolling.
DECEL_LIM = False
COAST_MS2 = None                   # v0.13: letting go rolls out at this rate, the brake half of the joystick adds the rest. None = letting go brakes fully
MU_EST = 0.9                       # tyre mu the firmware assumes (SPEED.md: hard TPU, mu <= 0.9)
REAR_BRAKE_SHARE = 0.44            # 0.6 rear load / (1 + mu*h/L = 1.17) * 0.85 margin


def expo(x, e):
    return (1 - e) * x + e * x ** 3


def expo_inv(y, e):
    x = y
    for _ in range(8):
        x -= (expo(x, e) - y) / ((1 - e) + 3 * e * x * x)
    return max(-1.0, min(1.0, x))


class Firmware:
    def __init__(self, cls, vbat_measured=None):
        self.cap, self.aSafe, self.slew = CLASSES[cls]
        self.expo = EXPO[cls]
        self.vbat = vbat_measured if vbat_measured else VBAT_ASSUME     # no divider -> 4.2
        self.cal = CAL_DEFAULT
        self.thrOut = 0.0
        self.vEst = 0.0
        self.cmdSteer = 0
        self.cmdThrottle = 0
        self.duty = 0.0
        self.steerOut = 0.0
        self.steerFrac = 1.0

    def dutyLimit(self):
        lim = 1.0
        if self.cap:
            lim = min(lim, (self.cap / self.cal) / max(self.vbat, 2.8))
        return lim

    def steerLimit(self, vMms):
        v = abs(vMms) / 1000.0
        if not self.aSafe or v < 0.3:
            return 1.0
        dMax = math.degrees(math.atan(self.aSafe * 0.0981 * WB_M / (v * v)))
        return min(1.0, dMax / LOCK_DEG)

    def driveUpdate(self, dt):
        dt = min(dt, 0.1)
        want = float(self.cmdThrottle)
        if self.slew and want > 60 and want > self.thrOut:
            self.thrOut = min(want, max(self.thrOut, 60.0) + self.slew * dt)
        else:
            self.thrOut = want
        lim = self.dutyLimit()
        self.duty = self.thrOut / 100.0 * lim * (REVERSE_SHARE if self.thrOut < 0 else 1.0)
        target = self.duty * self.vbat * self.cal
        if DECEL_LIM and self.aSafe and target < self.vEst and (target >= 0 if COAST_MS2 is None else self.vEst > 60):
            v = self.vEst / 1000.0
            a_lat = v * v * math.tan(math.radians(abs(self.steerOut) / 100.0 * LOCK_DEG)) / WB_M
            a_max = REAR_BRAKE_SHARE * math.sqrt(max(0.0, (MU_EST * G) ** 2 - a_lat ** 2))
            if COAST_MS2 is not None:
                a_max = max(1.0, a_max)                         # BRAKE_FLOOR_MS2
                coast = min(COAST_MS2, a_max)
                target, a_max = max(0.0, target), coast + max(0.0, -self.thrOut / 100.0) * (a_max - coast)
            target = max(target, self.vEst - a_max * 1000.0 * VEST_TAU_DN)
            self.duty = target / (self.vbat * self.cal)
        tau = VEST_TAU_UP if (abs(target) > abs(self.vEst) and target * self.vEst >= 0) else VEST_TAU_DN
        if dt > 0:
            self.vEst += (target - self.vEst) * min(1.0, dt / tau)
        self.steerFrac = self.steerLimit(self.vEst)
        sx = expo(self.cmdSteer / 100.0, self.expo)
        if CLAMP:          # v0.5: the assist caps the angle; below the cap the steering stays 1:1
            self.steerOut = round(100 * max(-self.steerFrac, min(self.steerFrac, sx)))
        else:              # v0.4: the assist scaled every command by steerFrac
            self.steerOut = round(100 * sx * self.steerFrac)


# ---------------------------------------------------------------- car
CAR = dict(mass_g=54.9, wb=61.5, half_track=16.5, cg_h=11.6, half_width=22.5, rear_share=0.6,
           servo_deg_s=250.0, a_roll_g=1.25)


# ---------------------------------------------------------------- track
C = T.C.astype(float)
N = len(C)
TAN = np.roll(C, -1, 0) - np.roll(C, 1, 0)
TAN /= np.linalg.norm(TAN, axis=1, keepdims=True)
NRM = np.c_[-TAN[:, 1], TAN[:, 0]]                          # left of the driving direction
SEG = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1)
S = np.concatenate([[0], np.cumsum(SEG)])[:-1]
LAP = float(SEG.sum())
STEP = LAP / N                                              # mm per centreline sample (9.4 on the v1 track, 5 on v2)
RAD = T.R.astype(float)
K = T.k.astype(float)                                       # signed curvature (+ = left bend)
TW = T.TW
_Z = np.asarray(getattr(T, "Z", np.zeros(N)), float)
GRADE = (np.roll(_Z, -1) - np.roll(_Z, 1)) / (2 * STEP)     # height gained per mm of centreline
VCURV = (np.roll(GRADE, -1) - np.roll(GRADE, 1)) / (2 * STEP)   # 1/mm: + in a sag, - over a crest
MU_AT = None                                                # tyre mu per centreline sample (track/rally.py), None = one value everywhere


def set_surface(mu_at=None, extra_z=None):
    """A second surface on part of the lap: its grip per centreline sample and its height above the plan."""
    global MU_AT, GRADE, VCURV
    MU_AT = mu_at
    z = _Z + (0 if extra_z is None else extra_z)
    GRADE = (np.roll(z, -1) - np.roll(z, 1)) / (2 * STEP)
    VCURV = (np.roll(GRADE, -1) - np.roll(GRADE, 1)) / (2 * STEP)


def locate(p, i0, win=40):
    win = int(round(win * 9.4 / STEP))                      # windows were tuned in samples of 9.4 mm
    idx = (i0 + np.arange(-win, win + 1)) % N
    d = np.linalg.norm(C[idx] - p, axis=1)
    i = int(idx[np.argmin(d)])
    e = float(np.dot(p - C[i], NRM[i]))
    return i, e


# ---------------------------------------------------------------- driver
PP = dict(look=0.35, dly=1.2, cap=1.0)                     # pursuit look-ahead for the v3 track; SPEED.md picks the best of 5 settings per cell
DRIVERS = {   # reaction s, latency prediction share, steer noise (share of lock), corner g, brake m/s2 assumed
    "rookie": dict(h=0.20, comp=0.0, noise=0.10, a_g=0.45, brake=2.5, look=0.40),
    "average": dict(h=0.15, comp=0.4, noise=0.06, a_g=0.60, brake=3.0, look=0.35),
    "pro": dict(h=0.12, comp=0.8, noise=0.03, a_g=0.75, brake=3.5, look=0.30),
}


def simulate(cls, drv, laps=5, seed=0, vbat_true=3.9, vbat_measured=None, mu=0.9, t_max=200.0,
             log_every=None, video_scale=1.0):
    rng = np.random.default_rng(seed)
    D = DRIVERS[drv]
    fw = Firmware(cls, vbat_measured)
    dt = 0.0025
    # state: x, y (mm), heading, v (mm/s), steer angle (deg)
    x, y = C[0]
    psi = math.atan2(TAN[0, 1], TAN[0, 0])
    v, delta = 0.0, 0.0
    i_trk, s_prog, lap_start, t = 0, 0.0, 0.0, 0.0
    nmax = int(t_max / dt) + 10
    hist_t = np.full(nmax, np.inf)
    hist = np.zeros((nmax, 6))
    nh = 0
    frames_tc = np.zeros(int(t_max * 27) + 10)
    frames_td = np.full(int(t_max * 27) + 10, np.inf)
    nf = 0
    next_cap, last_td = 0.0, -1.0
    fw_acc, drv_acc = 0.0, 0.0
    cmd_queue = []                                           # (time it reaches the car, steer, thr)
    noise = 0.0
    lap_times, offs, penalty = [], 0, 0.0
    off_at = []                                             # (s mm, radius, +1 outside of the bend / -1 inside, v, a_lat g)
    slide_t, roll = 0.0, 0
    lock_t, spins, spin = 0.0, 0, False
    max_alat, max_e, limited_t, top_v = 0.0, 0.0, 0.0, 0.0
    alat_hist = []
    log, e_now = [], 0.0
    v_top_est = (fw.cap or 1e9)
    v_top_est = min(v_top_est, CAL_DEFAULT * vbat_true * fw.dutyLimit()) if fw.cap else CAL_DEFAULT * vbat_true
    while len(lap_times) < laps and t < t_max:
        # ---- camera: capture at 27 fps, shown after a sampled latency
        if t >= next_cap:
            L = video_scale * float(np.exp(rng.normal(math.log(0.113), 0.192)))
            td = t + L
            if td > last_td:                                    # a late frame never replaces a newer one
                frames_tc[nf] = t
                frames_td[nf] = td
                nf += 1
                last_td = td
            next_cap += 1 / 27.0
        hist_t[nh] = t
        hist[nh] = (x, y, psi, v, delta, i_trk)
        nh += 1
        # ---- driver, every 10 ms, on the newest frame shown before t - h
        drv_acc += dt
        if drv_acc >= 0.010:
            drv_acc = 0.0
            tv = t - D["h"]
            k = int(np.searchsorted(frames_td[:nf], tv, side="right")) - 1
            if k >= 0:
                tc = frames_tc[k]
                j = min(int(np.searchsorted(hist_t[:nh], tc)), nh - 1)
                ox, oy, opsi, ov, odelta, oi = hist[j]
                oi = int(oi)
                # partial prediction of the total delay (video + reaction)
                lag = (t - tc) * D["comp"]
                kap = math.tan(math.radians(odelta)) / CAR["wb"]
                opsi2 = opsi + ov * kap * lag
                ox += ov * lag * math.cos((opsi + opsi2) / 2)
                oy += ov * lag * math.sin((opsi + opsi2) / 2)
                opsi = opsi2
                oi, _ = locate(np.array([ox, oy]), oi, 60)
                # steering: pure pursuit
                # FPV drivers learn to look further ahead the more delay they cannot predict away
                # (lower steering gain keeps the loop stable): delay = video ~0.12 + reaction
                Ld = 110.0 + max(ov, 300.0) * (PP["look"] + PP["dly"] * (0.12 + D["h"]) * (1 - D["comp"]))
                # ...but never across a bend: a driver aims along the road, not at a chord through the infield
                near = np.arange(oi, oi + int(Ld / STEP) + 2) % N
                Ld = min(Ld, max(110.0, PP["cap"] * float(RAD[near].min())))
                si = S[oi] + Ld
                ti = int(np.searchsorted(S, si % LAP)) % N
                dx, dy = C[ti] - (ox, oy)
                alpha = math.atan2(dy, dx) - opsi
                alpha = (alpha + math.pi) % (2 * math.pi) - math.pi
                dcmd = math.degrees(math.atan2(2 * CAR["wb"] * math.sin(alpha), Ld))
                noise += (-noise / 0.25) * 0.010 + D["noise"] * math.sqrt(2 * 0.010 / 0.25) * rng.normal()
                u = max(-1.0, min(1.0, dcmd / LOCK_DEG))
                stick = expo_inv(u, fw.expo) + noise                  # the driver has learnt the curve; noise is in the thumb
                steer = max(-100, min(100, round(stick * 100)))
                # speed: slowest feasible speed over the road ahead
                ahead = np.arange(oi, oi + int((ov * 1.2 + 400) / STEP) + 2) % N
                dist = (S[ahead] - S[oi]) % LAP
                # drivers know the surface: they lower the target lateral g in proportion to its grip
                vreq = np.sqrt(D["a_g"] * (1.0 if MU_AT is None else MU_AT[ahead] / MU_EST) * G * RAD[ahead] / 1000.0) * 1000.0
                vt = float(np.min(np.sqrt(vreq ** 2 + 2 * D["brake"] * 1000.0 * dist)))
                if ov > vt + 40:
                    # lift: up to v0.12 the firmware brakes fully. From v0.13 the driver pulls the brake half, harder the more there is to lose
                    thr = 0 if COAST_MS2 is None else -round(100 * min(1.0, (ov - vt) / 250.0)) if BRAKES else 0
                else:
                    thr = 100 if vt >= v_top_est else max(10, round(100 * vt / v_top_est))
                cmd_queue.append((t + 0.005, -steer, thr))        # steer: + = right in the firmware; + left here
        while cmd_queue and cmd_queue[0][0] <= t:
            _, fw.cmdSteer, fw.cmdThrottle = cmd_queue.pop(0)
        # ---- firmware, every 5 ms
        fw_acc += dt
        if fw_acc >= FW_DT:
            fw.driveUpdate(fw_acc)
            fw_acc = 0.0
            if fw.steerFrac < 0.999 and abs(expo(fw.cmdSteer / 100.0, fw.expo)) > fw.steerFrac:
                limited_t += FW_DT
        # ---- car
        target_delta = -fw.steerOut / 100.0 * LOCK_DEG                  # back to + = left
        step = CAR["servo_deg_s"] * dt
        delta += max(-step, min(step, target_delta - delta))
        v_ss = fw.duty * vbat_true * CAL_DEFAULT
        tau = VEST_TAU_UP if (abs(v_ss) > abs(v) and v_ss * v >= 0) else VEST_TAU_DN
        a_long = (v_ss - v) / tau / 1000.0                                # m/s2
        kap = math.tan(math.radians(delta)) / CAR["wb"]                    # 1/mm
        a_lat = (v / 1000.0) ** 2 * kap * 1000.0                          # m/s2
        # ramps: grade along the line actually driven, and the load change on sags and crests (gn = normal load / mass)
        line = 1.0 / max(0.3, 1 - e_now * K[i_trk])
        grade = GRADE[i_trk] * line * math.cos(psi - math.atan2(TAN[i_trk, 1], TAN[i_trk, 0]))
        gn = max(0.2 * G, G + VCURV[i_trk] * line ** 2 * v * v / 1000.0)
        if MU_AT is not None:
            mu = float(MU_AT[i_trk])
        sliding = abs(a_lat) > mu * gn
        if sliding:
            kap = math.copysign(mu * gn / max((v / 1000.0) ** 2, 1e-6) / 1000.0, kap)
            a_lat = math.copysign(mu * gn, a_lat)
            slide_t += dt
        a_lim = mu * gn * CAR["rear_share"] * math.sqrt(max(0.0, 1 - (a_lat / (mu * gn)) ** 2))
        if a_long < -a_lim and v > 100:
            # the self-locking worm holds the rear wheels to the motor: asking for more deceleration than the rear
            # tyres can give locks them, and a locked rear tyre has no side grip left. Cornering (> 0.25 g) -> spin.
            lock_t += dt
            if abs(a_lat) > 0.25 * G:
                spin = True
        a_long = max(-a_lim, min(a_lim, a_long))
        v = max(0.0, v + (a_long - G * grade) * 1000.0 * dt)               # climbing slows the car, descending pushes it
        psi += v * kap * dt
        x += v * math.cos(psi) * dt
        y += v * math.sin(psi) * dt
        if abs(a_lat) / G > CAR["a_roll_g"]:
            roll += 1
        max_alat = max(max_alat, abs(a_lat) / G)
        top_v = max(top_v, v)
        t += dt
        # ---- track position, laps, offs
        i_new, e = locate(np.array([x, y]), i_trk)
        e_now = e
        ds = (S[i_new] - S[i_trk]) % LAP
        if ds > LAP / 2:
            ds -= LAP
        s_prog += ds
        i_trk = i_new
        max_e = max(max_e, abs(e))
        if abs(e) > TW / 2 - CAR["half_width"] + 10 or roll or spin:
            spins += 1 if spin else 0
            spin = False
            offs += 1
            penalty += 2.0
            off_at.append((round(float(S[i_trk])), round(float(RAD[i_trk])), int(np.sign(e) * np.sign(K[i_trk])), round(v), round(a_lat / G, 2)))
            x, y = C[i_trk]
            psi = math.atan2(TAN[i_trk, 1], TAN[i_trk, 0])
            v, delta, roll, e_now = 0.0, 0.0, 0, 0.0
            fw.vEst = 0.0
        if s_prog >= LAP * (len(lap_times) + 1):
            lap_times.append(t - lap_start)
            lap_start = t
        if log_every and (len(log) == 0 or t - log[-1]["t"] >= log_every):
            log.append(dict(t=round(t, 3), x=round(x, 1), y=round(y, 1), psi=round(psi, 4), v=round(v), delta=round(delta, 2),
                            e=round(e, 1), steerOut=fw.steerOut, steerFrac=round(fw.steerFrac, 2), duty=round(fw.duty, 3),
                            alat_g=round(a_lat / G, 2), R_here=round(float(RAD[i_trk])), i=i_trk))
    res = dict(cls=cls, driver=drv, seed=seed, laps=len(lap_times),
               lap_s=round(float(np.mean(lap_times)), 2) if lap_times else None,
               best_s=round(float(np.min(lap_times)), 2) if lap_times else None,
               offs=offs, offs_per_lap=round(offs / max(1, len(lap_times)), 2),
               slide_pct=round(100 * slide_t / t, 1), max_alat_g=round(max_alat, 2),
               max_offset_mm=round(max_e), assist_limiting_pct=round(100 * limited_t / t, 1),
               top_speed_mms=round(top_v), off_at=off_at, spins=spins, rear_lock_pct=round(100 * lock_t / t, 2))
    return res, log


FW_V04 = dict(CLAMP=False, EXPO={"ROOKIE": 0.0, "PRO": 0.0, "RACE": 0.0, "OPEN": 0.0}, ROOKIE=(900, 75, 250))
FW_V05 = dict(CLAMP=True, EXPO={"ROOKIE": 0.7, "PRO": 0.5, "RACE": 0.5, "OPEN": 0.0}, ROOKIE=(750, 75, 250))
FW_V07 = dict(FW_V05, DECEL=True)          # v0.5-v0.6 drive logic + the lift-off limit
FW_V13 = dict(FW_V07, COAST=2.0)           # v0.13: coast and progressive brake
BRAKES = True                              # v0.13 driver uses the brake half; False = only ever lets go


def use(fwv):
    global CLAMP, DECEL_LIM, COAST_MS2
    CLAMP = fwv["CLAMP"]
    DECEL_LIM = fwv.get("DECEL", False)
    COAST_MS2 = fwv.get("COAST")
    EXPO.update(fwv["EXPO"])
    CLASSES["ROOKIE"] = fwv["ROOKIE"]


def panic(cls, mu, vbat_true=4.2):
    fw = Firmware(cls)
    v, delta, peak, t, dt = 0.0, 0.0, 0.0, 0.0, 0.0025
    fw.cmdThrottle, fw.cmdSteer = 100, 0
    acc = 0.0
    while t < 4.0:
        if t > 3.0:
            fw.cmdSteer = -100
        acc += dt
        if acc >= FW_DT:
            fw.driveUpdate(acc)
            acc = 0.0
        target_delta = -fw.steerOut / 100.0 * LOCK_DEG
        step = CAR["servo_deg_s"] * dt
        delta += max(-step, min(step, target_delta - delta))
        v_ss = fw.duty * vbat_true * CAL_DEFAULT
        tau = VEST_TAU_UP if v_ss > v else VEST_TAU_DN
        a_lat = (v / 1000.0) ** 2 * math.tan(math.radians(abs(delta))) / (CAR["wb"] / 1000.0)
        a_lat = min(a_lat, mu * G)
        a_lim = mu * G * CAR["rear_share"] * math.sqrt(max(0.0, 1 - (a_lat / (mu * G)) ** 2))
        v = max(0.0, v + max(-a_lim, min(a_lim, (v_ss - v) / tau / 1000.0)) * 1000.0 * dt)
        peak = max(peak, a_lat / G)
        t += dt
    return peak


def table(laps, seeds, **kw):
    rows = []
    for cls in CLASSES:
        for drv in DRIVERS:
            rs = [simulate(cls, drv, laps, sd, **kw)[0] for sd in range(seeds)]
            rows.append(dict(cls=cls, driver=drv,
                             lap_s=round(float(np.mean([r["lap_s"] for r in rs if r["lap_s"]])), 2),
                             best_s=min(r["best_s"] for r in rs if r["best_s"]),
                             offs_per_lap=round(float(np.mean([r["offs_per_lap"] for r in rs])), 2),
                             slide_pct=round(float(np.mean([r["slide_pct"] for r in rs])), 1),
                             max_alat_g=max(r["max_alat_g"] for r in rs),
                             assist_pct=round(float(np.mean([r["assist_limiting_pct"] for r in rs])), 1),
                             top_mms=max(r["top_speed_mms"] for r in rs),
                             spins_per_lap=round(float(np.mean([r["spins"] / max(1, r["laps"]) for r in rs])), 2),
                             rear_lock_pct=round(float(np.mean([r["rear_lock_pct"] for r in rs])), 2)))
    return rows


def main():
    laps = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    out = {}
    for name, fwv in (("v0.4", FW_V04), ("v0.5", FW_V05), ("v0.7", FW_V07), ("v0.13", FW_V13)):
        use(fwv)
        out[name] = table(laps, seeds)
        for r in out[name]:
            print(name, json.dumps(r))
    # sticky surface (mu 1.4): can the car roll? The assist is what keeps a_lat under 1.25 g
    use(FW_V07)
    out["mu1.4"] = []
    for cls in CLASSES:
        rs = [simulate(cls, "pro", 3, sd, mu=1.4)[0] for sd in range(seeds)]
        out["mu1.4"].append(dict(cls=cls, max_alat_g=max(r["max_alat_g"] for r in rs),
                                 rollovers=sum(1 for r in rs for o in r["off_at"] if abs(o[4]) > CAR["a_roll_g"])))
        print("mu1.4", out["mu1.4"][-1])
    # panic test: hold full throttle to top speed on a straight, then full lock at once (mu 1.4,
    # a grippy mat): peak lateral g against the 1.25 g rollover line
    out["panic"] = []
    for cls in CLASSES:
        for mu in (1.4, 0.9):
            out["panic"].append(dict(cls=cls, mu=mu, peak_alat_g=round(panic(cls, mu), 2)))
        print("panic", out["panic"][-1])
    # battery: no divider (firmware assumes 4.2 V) vs divider on D5, top speed at the cap
    out["battery"] = []
    for vb in (4.2, 3.9, 3.7):
        for cls in ("PRO", "RACE"):
            cap = CLASSES[cls][0]
            nodiv = min(1.0, cap / CAL_DEFAULT / VBAT_ASSUME) * vb * CAL_DEFAULT
            div = min(1.0, cap / CAL_DEFAULT / vb) * vb * CAL_DEFAULT
            out["battery"].append(dict(vbat=vb, cls=cls, no_divider_mms=round(nodiv), divider_mms=round(div)))
    print(out["battery"])
    json.dump(out, open(os.path.join(HERE, "drive_sim_results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
