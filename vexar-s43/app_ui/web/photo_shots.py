"""The shots of photo.py: where the photographer stands. s = millimetres after the start line, then ahead / left / up in millimetres."""
SHOT = {}
def shot(name, **k):
    def add(f): SHOT[name] = dict(do=f, **k); return f
    return add
def lap(*a): [put_car(n, s, e, 0, 0, 10) for n, s, e in a]
RACE = ((3, 15300, 40), (6, 15060, -40), (2, 21900, 30), (5, 10700, -20), (8, 1700, 60), (7, 1450, -60))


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
def _(): put_car(6, 8960, 40, 0, 0, 14); put_car(3, 9150, -50, 0, 0, 14); drive(8560, 0); light(9200, 150)
@shot("d_arch", amb=.45)
def _(): put_car(5, 14780, -40, 0, 0, 14); drive(14430, 10); light(15000, 200)
@shot("d_susp", amb=.45)
def _(): put_car(2, 19750, 40, 0, 0, 14); drive(19350, -10); light(20100, 150)
@shot("d_fall", amb=.45)
def _(): put_car(8, 10700, 30, 0, 0, 14); drive(10250, -20); light(11000, 250)
# for the feed: tall pictures
@shot("v_gorge", res=TALL, amb=.45)
def _(): put_car(3, 9640, 40, 0, 0, 14); put_car(6, 9420, -45, 0, 0, 14); shoot(rel(9640, 360, -60, 30), rel(9640, -200, 0, 120), 26, 13, rel(9640, 20, 40, 12)); light(9640, 330)
@shot("v_fall", res=TALL, amb=.45)
def _(): put_car(5, 11090, 20, 8, -10, 14); shoot(V((1.36, .46, .15)), V((1.555, 1.12, .125)), 27, 13, rel(11090, 0, 30, 12)); light(11090, 235)
@shot("v_table", res=TALL, amb=.5, hs=.25)
def _(): lap(*RACE); shoot(V((-1.7, -1.15, 1.95)), V((1.95, 1.18, .12)), 36, 20, V((1.6, 1.1, .1))); hall(); sun(V((1.5, 1.2, .1)), 230, 30, 4, 1, 260, WARM)
@shot("v_arch", res=TALL, amb=.45)
def _(): put_car(3, 15250, 40, 0, 0, 14); put_car(8, 15020, -40, 0, 0, 14); shoot(rel(15250, 330, -10, 40), rel(15250, -150, 0, 115), 26, 14, rel(15250, 0, 40, 12)); light(15250, 330)
