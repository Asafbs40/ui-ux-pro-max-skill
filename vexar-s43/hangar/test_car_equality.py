import json, os, numpy as np
from car_equality import equality, fake, power
rng = np.random.default_rng(7)
T = power(); print(T)
assert all(f <= .08 for _, _, f, _ in T)                       # false alarms stay rare
assert all(h >= .7 for c, e, _, h in T if e == 3), T
# a fast driver does not make the car look fast
R = fake(rng, 3, 4, np.zeros(4))
for r in R:
    if r["driver"] == 0: r["laps"] = [x - 3 for x in r["laps"]]
assert all(c["verdict"] == "equal" for c in equality(R)["cars"]), equality(R)
assert all(c["verdict"] == "not enough data" for c in equality(R[:6])["cars"])
split = [r for r in R if (r["driver"] < 6) == (r["car"] < "003")]   # two groups that never share a car
assert all(c["verdict"] == "not enough data" for c in equality(split)["cars"])
V = fake(np.random.default_rng(3), 2, 4, np.array([.4, 0, 0, 0])); V = [{**r, "laps": [round(x, 3) for x in r["laps"]]} for r in V]
json.dump({"input": V, "expected": equality(V)}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "car_equality_case.json"), "w"), separators=(",", ":"))
E = equality(V)['cars']; assert [c['verdict'] for c in E] == ['check the car'] + ['equal'] * 3, E
print(E); print("all passed")
