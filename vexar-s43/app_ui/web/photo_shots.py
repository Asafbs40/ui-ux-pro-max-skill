"""The shots of photo.py: where the photographer stands. s = millimetres after the start line, then ahead / left / up in millimetres."""
SHOT = {}
def shot(name, **k):
    def add(f): SHOT[name] = dict(do=f, **k); return f
    return add
def lap(*a): [put_car(n, s, e, 0, 0, 10) for n, s, e in a]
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
def _(): put_car(5, 11360, 70, 8, -10, 7); shoot(V((1.17, .585, .13)), V((1.085, 1.06, .15)), 21, 11, rel(11360, 0, 70, 12)); light(11500, 235)
@shot("v_table", res=TALL, amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((-1.7, -1.15, 1.95)), V((1.95, 1.18, .12)), 36, 20, V((1.6, 1.1, .1))); hall(); sun(V((1.5, 1.2, .1)), 230, 30, 4, 1, 260, WARM)
@shot("v_arch", res=TALL, amb=.45)
def _(): put_car(3, 25000, 40, 0, 0, 14); put_car(8, 24770, -40, 0, 0, 14); shoot(rel(25000, 330, -10, 40), rel(25000, -150, 0, 115), 26, 14, rel(25000, 0, 40, 12)); light(25000, 330)
@shot("d_town", amb=.45)
def _(): put_car(6, 17500, 40, 0, 0, 14); drive(17050, -10); light(17500, 160)
@shot("cliff", res=(1600, 900), amb=.45)
def _(): put_car(2, 31450, 30, 0, 0, 14); put_car(6, 31200, -40, 0, 0, 14); put_car(5, 12650, 0, 0, 0, 14); shoot(V((-.62, 1.15, .62)), V((1.3, 1.85, .14)), 30, 16, rel(31450, 0, 30, 12)); hall()
