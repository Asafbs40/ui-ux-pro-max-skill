"""The shots of photo.py: where the photographer stands. s = millimetres after the start line, then ahead / left / up in millimetres."""
SHOT = {}
def shot(name, **k):
    def add(f): SHOT[name] = dict(do=f, **k); return f
    return add
def lap(*a): [put_car(n, s, e, 0, 0, 6) for n, s, e in a]
RACE = ((3, 24900, 40), (6, 24620, -40), (2, 31300, 30), (5, 11000, -20), (8, 1700, 60), (7, 1450, -60))


def hall(): sun(V((1.6, 1.4, .1)), 200, 42, 5, .5, 620, WARM); sun(V((4.8, 1.2, .1)), -35, 48, 4.6, .8, 380, (.80, .88, 1))
@shot("over", res=(1600, 900), amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((-1.0, -2.75, 3.05)), V((2.85, 1.02, -.06)), 34, 22, V((2.6, .9, .1))); hall()
@shot("over2", res=(1600, 900), amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((7.3, -2.6, 2.9)), V((3.1, 1.10, -.06)), 36, 22, V((3.4, .9, .1))); hall()
@shot("over3", res=(1600, 900), amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((-1.6, 4.3, 2.9)), V((2.9, 1.3, -.06)), 36, 22, V((2.6, 1.4, .1))); hall()


@shot("high", res=(1600, 900), amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((1.1, -2.3, 1.75)), V((2.85, 1.2, .05)), 34, 22, V((2.6, .9, .1))); hall()
@shot("mid", res=(1600, 900), amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((3.9, -1.35, .95)), V((2.65, 1.25, .16)), 34, 18, V((2.8, .9, .1))); hall()

def light(s, az=215, el=26, w=330, back=60): t = rel(s, 0, 0, 0); sun(t, az, el, 3, .25, w, WARM); sun(t, az + 150, 45, 3, .9, back, COOL)
def drive(s, e, ahead=700, down=74): shoot(rel(s, -26, e, 24.8), rel(s, ahead, e * .3, 24.8 - down * ahead / 700), 17, 22, rel(s, 330, 0, 12))
TALL = (1080, 1920)


# what the driver sees: camera 24.8 mm over the road
@shot("d_gorge", amb=.45)
def _(): put_car(6, 8960, 40, 0, 0, 14); put_car(3, 9150, -50, 0, 0, 14); drive(8560, 0); light(9100, 150, w=560, back=140)
@shot("d_arch", amb=.45)
def _(): put_car(5, 24500, -40, 0, 0, 14); drive(24150, 10); light(24900, 200)
@shot("d_susp", amb=.45)
def _(): put_car(2, 28150, 40, 0, 0, 14); drive(27750, -10); light(28500, 150)
@shot("d_fall", amb=.45)
def _(): put_car(8, 11150, 30, 0, 0, 14); drive(10750, -20); light(11600, 250)
# for the feed: tall pictures
@shot("v_fall", res=TALL, amb=.45)
def _(): put_car(5, 11560, 20, 8, -10, 6); shoot(V((.975, .40, .15)), V((1.065, 1.06, .135)), 27, 16, rel(11560, 0, 20, 12)); light(11560, 235)
@shot("v_table", res=TALL, amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((-1.7, -1.15, 1.95)), V((1.95, 1.18, .12)), 36, 20, V((1.6, 1.1, .1))); hall(); sun(V((1.5, 1.2, .1)), 230, 30, 4, 1, 260, WARM)
@shot("v_arch", res=TALL, amb=.45)
def _(): put_car(3, 25000, 40, 0, 0, 14); put_car(8, 24770, -40, 0, 0, 14); shoot(rel(25000, 330, -10, 40), rel(25000, -150, 0, 115), 26, 14, rel(25000, 0, 40, 12)); light(25000, 330)
@shot("d_town", amb=.45)
def _(): put_car(6, 17500, 40, 0, 0, 14); drive(17050, -10); light(17500, 160)
@shot("cliff", res=(1600, 900), amb=.45)
def _(): put_car(2, 31450, 30, 0, 0, 14); put_car(6, 31200, -40, 0, 0, 14); put_car(5, 12650, 0, 0, 0, 14); shoot(V((-.62, 1.15, .62)), V((1.3, 1.85, .14)), 30, 16, rel(31450, 0, 30, 12)); hall()


# ---- the ten broadcast cameras of track_plan.CAMS, a race under way
FIELD = ((2, 1750, 50), (5, 1480, -55), (8, 12150, 30), (3, 11700, -40), (6, 24750, 35), (9, 24480, -45))
def camera(c):
    def _():
        lap(*{"C3": [(n, -75, T.ROW[j] - T.START_Y) for j, n in enumerate((4, 2, 7, 3, 9, 6))], "C4": ((3, 180, 60), (6, -60, -50), (8, -420, 40)), "C7": ((5, 11560, 20), (3, 11240, -50), (8, 12250, 10)), "C8": ((2, 28900, 40), (9, 28640, -40), (6, 29500, 20)), "C6": ((2, 5700, 40), (5, 18200, -40), (3, 27100, 30), (6, 26760, -40), (9, 19300, 20)), "C5": ((2, 15300, 40), (5, 15000, -40), (3, 24700, 30), (6, 9900, 0), (8, 3300, 40)), "C9": ((2, 32300, 40), (5, 31900, -40), (3, 12900, 30), (6, 12500, -30), (8, 22600, 30))}.get(c[0], FIELD))
        p, t = V(c[1:4]) / 1000, V(c[4]) / 1000; shoot(p, t, 18 / math.tan(math.radians(c[5] / 2)), 18, t); hall()
        if c[0] in ("C4", "C7"): light(100 if c[0] == "C4" else 11560, 235)
    return _
for _c in T.CAMS: SHOT[_c[0]] = dict(do=camera(_c), res=(1920, 1080), amb=.5, hs=.25)


# ---- pictures of the deck and the app
GRID = lambda: [put_car(n, -75, T.ROW[j] - T.START_Y) for j, n in enumerate((4, 2, 7, 3, 9, 6))]
@shot("wide", res=(1920, 1080), amb=.55, hs=.3)
def _(): GRID(); shoot(V((-1.15, -2.95, 2.55)), V((2.62, 1.12, .02)), 33, 22, V((2.6, .9, .1))); hall()
@shot("grid", res=(1920, 1080), amb=.5)
def _(): GRID(); shoot(V((1.72, .13, .125)), V((.93, .315, .035)), 42, 13, V((.985, .27, .02))); light(0, 330, 30, 230, 60); hall()
@shot("gate", res=(1920, 1080), amb=.5)
def _(): GRID(); shoot(V((1.95, .06, .33)), V((1.05, .33, .13)), 40, 18, V((1.09, .29, .15))); light(0, 330, 30, 230, 60); hall()
@shot("falls", res=(1920, 1080), amb=.45)
def _(): put_car(5, 11640, 20, 6, -8, 8); put_car(3, 11330, -45, 3, -4, 8); shoot(V((1.62, .45, .19)), V((1.06, 1.04, .13)), 34, 16, rel(11640, 0, 20, 12)); light(11560, 235)
@shot("rally", res=(1920, 1080), amb=.45)
def _(): put_car(9, 11020, 25, -6, 8, 14); put_car(2, 10700, -45, -3, 4, 14); shoot(rel(11020, 330, 95, 34), rel(11020, -120, 0, 30), 35, 9, rel(11020, 0, 25, 14)); light(11020, 250)
@shot("side", res=(1920, 1080), amb=.45)
def _(): put_car(3, 3000, 30, 0, 0, 26); m = go(3000, 26); shoot(V((4.12, -.10, .15)), V((3.985, .325, .025)), 62, 9, rel(2970, 0, 30, 14), 0, m); light(3000, 235, 30, 230, 60)
@shot("arch", res=(1920, 1080), amb=.45)
def _(): put_car(6, 24980, 45, 0, 0, 14); put_car(4, 24720, -40, 0, 0, 14); shoot(rel(24980, 560, 60, 95), rel(24980, -200, -10, 95), 30, 14, rel(24980, 0, 45, 12)); light(24980, 330)
@shot("bridge", res=(1920, 1080), amb=.45)
def _(): put_car(2, 28700, 45, 0, 0, 14); put_car(7, 28420, -40, 0, 0, 14); shoot(rel(28700, 400, -40, 80), rel(28700, -300, 0, 70), 30, 14, rel(28700, 0, 45, 12)); light(28700, 200)
@shot("town", res=(1920, 1080), amb=.45)
def _(): put_car(8, 18150, 30, 3, 5, 14); put_car(5, 17820, -45, 2, 3, 14); put_car(3, 26500, 0, 0, 0, 14); shoot(V((5.93, 1.72, .50)), V((4.95, 1.12, .17)), 30, 16, rel(18150, 0, 30, 12)); light(18100, 40); hall()
@shot("street", res=(1920, 1080), amb=.45)
def _(): put_car(7, 17350, 30, 0, 0, 16); put_car(2, 17060, -40, 0, 0, 16); shoot(rel(17350, 420, 40, 60), rel(17350, -260, 0, 45), 32, 12, rel(17350, 0, 30, 12)); light(17350, 200)
@shot("gorge", res=(1920, 1080), amb=.45)
def _(): put_car(4, 9450, 30, 0, 0, 14); put_car(9, 9150, -40, 0, 0, 14); put_car(6, 24300, 0, 0, 0, 14); shoot(V((2.35, .56, .34)), V((3.02, 1.24, .16)), 30, 16, rel(9450, 0, 30, 12)); light(9400, 235); hall()
@shot("descent", res=(1920, 1080), amb=.45)
def _(): put_car(5, 32250, 30, 4, -5, 14); put_car(8, 31940, -40, 3, -4, 14); shoot(rel(32250, 620, 150, 260), rel(32250, -200, -20, 0), 32, 16, rel(32250, 0, 30, 12)); light(32250, 150); hall()
@shot("p_city", res=(1600, 1200), amb=.45)
def _(): put_car(6, 25950, 45, 0, 0, 14); put_car(4, 26160, -50, 0, 0, 14); drive(25700, -10); light(26100, 160)
@shot("p_sand", res=(1600, 1200), amb=.45)
def _(): put_car(9, 12720, -50, 4, -5, 14); put_car(3, 12460, 45, 4, -5, 14); drive(12080, 0); light(12500, 120, w=480, back=120)
@shot("low", res=(1920, 1080), amb=.45)
def _(): put_car(3, 28760, 30, 0, 0, 12); put_car(6, 28430, -45, 0, 0, 12); shoot(rel(28760, 235, -62, 30), rel(28760, -120, 34, 22), 32, 9, rel(28760, 30, 26, 14)); light(28760, 200, 30, 300, 80)
